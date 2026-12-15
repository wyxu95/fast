// FAST_SOURCES mcptool: the arguments of the tools of a FastMCP server are tainted (esprima-csv/plus.js)
function FastMCP(options) {
  // addTool({name, description, parameters, execute(args, context)})
  this.addTool = function (tool) {
    var OPGen_TAINTED_VAR_mcptool = new __OpgTaintedFakeArg();
    tool.execute(OPGen_TAINTED_VAR_mcptool, {});
  };
  this.addTools = function () {};
  this.addResource = function () {};
  this.addResourceTemplate = function () {};
  this.addPrompt = function () {};
  this.on = function () {};
  this.start = function (options) {};
  this.stop = function () {};
}

module.exports = { FastMCP: FastMCP };
