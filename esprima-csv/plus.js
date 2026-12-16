// FAST+ switches of the module resolver (search.js), all off unless their environment variable is set:
//
//   FAST_SINK_LIST=<json file>   the project's sink list (evaluation-pipeline/misc/sinks.json): {"sinks": [{"module",
//       "function", "class", "args": [positions] | "all", "new": true for a constructor}], "reexports": {"fs":
//       ["fs-extra", ...]}} (reexports: read from FAST_PACKAGES only). A module of the list (also as node:<module>, or
//       a package of FAST_PACKAGES that re-exports it) resolves
//       to a model generated in the run's folder, builtin_packages/_generated/<hash>/: FAST's own model of the
//       module, if it has one, and for each listed function a model that calls the class's sink with the listed
//       arguments (a function FAST models already keeps its model and calls the sink first).
//         - "<module>.<Class>" (inspector.Session): methods of the class <Class> that the module exports.
//         - FileHandle: methods of the object that fs/promises' open resolves to.
//         - fs.promises is the module fs/promises.
//         - A global (module null: eval, Function, require, import) is left to FAST's engine.
//   FAST_SOURCES=<kinds>   the sources of the case's roles (the kinds of the pipeline's ROLE_SOURCES). file: with
//       FAST_SINK_LIST, the generated fs and fs/promises models return tainted content from their read functions
//       (FILE_READS: what the read returns, the data of the callback, the data events of a read stream). stdin
//       resolves readline to a model whose lines are tainted, and vsplugin resolves vscode (the editor's API) to a model
//       of the sources of jelly-taint's docs/sources-and-sinks.md (settings, documents, workspace files, external Uris).
//   FAST_IMPORT_HELPERS=1   (main.js, import-helpers.js) the import helpers of compiled TypeScript and Babel code on
//       require('<literal>') give the module itself.
//   FAST_PACKAGES=<json file>   the third-party packages of the shared list (evaluation-pipeline/misc/packages.json,
//       the pipeline's --packages listed); unset, FAST+ has no source or sink of a third-party package but those of the
//       roles action and mcp, and FAST's own package models stay. Always, for the kinds of FAST_SOURCES: the MCP SDK
//       and fastmcp call the tool handlers with tainted arguments (mcptool), @actions/core and @actions/github give the
//       step inputs and the payload fields an event's sender writes (ghaction). With FAST_PACKAGES, a model of
//       builtin_packages/sources/ also applies to a package that the list's "sources" name: express, koa and
//       koa-router get a tainted request in their route handlers and middleware (remote). The list's "reexports" ({"fs": ["fs-extra", "graceful-fs"]}) resolve to the generated model of the
//       module (FAST_SINK_LIST): the functions they share with it.
'use strict';

const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const PACKAGES = path.resolve(__dirname, '..', 'builtin_packages');
const SINK_OF_CLASS = {
    'path-traversal': 'sink_hqbpillvul_fs_path',
    'command-injection': 'sink_hqbpillvul_exec',
    'code-injection': 'sink_hqbpillvul_eval',
};
const MAX_ARGS = 6;
// FAST_SOURCES file: the read functions whose result is file content (the content, a directory's names, a link's target)
const FILE_READS = {
    fs: { sync: ['readFileSync', 'readdirSync', 'readlinkSync'], callback: ['readFile', 'readdir', 'readlink'],
          stream: ['createReadStream'] },
    'fs/promises': { sync: ['readFile', 'readdir', 'readlink'], callback: [], stream: [] },
};
const fileSource = () => (process.env.FAST_SOURCES || '').split(',').includes('file');
const PARAMS = Array.from({ length: MAX_ARGS }, (_, i) => 'a' + i).join(', ');

let sinkList;  // null when FAST_SINK_LIST is unset

