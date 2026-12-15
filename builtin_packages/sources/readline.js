// FAST_SOURCES stdin: the lines that readline reads are tainted (esprima-csv/plus.js)
function Interface(options) {
  var self = this;
  this.on = function (event, cb) {
    var OPGen_TAINTED_VAR_stdin = new __OpgTaintedFakeArg();
    cb(OPGen_TAINTED_VAR_stdin);
    return self;
  };
  this.once = this.on;
  this.question = function (query, options, cb) {
    var OPGen_TAINTED_VAR_stdin = new __OpgTaintedFakeArg();
    options(OPGen_TAINTED_VAR_stdin);
    cb(OPGen_TAINTED_VAR_stdin);
  };
  this.close = function () {};
  this.prompt = function () {};
  this.setPrompt = function () {};
  this.write = function () {};
}

function createInterface(options) {
  return new Interface(options);
}

module.exports = {
  createInterface: createInterface,
  Interface: Interface
};
