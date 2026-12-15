// FAST_SOURCES remote: the middleware of a Koa router's routes runs with a tainted context (esprima-csv/plus.js)
function handle(a0, a1, a2, a3, a4, a5) {
  var OPGen_TAINTED_VAR_url = new __OpgTaintedFakeArg();
  var next = function () {};
  a0(OPGen_TAINTED_VAR_url, next);
  a1(OPGen_TAINTED_VAR_url, next);
  a2(OPGen_TAINTED_VAR_url, next);
  a3(OPGen_TAINTED_VAR_url, next);
  a4(OPGen_TAINTED_VAR_url, next);
  a5(OPGen_TAINTED_VAR_url, next);
}

function Router(options) {
  var router = this;
  this.get = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return router; };
  this.post = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return router; };
  this.put = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return router; };
  this.delete = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return router; };
  this.del = this.delete;
  this.patch = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return router; };
  this.all = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return router; };
  this.use = function (a0, a1, a2, a3, a4, a5) { handle(a0, a1, a2, a3, a4, a5); return router; };
  this.param = function (name, fn) { handle(fn); return router; };
  this.prefix = function () { return router; };
  this.routes = function () { return function () {}; };
  this.middleware = this.routes;
  this.allowedMethods = function () { return function () {}; };
}

module.exports = Router;
module.exports.default = Router;
module.exports.Router = Router;