function loadSinkList() {
    if (sinkList !== undefined) return sinkList;
    const file = process.env.FAST_SINK_LIST;
    if (!file) return (sinkList = null);
    const text = fs.readFileSync(file, 'utf8');
    const doc = JSON.parse(text);
    sinkList = {
        hash: crypto.createHash('sha1').update(text + (fileSource() ? '+file' : '')).digest('hex').slice(0, 12),
        modules: new Map(),   // requirable module -> {functions: [entries], classes: Map(class -> [entries])}
        fileHandle: [],       // methods of fs/promises' FileHandle
        aliases: new Map(),   // a package that re-exports a module -> the module
    };
    const moduleOf = name => {
        if (!sinkList.modules.has(name)) sinkList.modules.set(name, { functions: [], classes: new Map() });
        return sinkList.modules.get(name);
    };
    for (const e of doc.sinks) {
        if (e.module === null || !SINK_OF_CLASS[e.class]) continue;  // eval, Function, require, import: FAST's engine
        if (e.module === 'FileHandle') {
            sinkList.fileHandle.push(e);
            moduleOf('fs/promises');
            continue;
        }
        const dot = e.module.indexOf('.');
        if (dot > 0) {  // <module>.<Class>
            const m = moduleOf(e.module.slice(0, dot)), cls = e.module.slice(dot + 1);
            if (!m.classes.has(cls)) m.classes.set(cls, []);
            m.classes.get(cls).push(e);
        } else {
            moduleOf(e.module).functions.push(e);
        }
    }
    for (const [target, packages] of Object.entries(listedPackages().reexports)) {
        for (const p of packages) sinkList.aliases.set(p, target);
    }
    return sinkList;
}

const argsOf = e => (e.args === 'all' ? Array.from({ length: MAX_ARGS }, (_, i) => i) : e.args);

// a call of the class's sink on the listed arguments
const sinkCall = e => `${SINK_OF_CLASS[e.class]}(${argsOf(e).map(i => 'a' + i).join(', ')})`;

// the model of one listed function: the sink, then FAST's own model of the function (when there is one) or the
// callbacks among the other arguments with the sink's result
function stub(e, own) {
    if (e.new) return `function ${e.function}(${PARAMS}) {\n  ${sinkCall(e)};\n}`;
    const rest = Array.from({ length: MAX_ARGS }, (_, i) => i).filter(i => !argsOf(e).includes(i));
    const body = own
        ? `  ${sinkCall(e)};\n  return ${own}(${PARAMS});\n`
        : `  var ret = ${sinkCall(e)};\n` + rest.map(i => `  a${i}(null, ret);\n`).join('') + '  return ret;\n';
    return `function (${PARAMS}) {\n${body}}`;
}

function generate(moduleName) {
    const m = sinkList.modules.get(moduleName);
    const own = path.join(PACKAGES, moduleName + '.js');
    let code = `// generated by FAST_SINK_LIST (esprima-csv/plus.js) for the module ${moduleName}\n`;
    code += fs.existsSync(own) ? fs.readFileSync(own, 'utf8') + '\n' : 'module.exports = {};\n';
    if (moduleName === 'fs/promises' && sinkList.fileHandle.length) {
        code += 'function __FastFileHandle() {\n' +
            sinkList.fileHandle.map(e => `  this.${e.function} = ${stub(e, null)};\n`).join('') + '}\n';
    }
    for (const e of m.functions) {
        const name = e.function;
        code += `var __fast_own_${name} = module.exports.${name};\n`;
        code += `module.exports.${name} = __fast_own_${name} ? ${stub(e, '__fast_own_' + name)} : ${stub(e, null)};\n`;
    }
    if (moduleName === 'fs/promises' && sinkList.fileHandle.length) {
        // open resolves to a FileHandle
        const open = m.functions.find(e => e.function === 'open');
        code += `module.exports.open = function (${PARAMS}) {\n` + (open ? `  ${sinkCall(open)};\n` : '') +
            '  return new __FastFileHandle();\n};\n';
    }
    for (const [cls, methods] of m.classes) {
        code += `module.exports.${cls} = function ${cls}() {\n` +
            methods.map(e => `  this.${e.function} = ${stub(e, null)};\n`).join('') + '};\n';
    }
    if (fileSource() && FILE_READS[moduleName]) code += fileReads(FILE_READS[moduleName]);
    if (moduleName === 'fs' && sinkList.modules.has('fs/promises')) {
        code += `module.exports.promises = require(${JSON.stringify(modelFile('fs/promises'))});\n`;
    }
    return code;
}

