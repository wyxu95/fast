// FAST_SOURCES ghaction (esprima-csv/plus.js), as jelly-taint's docs/sources-and-sinks.md ("GitHub Actions (ghaction)")
// defines it: of context.payload only the fields that the event's sender writes (GitHub's hardening guide); context.ref,
// sha, actor, eventName, workflow, job, action, repo and issue and the other payload fields are no sources.
function payload() {
  var OPGen_TAINTED_VAR_ghaction = new __OpgTaintedFakeArg();
  var t = OPGen_TAINTED_VAR_ghaction;
  return {
    issue: { title: t, body: t },
    pull_request: { title: t, body: t, head: { ref: t, label: t, repo: { default_branch: t } } },
    comment: { body: t },
    review: { body: t },
    review_comment: { body: t },
    discussion: { title: t, body: t },
    pages: [{ page_name: t }],
    commits: [{ message: t, author: { name: t, email: t } }],
    head_commit: { message: t, author: { name: t, email: t } }
  };
}

module.exports = {
  context: {
    payload: payload(),
    eventName: '',
    ref: '',
    sha: '',
    actor: '',
    workflow: '',
    job: '',
    action: '',
    repo: { owner: '', repo: '' },
    issue: { owner: '', repo: '', number: 0 }
  }
};
