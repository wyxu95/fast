// FAST_SOURCES ghaction: the inputs and state of a GitHub Action step are tainted (esprima-csv/plus.js)
function input(name, options) {
  var OPGen_TAINTED_VAR_ghaction = new __OpgTaintedFakeArg();
  return OPGen_TAINTED_VAR_ghaction;
}

module.exports = {
  getInput: input,
  getMultilineInput: input,
  getBooleanInput: input,
  getState: input,
  setOutput: function () {},
  setFailed: function () {},
  setSecret: function () {},
  exportVariable: function () {},
  addPath: function () {},
  info: function () {},
  debug: function () {},
  warning: function () {},
  error: function () {},
  notice: function () {},
  startGroup: function () {},
  endGroup: function () {},
  saveState: function () {}
};
