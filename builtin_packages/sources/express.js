// FAST_SOURCES remote: an Express request is tainted (esprima-csv/plus.js). Every function argument of a route call
// (get, post, ..., use, all) is a handler or middleware and runs with a tainted request.
function Response() {
  var self = this;
  this.write = function (value) { sink_hqbpillvul_http_write(value); return true; };
  this.end = function (value) { sink_hqbpillvul_http_write(value); return self; };
  this.send = function (value) { sink_hqbpillvul_http_write(value); return self; };
  this.json = function (value) { sink_hqbpillvul_http_write(value); return self; };
  this.render = function (loc, value) { sink_hqbpillvul_http_write(loc, value); };
  this.sendFile = function (loc) { sink_hqbpillvul_http_sendFile(loc); };
  this.download = function (loc) { sink_hqbpillvul_http_sendFile(loc); };
  this.setHeader = function (key, value) { sink_hqbpillvul_http_setHeader(value); return self; };
  this.set = function (key, value) { sink_hqbpillvul_http_setHeader(value); return self; };
  this.status = function () { return self; };
  this.type = function () { return self; };
  this.redirect = function () {};
}

function handle(a0, a1, a2, a3, a4, a5) {
  var OPGen_TAINTED_VAR_url = new __OpgTaintedFakeArg();
  var res = new Response();
  var next = function () {};
  a0(OPGen_TAINTED_VAR_url, res, next);
  a1(OPGen_TAINTED_VAR_url, res, next);
  a2(OPGen_TAINTED_VAR_url, res, next);
  a3(OPGen_TAINTED_VAR_url, res, next);
  a4(OPGen_TAINTED_VAR_url, res, next);
  a5(OPGen_TAINTED_VAR_url, res, next);
}

function App() {
  var app = this;
  this.get = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.post = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.put = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.delete = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.patch = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.options = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.head = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.all = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.use = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return app; };
  this.param = function (name, fn) { handle(fn); return app; };
  this.route = function (path) { return app; };
  this.listen = function () { return {}; };
  this.set = function () { return app; };
  this.engine = function () { return app; };
}

function express() {
  return new App();
}
express.Router = function () { return new App(); };
express.static = function () { return function () {}; };
express.json = function () { return function () {}; };
express.urlencoded = function () { return function () {}; };
express.raw = function () { return function () {}; };
express.text = function () { return function () {}; };

module.exports = express;
