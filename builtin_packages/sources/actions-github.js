// FAST_SOURCES ghaction: the event payload of a GitHub Action run is tainted (esprima-csv/plus.js)
var OPGen_TAINTED_VAR_ghaction = new __OpgTaintedFakeArg();

module.exports = {
  context: {
    payload: OPGen_TAINTED_VAR_ghaction,
    eventName: OPGen_TAINTED_VAR_ghaction,
    ref: OPGen_TAINTED_VAR_ghaction,
    sha: OPGen_TAINTED_VAR_ghaction,
    actor: OPGen_TAINTED_VAR_ghaction,
    repo: { owner: OPGen_TAINTED_VAR_ghaction, repo: OPGen_TAINTED_VAR_ghaction },
    issue: { owner: OPGen_TAINTED_VAR_ghaction, repo: OPGen_TAINTED_VAR_ghaction, number: OPGen_TAINTED_VAR_ghaction }
  },
  getOctokit: function () { return {}; }
};
