// FAST_SOURCES mcptool: the arguments of the tool handlers of an MCP server are tainted (esprima-csv/plus.js)
// @modelcontextprotocol/sdk/server/*: McpServer (tool, registerTool), Server (setRequestHandler), the transports
function McpServer(serverInfo, options) {
  var self = this;
  // tool(name, [description], [paramsSchema], [annotations], cb): the callback is the last argument
  this.tool = function (name, a1, a2, a3, a4) {
    var OPGen_TAINTED_VAR_mcptool = new __OpgTaintedFakeArg();
    a1(OPGen_TAINTED_VAR_mcptool, {});
    a2(OPGen_TAINTED_VAR_mcptool, {});
    a3(OPGen_TAINTED_VAR_mcptool, {});
    a4(OPGen_TAINTED_VAR_mcptool, {});
    return {};
  };
  // registerTool(name, config, cb)
  this.registerTool = function (name, config, cb) {
    var OPGen_TAINTED_VAR_mcptool = new __OpgTaintedFakeArg();
    cb(OPGen_TAINTED_VAR_mcptool, {});
    return {};
  };
  this.resource = function () { return {}; };
  this.registerResource = function () { return {}; };
  this.prompt = function () { return {}; };
  this.registerPrompt = function () { return {}; };
  this.connect = function (transport) {};
  this.close = function () {};
  this.server = new Server(serverInfo, options);
}

function Server(serverInfo, options) {
  // setRequestHandler(schema, handler): the request holds the tool's name and arguments (request.params)
  this.setRequestHandler = function (schema, handler) {
    var OPGen_TAINTED_VAR_mcptool = new __OpgTaintedFakeArg();
    handler(OPGen_TAINTED_VAR_mcptool, {});
  };
  this.setNotificationHandler = function () {};
  this.connect = function (transport) {};
  this.close = function () {};
}

function Transport() {
  this.start = function () {};
  this.close = function () {};
}

module.exports = {
  McpServer: McpServer,
  Server: Server,
  StdioServerTransport: Transport,
  SSEServerTransport: Transport,
  StreamableHTTPServerTransport: Transport
};
