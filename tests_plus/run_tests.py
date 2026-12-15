"""Small tests of FAST+'s switches: one program per listed sink function, the functions the sink rule leaves out, and
one program per source kind. Each runs FAST (-m -C, PYTHONHASHSEED=0) with and without the switches.

usage: run_tests.py <fast home> <out dir> [parallel]
writes <out dir>/results.tsv and prints a summary
"""
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys

fast, out = map(os.path.abspath, sys.argv[1:3])
parallel = int(sys.argv[3]) if len(sys.argv) > 3 else 8
TYPE = {"path-traversal": "path_traversal", "command-injection": "os_command", "code-injection": "code_exec"}
PLUS = {"FAST_SINK_LIST": "default", "FAST_PT_ANY_SOURCE": "1"}
os.makedirs(out, exist_ok=True)
tests = []  # name, code, vul type, env, expected detection


def program(name, code):
    with open(os.path.join(out, name + ".js"), "w") as f:
        f.write(code)
    return name


# 1. every listed sink function, from an exported function's parameter: with the switches, without them
for e in json.load(open(os.path.join(fast, "sinks-schema.json")))["sinks"]:
    args = ", ".join("x" if i in e["args"] else "'a'" for i in range(max(e["args"]) + 1))
    call = f"new m.{e['function']}({args})" if e["kind"] == "new" else f"m.{e['function']}({args})"
    name = program(f"sink_{e['module'].replace('/', '_')}_{e['function']}",
                   f"var m = require('{e['module']}');\nmodule.exports = function (x) {{ {call}; }};\n")
    tests.append((name, TYPE[e["class"]], {**PLUS, "FAST_SOURCES": "export"}, True))
    tests.append((name, TYPE[e["class"]], {}, None))  # stock, for the record
# node: and fs.promises names
for name, code, cls in [
        ("alias_node_fs", "var m = require('node:fs');\nmodule.exports = function (x) { m.writeFileSync(x, 'a'); };\n", "path-traversal"),
        ("alias_fs_promises", "var m = require('fs');\nmodule.exports = function (x) { m.promises.writeFile(x, 'a'); };\n", "path-traversal"),
        ("alias_node_cp", "var m = require('node:child_process');\nmodule.exports = function (x) { m.exec(x); };\n", "command-injection"),
        ("alias_node_vm", "var m = require('node:vm');\nmodule.exports = function (x) { m.runInNewContext(x); };\n", "code-injection")]:
    program(name, code)
    tests.append((name, TYPE[cls], {**PLUS, "FAST_SOURCES": "export"}, True))
    tests.append((name, TYPE[cls], {}, None))
# 2. the functions that the sink rule leaves out: no report with the switches
for fn in ["statSync", "lstatSync", "existsSync", "accessSync", "realpathSync", "chmodSync", "chownSync", "utimesSync"]:
    name = program(f"nosink_fs_{fn}", f"var m = require('fs');\nmodule.exports = function (x) {{ m.{fn}(x); }};\n")
    tests.append((name, "path_traversal", {**PLUS, "FAST_SOURCES": "export"}, False))
# path traversal from a parameter needs FAST_PT_ANY_SOURCE
program("pt_needs_any_source", "var fs = require('fs');\nmodule.exports = function (x) { fs.readFile(x, function () {}); };\n")
tests.append(("pt_needs_any_source", "path_traversal", {"FAST_SINK_LIST": "default", "FAST_SOURCES": "export"}, False))
tests.append(("pt_needs_any_source", "path_traversal", {**PLUS, "FAST_SOURCES": "export"}, True))
# FAST's own path-traversal rule still holds
program("pt_stock_rule", "var fs = require('fs'), http = require('http');\nhttp.createServer(function (req, res) "
        "{ fs.readFile(req.url, function (e, d) { res.end(d); }); }).listen(1);\n")
tests.append(("pt_stock_rule", "path_traversal", {**PLUS, "FAST_SOURCES": "remote"}, True))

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
    "ghaction": EXEC + "cp.exec('ls ' + require('@actions/core').getInput('dir'));\n",
    "ghaction_payload": EXEC + "cp.exec('ls ' + require('@actions/github').context.payload.dir);\n",
}
for label, code in SOURCES.items():
    kind = label.split("_")[0]
    other = "file" if kind != "file" else "remote"
    name = program(f"source_{label}", code)
    tests.append((name, "os_command", {"FAST_SOURCES": kind}, True))
    tests.append((name, "os_command", {"FAST_SOURCES": other}, False))
    tests.append((name, "os_command", {}, None))


def run(test):
    name, vtype, env, expected = test
    tag = "stock" if not env else "_".join(f"{k[5:].lower()}-{v}" for k, v in sorted(env.items()))
    work = os.path.join(out, "w", f"{name}.{vtype}.{tag}")
    os.makedirs(work, exist_ok=True)
    log = os.path.join(work, "run_log.log")
    if not os.path.lexists(log):
        os.symlink(os.devnull, log)
    full_env = dict(os.environ, PYTHONPATH=fast, PYTHONHASHSEED="0", **env)
    for k in ("FAST_SINK_LIST", "FAST_PT_ANY_SOURCE", "FAST_SOURCES"):
        if k not in env:
            full_env.pop(k, None)
    with open(os.path.join(work, "out.txt"), "w") as f:
        subprocess.run([f"{fast}/venv/bin/python", "-m", "simurun", "-t", vtype, "-m", "-C",
                        os.path.join(out, name + ".js")], cwd=work, env=full_env, stdout=f,
                       stderr=subprocess.STDOUT, timeout=600)
    text = open(os.path.join(work, "out.txt"), errors="replace").read()
    found = bool(re.search(r"^success:  \[\[", re.sub(r"\x1b\[[0-9;]*m", "", text), re.M))
    for g in ("opg_nodes.tsv", "opg_rels.tsv"):
        if os.path.exists(os.path.join(work, g)):
            os.remove(os.path.join(work, g))
    ok = "" if expected is None else ("PASS" if found == expected else "FAIL")
    return name, vtype, tag, found, expected, ok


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
