// FAST_SOURCES remote: a Koa context is tainted (esprima-csv/plus.js): the middleware of use() runs with it
function Koa() {
  var app = this;
  this.use = function (fn) {
    var OPGen_TAINTED_VAR_url = new __OpgTaintedFakeArg();
    fn(OPGen_TAINTED_VAR_url, function () {});
    return app;
  };
  this.listen = function () { return {}; };
  this.callback = function () { return function () {}; };
  this.on = function () { return app; };
  this.context = {};
}

module.exports = Koa;
module.exports.default = Koa;
