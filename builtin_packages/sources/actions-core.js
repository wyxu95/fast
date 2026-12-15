// FAST_SOURCES ghaction: the step inputs of a GitHub Action are tainted (esprima-csv/plus.js), as jelly-taint's
// docs/sources-and-sinks.md ("GitHub Actions (ghaction)") defines them: getInput and getMultilineInput. getBooleanInput
// delivers a boolean and getState what the same Action saved: no sources.
function input(name, options) {
  var OPGen_TAINTED_VAR_ghaction = new __OpgTaintedFakeArg();
  return OPGen_TAINTED_VAR_ghaction;
}

function multilineInput(name, options) {
  var OPGen_TAINTED_VAR_ghaction = new __OpgTaintedFakeArg();
  return [OPGen_TAINTED_VAR_ghaction];
}

module.exports = {
  getInput: input,
  getMultilineInput: multilineInput,
  getBooleanInput: function () { return false; },
  getState: function () { return ''; },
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