// FAST_SOURCES file: the read functions return tainted content (after the sink and FAST's own model of them)
function fileReads(reads) {
    const content = 'new __OpgTaintedFakeArg()';
    let code = '// FAST_SOURCES file: file content is a source\n';
    for (const name of reads.sync) {
        code += `var __fast_file_${name} = module.exports.${name};\n` +
            `module.exports.${name} = function (${PARAMS}) {\n  if (__fast_file_${name}) __fast_file_${name}(${PARAMS});\n` +
            `  var OPGen_TAINTED_VAR_file = ${content};\n  return OPGen_TAINTED_VAR_file;\n};\n`;
    }
    for (const name of reads.callback) {
        code += `var __fast_file_${name} = module.exports.${name};\n` +
            `module.exports.${name} = function (${PARAMS}) {\n  if (__fast_file_${name}) __fast_file_${name}(${PARAMS});\n` +
            `  var OPGen_TAINTED_VAR_file = ${content};\n` +
            Array.from({ length: MAX_ARGS - 1 }, (_, i) => `  a${i + 1}(null, OPGen_TAINTED_VAR_file);\n`).join('') + '};\n';
    }
    for (const name of reads.stream) {
        code += `var __fast_file_${name} = module.exports.${name};\n` +
            `module.exports.${name} = function (${PARAMS}) {\n` +
            `  var stream = __fast_file_${name} ? __fast_file_${name}(${PARAMS}) : {};\n` +
            `  var OPGen_TAINTED_VAR_file = ${content};\n` +
            '  stream.on = function (event, cb) { cb(OPGen_TAINTED_VAR_file); return stream; };\n' +
            '  stream.once = stream.on;\n  stream.read = function () { return OPGen_TAINTED_VAR_file; };\n' +
            '  return stream;\n};\n';
    }
    return code;
}

// the generated model of a module, in the run's folder (FAST runs there; one run per folder)
function modelFile(moduleName) {
    const dir = path.join(process.cwd(), 'builtin_packages', '_generated', sinkList.hash);
    const file = path.join(dir, moduleName.replace(/\//g, '+') + '.js');
    if (!fs.existsSync(file)) {
        fs.mkdirSync(dir, { recursive: true });
        fs.writeFileSync(file, generate(moduleName));
    }
    return file;
}

// the model of a listed module (or of a package that re-exports one), or null
function sinkModel(moduleName) {
    const list = loadSinkList();
    if (!list) return null;
    let name = moduleName.startsWith('node:') ? moduleName.slice('node:'.length) : moduleName;
    name = list.aliases.get(name) || name;
    return list.modules.has(name) ? modelFile(name) : null;
}

// always, for their kinds: Node.js, the editor's API, and the platforms of the roles action and mcp (the user's
// decision, 2026-12-16: the step inputs of a GitHub Action and the arguments of MCP tools are sources of FAST+)
const SOURCE_MODELS = {
    readline: ['stdin', 'readline.js'],
    vscode: ['vsplugin', 'vscode.js'],
    fastmcp: ['mcptool', 'fastmcp.js'],
    '@actions/core': ['ghaction', 'actions-core.js'],
    '@actions/github': ['ghaction', 'actions-github.js'],
};
// third-party packages: only those that FAST_PACKAGES lists
const PACKAGE_MODELS = {
    express: ['remote', 'express.js'],
    koa: ['remote', 'koa.js'],
    'koa-router': ['remote', 'koa-router.js'],
    '@koa/router': ['remote', 'koa-router.js'],
};
// the MCP SDK's server modules (@modelcontextprotocol/sdk/server/mcp.js, index.js, stdio.js, ...; the package
// @modelcontextprotocol/server of the SDK's version 2)
const MCP_SERVERS = { '@modelcontextprotocol/sdk': '@modelcontextprotocol/sdk/server', '@modelcontextprotocol/server': '@modelcontextprotocol/server' };

let packageList;

// FAST_PACKAGES: {sources: the packages named by the list's sources, reexports}; both empty when it is unset
function listedPackages() {
    if (packageList) return packageList;
    const file = process.env.FAST_PACKAGES;
    const doc = file ? JSON.parse(fs.readFileSync(file, 'utf8')) : {};
    const sources = new Set();
    for (const row of doc.sources || []) for (const p of row.packages) sources.add(p);
    return (packageList = { sources: sources, reexports: doc.reexports || {} });
}

// the source model of a module for the enabled kinds, or null
function sourceModel(moduleName) {
    if (!process.env.FAST_SOURCES) return null;
    const name = moduleName.startsWith('node:') ? moduleName.slice('node:'.length) : moduleName;
    let model = SOURCE_MODELS[name];
    if (!model) {
        const listed = listedPackages().sources;
        if (listed.has(name)) model = PACKAGE_MODELS[name];
        for (const p in MCP_SERVERS) {
            if (name.startsWith(MCP_SERVERS[p])) model = ['mcptool', 'mcp-sdk.js'];
        }
    }
    if (!model || !process.env.FAST_SOURCES.split(',').includes(model[0])) return null;
    return path.join(PACKAGES, 'sources', model[1]);
}

module.exports = { sinkModel, sourceModel };
