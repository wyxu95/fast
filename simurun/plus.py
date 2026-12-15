"""FAST+ switches of the analysis, all off unless their environment variable is set (stock FAST otherwise):

FAST_SOURCES=<kinds>   the sources of the case's roles, as the evaluation pipeline's ROLE_SOURCES names them:
    export        the parameters of the exported functions, called with tainted arguments in module mode (-m)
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
    ghaction      only with FAST_PACKAGES: @actions/core getInput and getMultilineInput, the fields of @actions/github
                  context.payload that an event's sender writes (builtin_packages/sources/)
    mcptool       only with FAST_PACKAGES: the arguments of an MCP server's tool handlers: the MCP SDK's server
                  modules (McpServer.tool, registerTool, Server.setRequestHandler) and fastmcp (FastMCP.addTool)
  A kind that is not listed taints nothing; the process object is no longer tainted as a whole.
FAST_PT_ANY_SOURCE=1   path traversal is also any source that reaches the path of an fs function
    (sink_hqbpillvul_fs_read of FAST's fs model, sink_hqbpillvul_fs_path of FAST_SINK_LIST's models), with no
    response write; FAST's own rule (a request's URL, a file read, a response write) stays.
FAST_ROBUST_BUILTINS=1  two crashes of FAST's Python models of builtins: a model that raises IndexError (Math.sqrt()
    without an argument) gives no result, as FAST already does for a TypeError of a model, instead of ending the run;
    Object.values and Object.entries of a wildcard object no longer return a list inside their list of objects (which
    ended the run with "unhashable type: 'list'").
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
