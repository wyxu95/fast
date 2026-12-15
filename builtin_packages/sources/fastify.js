// FAST_SOURCES remote: a Fastify request is tainted (esprima-csv/plus.js): the handlers of the route shortcuts and of
// route(), the hooks, and the routes of the registered plugins run with a tainted request.
function Reply() {
  var self = this;
  this.send = function (value) { sink_hqbpillvul_http_write(value); return self; };
  this.code = function () { return self; };
  this.status = function () { return self; };
  this.header = function (key, value) { sink_hqbpillvul_http_setHeader(value); return self; };
  this.type = function () { return self; };
  this.redirect = function () { return self; };
}

function handle(a0, a1, a2, a3) {
  var OPGen_TAINTED_VAR_url = new __OpgTaintedFakeArg();
  var reply = new Reply();
  var done = function () {};
  a0(OPGen_TAINTED_VAR_url, reply, done);
  a1(OPGen_TAINTED_VAR_url, reply, done);
  a2(OPGen_TAINTED_VAR_url, reply, done);
  a3(OPGen_TAINTED_VAR_url, reply, done);
}

function Fastify(options) {
  var app = this;
  // get(path, [options], handler); options can hold preHandler and onRequest hooks
  this.get = function (path, a1, a2) { handle(a1, a2); if (a1) handle(a1.handler, a1.preHandler, a1.onRequest); return app; };
  this.post = function (path, a1, a2) { handle(a1, a2); if (a1) handle(a1.handler, a1.preHandler, a1.onRequest); return app; };
  this.put = function (path, a1, a2) { handle(a1, a2); if (a1) handle(a1.handler, a1.preHandler, a1.onRequest); return app; };
  this.delete = function (path, a1, a2) { handle(a1, a2); if (a1) handle(a1.handler, a1.preHandler, a1.onRequest); return app; };
  this.patch = function (path, a1, a2) { handle(a1, a2); if (a1) handle(a1.handler, a1.preHandler, a1.onRequest); return app; };
  this.options = function (path, a1, a2) { handle(a1, a2); if (a1) handle(a1.handler, a1.preHandler, a1.onRequest); return app; };
  this.head = function (path, a1, a2) { handle(a1, a2); if (a1) handle(a1.handler, a1.preHandler, a1.onRequest); return app; };
  this.all = function (path, a1, a2) { handle(a1, a2); if (a1) handle(a1.handler, a1.preHandler, a1.onRequest); return app; };
  this.route = function (route) { handle(route.handler, route.preHandler, route.onRequest, route.preValidation); return app; };
  this.addHook = function (name, fn) { handle(fn); return app; };
  this.register = function (plugin, opts) { plugin(app, {}, function () {}); return app; };
  this.decorate = function () { return app; };
  this.decorateRequest = function () { return app; };
  this.decorateReply = function () { return app; };
  this.setErrorHandler = function () { return app; };
  this.listen = function () { return {}; };
  this.ready = function () { return {}; };
  this.close = function () { return {}; };
}

function fastify(options) {
  return new Fastify(options);
}
fastify.default = fastify;
fastify.fastify = fastify;

module.exports = fastify;
