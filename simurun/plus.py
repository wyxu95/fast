"""FAST+ switches of the analysis, all off unless their environment variable is set (stock FAST otherwise):

FAST_SOURCES=<kinds>   the sources of the case's roles, as the evaluation pipeline's ROLE_SOURCES names them:
    export        the parameters of the exported functions: in module mode (-m) FAST runs every exported function, with
                  tainted arguments only with export, so that the code inside runs for every role (a server it
                  starts, an extension's activate)
    remote        the requests of FAST's http, https, net and express models; with FAST_PACKAGES, the route
                  handlers and middleware of express, koa and koa-router as the list names them
                  (builtin_packages/sources/); FAST's own path-traversal rule, which knows a request by its
                  variable's name, needs remote
    commandargs   process.argv (and the yargs model)
    environment   process.env
    stdin         process.stdin, and the lines of readline (builtin_packages/sources/readline.js)
    file          the content that fs.readFile and fs.readFileSync return
    vsplugin      as jelly-taint's docs/sources-and-sinks.md: vscode settings (get, inspect), documents (and their
                  listeners), workspace.fs.readFile, findFiles and registerUriHandler Uris
                  (builtin_packages/sources/vscode.js)
    ghaction      @actions/core getInput and getMultilineInput, the fields of @actions/github context.payload that an
                  event's sender writes (builtin_packages/sources/)
    mcptool       the arguments of an MCP server's tool handlers: the MCP SDK's server modules (McpServer.tool,
                  registerTool, Server.setRequestHandler) and fastmcp (FastMCP.addTool)
  A kind that is not listed taints nothing; the process object is no longer tainted as a whole.
FAST_PT_ANY_SOURCE=1   path traversal is also any source that reaches the path of an fs function
    (sink_hqbpillvul_fs_read of FAST's fs model, sink_hqbpillvul_fs_path of FAST_SINK_LIST's models), with no
    response write; FAST's own rule (a request's URL, a file read, a response write) stays.
FAST_ROBUST_BUILTINS=1  two crashes of FAST's Python models of builtins: a model that raises IndexError (Math.sqrt()
    without an argument) gives no result, as FAST already does for a TypeError of a model, instead of ending the run;
    Object.values and Object.entries of a wildcard object no longer return a list inside their list of objects (which
    ended the run with "unhashable type: 'list'").
FAST_NATIVE_MODELS=1  models of native functions that FAST lacks or that lose the value (modeled_js_builtins.py
    setup_native_models, modeled_builtin_modules.py): String(x) returns x (FAST's String returned `this`); Array.from;
    Object.fromEntries; Object.values and Object.entries (in order, with the data flow from the object; an unknown
    object goes to FAST's own model); concat (an
    empty array, an argument that is no array); JSON.stringify of an object (its properties' values); Promise.all;
    util.format with any format (FAST's model dropped the argument of a specifier); path.format; the global URL. A
    model of a function FAST models already takes the place of FAST's; the new functions get node ids of their own
    (new_ids), so that all other nodes keep their ids. util.promisify(f) returns f itself (util and node:util, every
    vulnerability type), for a require in a file with the word promisify: all other files load util as before.
FAST_SINK_LIST and FAST_PACKAGES are switches of the module resolver (esprima-csv/plus.js).
"""
import os

_sources = os.environ.get('FAST_SOURCES')
KINDS = None if _sources is None else {k for k in _sources.split(',') if k}

PT_ANY_SOURCE = bool(os.environ.get('FAST_PT_ANY_SOURCE'))
PT_SINKS = ['sink_hqbpillvul_fs_read', 'sink_hqbpillvul_fs_path']


def enabled(kind):
    """A source kind taints: always in stock FAST (FAST_SOURCES unset)."""
    return KINDS is None or kind in KINDS


# the models whose __OpgTaintedFakeArg values are a source kind
MODEL_KINDS = {'http.js': 'remote', 'https.js': 'remote', 'net.js': 'remote', 'express.js': 'remote',
               'readline.js': 'stdin', 'actions-core.js': 'ghaction', 'actions-github.js': 'ghaction',
               'vscode.js': 'vsplugin', 'mcp-sdk.js': 'mcptool', 'fastmcp.js': 'mcptool',
               'koa.js': 'remote', 'koa-router.js': 'remote'}


def model_taints(file_path):
    """A tainted fake argument made in this model file is tainted (a model of no kind: always)."""
    kind = MODEL_KINDS.get(os.path.basename(file_path or ''))
    return kind is None or enabled(kind)


def user_input_files():
    """The models where a path that starts is user input (TraceRule.has_user_input)."""
    if KINDS is None:
        return ['http.js', 'process.js', 'yargs.js']
    files = []
    if enabled('remote'):
        files.append('http.js')
    if enabled('commandargs') or enabled('environment'):
        files.append('process.js')
    if enabled('commandargs'):
        files.append('yargs.js')
    return files


SINK_LIST = bool(os.environ.get('FAST_SINK_LIST'))


def is_model_path(file_path, builtin_path):
    """A file of FAST's models: builtin_packages/, and with FAST_SINK_LIST the models it generates in the run's folder
    (builtin_packages/_generated/ there, esprima-csv/plus.js)."""
    return file_path.startswith(builtin_path) or (SINK_LIST and '/builtin_packages/_generated/' in file_path)


# FAST_ROBUST_BUILTINS: the errors of a builtin's Python model that end its call, not the run, besides FAST's TypeError
ROBUST_BUILTINS = bool(os.environ.get('FAST_ROBUST_BUILTINS'))
BUILTIN_ERRORS = (IndexError,) if ROBUST_BUILTINS else ()

NATIVE_MODELS = bool(os.environ.get('FAST_NATIVE_MODELS'))


def new_ids(G, create):
    """Run create() with node ids from a range of their own (from 10**9), so that the ids of all other nodes stay as
    without the switch: FAST's exploration follows the order of node ids in its sets, and one more builtin node
    changed the run time of a case from 76 s to more than 300 s."""
    saved = G.cur_id
    G.cur_id = getattr(G, 'plus_next_id', 10 ** 9)
    before = G.graph.number_of_nodes()
    result = create()
    G.plus_next_id = G.cur_id
    G.plus_node_count += G.graph.number_of_nodes() - before
    G.cur_id = saved
    return result


def file_has_word(path, word):
    if not path or not os.path.isfile(path):
        return False
    with open(path, errors='replace') as f:
        return word in f.read()
