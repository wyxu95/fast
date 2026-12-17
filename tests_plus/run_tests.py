"""Small tests of FAST+'s switches: one program per listed sink function, the functions the sink rule leaves out, and
one program per source kind. Each runs FAST (-m -C, PYTHONHASHSEED=0) with and without the switches.

usage: run_tests.py <fast home> <sink list> <out dir> [parallel] [checked] [program prefix]
(checked: only the runs with an expected result, not the stock runs for the record; the package list is packages.json
next to the sink list)
writes <out dir>/results.tsv and prints a summary
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys

fast, sink_list, out = map(os.path.abspath, sys.argv[1:4])
parallel = int(sys.argv[4]) if len(sys.argv) > 4 else 8
TYPE = {"path-traversal": "path_traversal", "command-injection": "os_command", "code-injection": "code_exec"}
PLUS = {"FAST_SINK_LIST": sink_list, "FAST_PT_ANY_SOURCE": "1"}
packages = os.path.join(os.path.dirname(sink_list), "packages.json")
with open(packages) as f:
    package_doc = json.load(f)
LISTED = {p for row in package_doc["sources"] for p in row["packages"]}
os.makedirs(out, exist_ok=True)
tests = []  # name, code, vul type, env, expected detection


def program(name, code):
    with open(os.path.join(out, name + ".js"), "w") as f:
        f.write(code)
    return name


# 1. every listed sink function and every listed argument position, from an exported function's parameter: with the
# switches, and stock for the record
doc = json.load(open(sink_list))
for e in doc["sinks"]:
    positions = list(range(3)) if e["args"] == "all" else e["args"]
    for pos in positions:
        args = ", ".join("x" if i == pos else "'a'" for i in range(max(positions) + 1))
        fn, mod = e["function"], e["module"]
        if mod is None:  # a global: FAST's engine
            call = {"eval": f"eval({args})", "Function": f"Function({args})", "require": f"require({args})",
                    "import": f"import({args})"}[fn]
            if e.get("new"):
                call = f"new Function({args})"
            code = f"module.exports = function (x) {{ {call}; }};\n"
        elif mod == "FileHandle":
            code = (f"var m = require('fs/promises');\nmodule.exports = async function (x) {{ "
                    f"var h = await m.open('a'); h.{fn}({args}); }};\n")
        elif "." in mod:
            base, cls = mod.split(".", 1)
            code = f"var m = require('{base}');\nmodule.exports = function (x) {{ new m.{cls}().{fn}({args}); }};\n"
        else:
            call = f"new m.{fn}({args})" if e.get("new") else f"m.{fn}({args})"
            code = f"var m = require('{mod}');\nmodule.exports = function (x) {{ {call}; }};\n"
        tag = f"{mod or 'global'}_{fn}{'_new' if e.get('new') else ''}_arg{pos}".replace("/", "_").replace(".", "_")
        name = program("sink_" + tag, code)
        tests.append((name, TYPE[e["class"]], {**PLUS, "FAST_SOURCES": "export"}, True))
        tests.append((name, TYPE[e["class"]], {}, None))
# node:, fs.promises and the re-exporting packages
ALIASES = [("alias_node_fs", "var m = require('node:fs');\nmodule.exports = function (x) { m.writeFileSync(x, 'a'); };\n", "path-traversal"),
           ("alias_fs_promises", "var m = require('fs');\nmodule.exports = function (x) { m.promises.writeFile(x, 'a'); };\n", "path-traversal"),
           ("alias_node_cp", "var m = require('node:child_process');\nmodule.exports = function (x) { m.exec(x); };\n", "command-injection"),
           ("alias_node_vm", "var m = require('node:vm');\nmodule.exports = function (x) { m.runInNewContext(x); };\n", "code-injection")]
for name, code, cls in ALIASES:
    program(name, code)
    tests.append((name, TYPE[cls], {**PLUS, "FAST_SOURCES": "export"}, True))
    tests.append((name, TYPE[cls], {}, None))
# the re-exporting packages of the package list: only with FAST_PACKAGES
for target, pkgs in package_doc["reexports"].items():
    for pkg in pkgs:
        name = program(f"reexport_{pkg}", f"var m = require('{pkg}');\nmodule.exports = function (x) {{ m.writeFileSync(x, 'a'); }};\n")
        tests.append((name, "path_traversal", {**PLUS, "FAST_SOURCES": "export", "FAST_PACKAGES": packages}, True))
        tests.append((name, "path_traversal", {**PLUS, "FAST_SOURCES": "export"}, False))
# 2. the functions that the sink rule leaves out: no report with the switches
for fn in ["statSync", "lstatSync", "existsSync", "accessSync", "realpathSync", "chmodSync", "chownSync", "utimesSync"]:
    name = program(f"nosink_fs_{fn}", f"var m = require('fs');\nmodule.exports = function (x) {{ m.{fn}(x); }};\n")
    tests.append((name, "path_traversal", {**PLUS, "FAST_SOURCES": "export"}, False))
# path traversal from a parameter needs FAST_PT_ANY_SOURCE
program("pt_needs_any_source", "var fs = require('fs');\nmodule.exports = function (x) { fs.readFile(x, function () {}); };\n")
tests.append(("pt_needs_any_source", "path_traversal", {"FAST_SINK_LIST": sink_list, "FAST_SOURCES": "export"}, False))
tests.append(("pt_needs_any_source", "path_traversal", {**PLUS, "FAST_SOURCES": "export"}, True))
# FAST's own path-traversal rule still holds
program("pt_stock_rule", "var fs = require('fs'), http = require('http');\nhttp.createServer(function (req, res) "
        "{ fs.readFile(req.url, function (e, d) { res.end(d); }); }).listen(1);\n")
tests.append(("pt_stock_rule", "path_traversal", {**PLUS, "FAST_SOURCES": "remote"}, True))
tests.append(("pt_stock_rule", "path_traversal", {**PLUS, "FAST_SOURCES": "file"}, False))  # no request without remote

# file content as a source in the path-traversal runs: one program per read function of the generated fs models
FS = "var fs = require('fs');\n"
FILE_READS = {
    "readFileSync": FS + "var p = fs.readFileSync('cfg.txt', 'utf8');\nfs.unlinkSync(p);\n",
    "readFile": FS + "fs.readFile('cfg.txt', 'utf8', function (e, p) { fs.unlinkSync(p); });\n",
    "readdirSync": FS + "var names = fs.readdirSync('dir');\nfs.unlinkSync(names[0]);\n",
    "readdir": FS + "fs.readdir('dir', function (e, names) { fs.unlinkSync(names[0]); });\n",
    "readlinkSync": FS + "var t = fs.readlinkSync('link');\nfs.unlinkSync(t);\n",
    "readlink": FS + "fs.readlink('link', function (e, t) { fs.unlinkSync(t); });\n",
    "createReadStream": FS + "fs.createReadStream('cfg.txt').on('data', function (p) { fs.unlinkSync(p); });\n",
    "promises_readFile_then": FS + "require('fs/promises').readFile('cfg.txt', 'utf8').then(function (p) { fs.unlinkSync(p); });\n",
    "promises_readFile_await": FS + "(async function () { var p = await require('fs/promises').readFile('cfg.txt', 'utf8'); fs.unlinkSync(p); })();\n",
    "fs_promises_readFile_await": FS + "(async function () { var p = await fs.promises.readFile('cfg.txt', 'utf8'); fs.unlinkSync(p); })();\n",
}
for label, code in FILE_READS.items():
    name = program(f"filesource_{label}", code)
    tests.append((name, "path_traversal", {**PLUS, "FAST_SOURCES": "file"}, True))
    tests.append((name, "path_traversal", {**PLUS, "FAST_SOURCES": "remote"}, False))

# 3. every source kind: found with only its kind, not with another kind
EXEC = "var cp = require('child_process');\n"
SOURCES = {
    "export": EXEC + "module.exports = function (x) { cp.exec('ls ' + x); };\n",
    "remote": EXEC + "require('http').createServer(function (req, res) { cp.exec('ls ' + req.url); }).listen(1);\n",
    "commandargs": EXEC + "cp.exec('ls ' + process.argv[2]);\n",
    "environment": EXEC + "cp.exec('ls ' + process.env.DIR);\n",
    "stdin": EXEC + "process.stdin.on('data', function (d) { cp.exec('ls ' + d); });\n",
    "stdin_readline": EXEC + "require('readline').createInterface({input: process.stdin})"
                      ".on('line', function (l) { cp.exec('ls ' + l); });\n",
    "file": EXEC + "var fs = require('fs');\ncp.exec('ls ' + fs.readFileSync('list.txt', 'utf8'));\n",
    "vsplugin_config_get": EXEC + "var v = require('vscode');\ncp.exec('ls ' + v.workspace.getConfiguration('x').get('path'));\n",
    "vsplugin_config_inspect": EXEC + "var v = require('vscode');\ncp.exec('ls ' + v.workspace.getConfiguration('x').inspect('path').workspaceValue);\n",
    "vsplugin_open_document": EXEC + "var v = require('vscode');\n"
                              "v.workspace.openTextDocument('f').then(function (d) { cp.exec('ls ' + d.getText()); });\n",
    "vsplugin_active_editor": EXEC + "var v = require('vscode');\ncp.exec('ls ' + v.window.activeTextEditor.document.fileName);\n",
    "vsplugin_on_save": EXEC + "var v = require('vscode');\nv.workspace.onDidSaveTextDocument(function (d) { cp.exec('ls ' + d.uri.fsPath); });\n",
    "vsplugin_on_change": EXEC + "var v = require('vscode');\nv.workspace.onDidChangeTextDocument(function (e) { cp.exec('ls ' + e.document.getText()); });\n",
    "vsplugin_fs_readfile": EXEC + "var v = require('vscode');\nv.workspace.fs.readFile('u').then(function (b) { cp.exec('ls ' + b); });\n",
    "vsplugin_find_files": EXEC + "var v = require('vscode');\nv.workspace.findFiles('**').then(function (fs) { cp.exec('ls ' + fs[0].fsPath); });\n",
    "vsplugin_uri_handler": EXEC + "var v = require('vscode');\nv.window.registerUriHandler({handleUri: function (uri) { cp.exec('ls ' + uri.query); }});\n",
}
# what jelly-taint's docs/sources-and-sinks.md names no source: not found even with its kind on
NOT_SOURCES = {
    "ghaction": [
        ("ghaction_boolean_input", EXEC + "cp.exec('ls ' + require('@actions/core').getBooleanInput('x'));\n"),
        ("ghaction_state", EXEC + "cp.exec('ls ' + require('@actions/core').getState('x'));\n"),
        ("ghaction_context_ref", EXEC + "var g = require('@actions/github');\ncp.exec('ls ' + g.context.ref + g.context.sha + g.context.actor);\n"),
        ("ghaction_context_repo", EXEC + "var g = require('@actions/github');\ncp.exec('ls ' + g.context.repo.repo + g.context.issue.number);\n"),
        ("ghaction_payload_other_field", EXEC + "cp.exec('ls ' + require('@actions/github').context.payload.repository.name);\n"),
    ],
    "vsplugin": [
        ("vsplugin_inspect_global", EXEC + "var v = require('vscode');\ncp.exec('ls ' + v.workspace.getConfiguration('x').inspect('p').globalValue);\n"),
    ],
}
for kind, programs in NOT_SOURCES.items():
    for label, code in programs:
        name = program(f"notsource_{label}", code)
        tests.append((name, "os_command", {"FAST_SOURCES": kind, "FAST_PACKAGES": packages}, False))

# 5. FAST_NATIVE_MODELS: an exported parameter t passes one native function and reaches exec
NATIVES = {
    "String_call": "String(t)", "String_buffer": "String(Buffer.from(t))",
    "Array_from": "Array.from([t])[0]", "array_concat": "[].concat([t])[0]", "array_concat_value": "[].concat(t)[0]",
    "Object_fromEntries": "Object.fromEntries([['a', t]]).a", "Object_values": "Object.values({a: t})[0]",
    "Object_entries": "Object.entries({a: t})[0][1]", "JSON_roundtrip": "JSON.parse(JSON.stringify({a: t})).a",
    "util_format": "require('util').format('%s', t)", "path_format": "require('path').format({dir: t, base: 'x'})",
    "URL_pathname": "new URL(t).pathname", "URL_href": "new URL(t).href",
}
NATIVE_STATEMENTS = {
    "Promise_all": "Promise.all([t]).then(function (xs) { cp.exec(xs[0]); });",
    "Promise_all_promise": "Promise.all([Promise.resolve(t)]).then(function (xs) { cp.exec(xs[0]); });",
    # an unknown object (the result of a package that is not loaded) keeps FAST's own model
    "Object_values_unknown": "var q = require('some-package');\n  "
                             "Object.values(q.get(t)).forEach(function (v) { cp.exec('ls ' + v); });",
    "Object_entries_unknown": "var q = require('some-package');\n  "
                              "Object.entries(q.get(t)).forEach(function (e) { cp.exec('ls ' + e[1]); });",
}
NOT_NATIVE = {"JSON_stringify_constant": "'ls ' + JSON.stringify({a: 1})", "URL_constant": "new URL('http://x/a').pathname"}
for label, expr in list(NATIVES.items()) + list(NOT_NATIVE.items()):
    NATIVE_STATEMENTS[label] = f"cp.exec({expr});"
for label, statement in NATIVE_STATEMENTS.items():
    name = program(f"native_{label}", EXEC + f"module.exports = function (t) {{\n  {statement}\n}};\n")
    # an unknown object goes to FAST's own model, which needs FAST_ROBUST_BUILTINS (on in FAST+)
    robust = {"FAST_ROBUST_BUILTINS": "1"} if label.endswith("_unknown") else {}
    tests.append((name, "os_command", {**PLUS, "FAST_SOURCES": "export", "FAST_NATIVE_MODELS": "1", **robust},
                  label not in NOT_NATIVE))
    tests.append((name, "os_command", {**PLUS, "FAST_SOURCES": "export"}, None))

# util.promisify(f) is f itself (FAST_NATIVE_MODELS)
UTIL = "var util = require('util');\n"
PROMISIFY = {  # vul type, program, found
    "direct": ("os_command", UTIL + "module.exports = function (t) { util.promisify(cp.exec)(t); };", True),
    "const_await": ("os_command", "const { promisify } = require('util');\nconst execAsync = promisify(cp.exec);\n"
                    "module.exports = async function (t) { const { stdout } = await execAsync(t); return stdout; };", True),
    "node_util": ("os_command", "const { promisify } = require('node:util');\nconst execAsync = promisify(cp.exec);\n"
                  "module.exports = async function (t) { await execAsync(t); };", True),
    "comma_call": ("os_command", "const util_1 = require('util');\nconst execAsync = (0, util_1.promisify)(cp.exec);\n"
                   "module.exports = async function (t) { await execAsync(t); };", True),
    "execFile": ("os_command", UTIL + "const run = util.promisify(cp.execFile);\n"
                 "module.exports = async function (t) { await run(t, []); };", True),
    "own_function": ("os_command", UTIL + "function run(d, done) { cp.exec('ls ' + d); done(null); }\nconst runAsync = util.promisify(run);\n"
                     "module.exports = async function (t) { await runAsync(t); };", True),
    "readFile": ("path_traversal", UTIL + "var fs = require('fs');\nconst readFile = util.promisify(fs.readFile);\n"
                 "module.exports = async function (t) { return await readFile(t, 'utf8'); };", True),
    "readFile_node_util": ("path_traversal", "const { promisify } = require('node:util');\nvar fs = require('fs');\n"
                           "const readFile = promisify(fs.readFile);\nmodule.exports = async function (t) { await readFile(t); };", True),
    "constant": ("os_command", UTIL + "module.exports = function (t) { util.promisify(cp.exec)('ls'); };", False),
    # an unknown value, no value: the run goes on to the sink after it
    "unknown": ("os_command", UTIL + "var q = require('some-package');\nvar f = util.promisify(q.run), g = util.promisify(), h = util.promisify(3);\n"
                "module.exports = function (t) { f(t); g(t); h(t); util.promisify(t)(t); cp.exec(t); };", True),
}
for label, (vtype, code, expected) in PROMISIFY.items():
    name = program(f"promisify_{label}", EXEC + code + "\n")
    tests.append((name, vtype, {**PLUS, "FAST_SOURCES": "export", "FAST_NATIVE_MODELS": "1"}, expected))
    tests.append((name, vtype, {**PLUS, "FAST_SOURCES": "export"}, None))

# 6. FAST_IMPORT_HELPERS: a sink call through the import helpers of compiled TypeScript and Babel code, from
# process.argv[2]; found with the switch (stock FAST and FAST+ without it miss them: the call is no call of FAST's model)
STAR = ('var __importStar = (this && this.__importStar) || function (mod) { if (mod && mod.__esModule) return mod; '
        'var result = {}; if (mod != null) for (var k in mod) if (k !== "default" && Object.prototype.hasOwnProperty.call(mod, k)) '
        'result[k] = mod[k]; result["default"] = mod; return result; };\n')
DEFAULT = ('var __importDefault = (this && this.__importDefault) || function (mod) { '
           'return (mod && mod.__esModule) ? mod : { "default": mod }; };\n')
HELPER_FORMS = {
    "importStar_member": ("os_command", STAR + 'const cp_1 = __importStar(require("child_process"));\ncp_1.execSync(process.argv[2]);\n'),
    "importStar_comma": ("os_command", STAR + 'const cp_1 = __importStar(require("child_process"));\n(0, cp_1.execSync)(process.argv[2]);\n'),
    "importStar_fs": ("path_traversal", STAR + 'const fs_1 = __importStar(require("fs"));\n(0, fs_1.readFileSync)(process.argv[2]);\n'),
    "importStar_node_fs": ("path_traversal", STAR + 'const fs_1 = __importStar(require("node:fs"));\n(0, fs_1.readFileSync)(process.argv[2]);\n'),
    "importStar_default": ("path_traversal", STAR + 'const fs_1 = __importStar(require("fs"));\nfs_1.default.readFileSync(process.argv[2]);\n'),
    "importDefault": ("path_traversal", DEFAULT + 'const fs_1 = __importDefault(require("fs"));\nfs_1.default.readFileSync(process.argv[2]);\n'),
    "tslib_importDefault": ("path_traversal", 'const tslib_1 = require("tslib");\nconst fs_1 = tslib_1.__importDefault(require("fs"));\n'
                            'fs_1.default.readFileSync(process.argv[2]);\n'),
    "tslib_importStar": ("os_command", 'const tslib_1 = require("tslib");\nconst cp_1 = tslib_1.__importStar(require("child_process"));\n'
                         'cp_1.execSync(process.argv[2]);\n'),
    "babel_interopRequireDefault": ("path_traversal", 'function _interopRequireDefault(obj) { return obj && obj.__esModule ? obj : { default: obj }; }\n'
                                    'var _fs = _interopRequireDefault(require("fs"));\n_fs.default.readFileSync(process.argv[2]);\n'),
    "babel_interopRequireWildcard": ("os_command", 'function _interopRequireWildcard(obj) { if (obj && obj.__esModule) return obj; var n = {}; '
                                     'for (var k in obj) n[k] = obj[k]; n.default = obj; return n; }\n'
                                     'var cp = _interopRequireWildcard(require("child_process"));\ncp.execSync(process.argv[2]);\n'),
}
for label, (vtype, code) in HELPER_FORMS.items():
    name = program(f"helper_{label}", '"use strict";\n' + code)
    tests.append((name, vtype, {**PLUS, "FAST_SOURCES": "commandargs", "FAST_IMPORT_HELPERS": "1"}, True))
    tests.append((name, vtype, {**PLUS, "FAST_SOURCES": "commandargs"}, None))

# 7. the exported functions run for every role, with tainted arguments only with export: the code inside them runs
EXPORTED = [
    ("export_server", "remote", True, EXEC + "var http = require('http');\n"
     "module.exports = function start(port) {\n"
     "  http.createServer(function (req, res) { cp.exec('ls ' + req.url); res.end(); }).listen(port);\n};\n"),
    ("export_activate", "vsplugin", True, EXEC + "var vscode = require('vscode');\n"
     "exports.activate = function (context) { cp.exec('ls ' + vscode.workspace.getConfiguration('x').get('dir')); };\n"),
    ("export_param_untainted", "remote", False, EXEC + "module.exports = function (x) { cp.exec('ls ' + x); };\n"),
]
for label, kind, expected, code in EXPORTED:
    name = program(f"exported_{label}", code)
    tests.append((name, "os_command", {"FAST_SOURCES": kind}, expected))

# 4. the sources of third-party packages: the MCP SDK, fastmcp and the GitHub Action packages always (kinds mcptool and
# ghaction); the others only with FAST_PACKAGES, and only for a package that the list names
PACKAGE_SOURCES = {
    "mcptool_server_v2": EXEC + "var M = require('@modelcontextprotocol/server');\n"
                         "var s = new M.McpServer({name: 'x', version: '1'});\n"
                         "s.registerTool('run', {inputSchema: {}}, function (args) { cp.exec('ls ' + args.cmd); });\n",
    "remote_fastify_get": EXEC + "var app = require('fastify')();\n"
                          "app.get('/run', function (request, reply) { cp.exec('ls ' + request.query.dir); });\n",
    "ghaction": EXEC + "cp.exec('ls ' + require('@actions/core').getInput('dir'));\n",
    "ghaction_payload": EXEC + "cp.exec('ls ' + require('@actions/github').context.payload.issue.title);\n",
    "ghaction_multiline": EXEC + "cp.exec('ls ' + require('@actions/core').getMultilineInput('dirs')[0]);\n",
    "ghaction_payload_head_ref": EXEC + "cp.exec('git checkout ' + require('@actions/github').context.payload.pull_request.head.ref);\n",
    "ghaction_payload_commits": EXEC + "var c = require('@actions/github').context.payload.commits;\n"
                                "c.forEach(function (x) { cp.exec('echo ' + x.message); });\n",
    "mcptool_tool": EXEC + "var M = require('@modelcontextprotocol/sdk/server/mcp.js');\n"
                    "var s = new M.McpServer({name: 'x', version: '1'});\n"
                    "s.tool('run', {cmd: 'z'}, function (args) { cp.exec('ls ' + args.cmd); });\n",
    "mcptool_registerTool": EXEC + "var M = require('@modelcontextprotocol/sdk/server/mcp.js');\n"
                            "var s = new M.McpServer({name: 'x', version: '1'});\n"
                            "s.registerTool('run', {inputSchema: {}}, function (args) { cp.exec('ls ' + args.cmd); });\n",
    "mcptool_setRequestHandler": EXEC + "var S = require('@modelcontextprotocol/sdk/server/index.js').Server;\n"
                                 "var T = require('@modelcontextprotocol/sdk/types.js');\nvar s = new S({name: 'x'}, {});\n"
                                 "s.setRequestHandler(T.CallToolRequestSchema, function (req) "
                                 "{ cp.exec('ls ' + req.params.arguments.cmd); });\n",
    "mcptool_fastmcp": EXEC + "var F = require('fastmcp').FastMCP;\nvar s = new F({name: 'x', version: '1'});\n"
                       "s.addTool({name: 'run', execute: function (args) { cp.exec('ls ' + args.cmd); }});\n",
    "remote_express_get": EXEC + "var app = require('express')();\n"
                          "app.get('/run', function (req, res) { cp.exec('ls ' + req.query.dir); res.send('ok'); });\n",
    "remote_express_chain": EXEC + "var app = require('express')();\nfunction auth(req, res, next) { next(); }\n"
                            "app.post('/run', auth, function (request, res) { cp.exec('ls ' + request.body.dir); });\n",
    "remote_express_use": EXEC + "var app = require('express')();\n"
                          "app.use(function (r, res, next) { cp.exec('ls ' + r.headers.dir); next(); });\n",
    "remote_express_router": EXEC + "var router = require('express').Router();\n"
                             "router.put('/run/:dir', function (req, res) { cp.exec('ls ' + req.params.dir); });\n",
    "remote_koa_use": EXEC + "var Koa = require('koa');\nvar app = new Koa();\n"
                      "app.use(async function (ctx, next) { cp.exec('ls ' + ctx.query.dir); });\n",
    "remote_koa_router": EXEC + "var Router = require('@koa/router');\nvar router = new Router();\n"
                         "router.get('/run', function (ctx) { cp.exec('ls ' + ctx.request.query.dir); });\n",
    "mcptool_fastmcp_async": EXEC + "var F = require('fastmcp').FastMCP;\nvar s = new F({name: 'x', version: '1'});\n"
                             "s.addTool({name: 'run', execute: async (args, context) => { cp.exec('ls ' + args.cmd); }});\n",
}


def required_package(code):
    m = re.search(r"require\('((?:@[^/']+/)?[^/']+)", code.split("\n", 1)[1])
    return m.group(1)


for label, code in PACKAGE_SOURCES.items():
    kind = label.split("_")[0]
    name = program(f"package_{label}", code)
    always = kind in ("mcptool", "ghaction")
    tests.append((name, "os_command", {"FAST_SOURCES": kind, "FAST_PACKAGES": packages}, always or required_package(code) in LISTED))
    tests.append((name, "os_command", {"FAST_SOURCES": kind}, always))
    tests.append((name, "os_command", {}, None))

for label, code in SOURCES.items():
    kind = label.split("_")[0]
    other = "file" if kind != "file" else "remote"
    name = program(f"source_{label}", code)
    tests.append((name, "os_command", {"FAST_SOURCES": kind}, True))
    tests.append((name, "os_command", {"FAST_SOURCES": other}, False))
    tests.append((name, "os_command", {}, None))


def run(test):
    name, vtype, env, expected = test
    tag = "stock" if not env else "_".join(f"{k[5:].lower()}-{os.path.basename(v)}" for k, v in sorted(env.items()))
    work = os.path.join(out, "w", f"{name}.{vtype}.{tag}")
    os.makedirs(work, exist_ok=True)
    log = os.path.join(work, "run_log.log")
    if not os.path.lexists(log):
        os.symlink(os.devnull, log)
    full_env = dict(os.environ, PYTHONPATH=fast, PYTHONHASHSEED="0", **env)
    for k in ("FAST_SINK_LIST", "FAST_PT_ANY_SOURCE", "FAST_SOURCES", "FAST_PACKAGES", "FAST_NATIVE_MODELS",
              "FAST_IMPORT_HELPERS", "FAST_ROBUST_BUILTINS"):
        if k not in env:
            full_env.pop(k, None)
    with open(os.path.join(work, "out.txt"), "w") as f:
        try:
            subprocess.run([f"{fast}/venv/bin/python", "-m", "simurun", "-t", vtype, "-m", "-C",
                            os.path.join(out, name + ".js")], cwd=work, env=full_env, stdout=f,
                           stderr=subprocess.STDOUT, timeout=600)
        except subprocess.TimeoutExpired:  # a timeout is no finding
            pass
    text = open(os.path.join(work, "out.txt"), errors="replace").read()
    found = bool(re.search(r"^success:  \[\[", re.sub(r"\x1b\[[0-9;]*m", "", text), re.M))
    for g in ("opg_nodes.tsv", "opg_rels.tsv"):
        if os.path.exists(os.path.join(work, g)):
            os.remove(os.path.join(work, g))
    ok = "" if expected is None else ("PASS" if found == expected else "FAIL")
    return name, vtype, tag, found, expected, ok


if len(sys.argv) > 5 and sys.argv[5] == "checked":
    tests = [t for t in tests if t[3] is not None]
if len(sys.argv) > 6:  # only the programs whose name starts with this prefix
    tests = [t for t in tests if t[0].startswith(sys.argv[6])]
with cf.ThreadPoolExecutor(parallel) as ex:
    results = list(ex.map(run, tests))
with open(os.path.join(out, "results.tsv"), "w") as f:
    f.write("program\ttype\tswitches\tfound\texpected\tverdict\n")
    for r in results:
        f.write("\t".join("" if x is None else str(x) for x in r) + "\n")
checked = [r for r in results if r[5]]
print(f"{sum(r[5] == 'PASS' for r in checked)}/{len(checked)} pass")
for r in checked:
    if r[5] == "FAIL":
        print("FAIL", *r[:5])
