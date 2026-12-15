// FAST_SOURCES remote: a Hapi request is tainted (esprima-csv/plus.js): the handlers of server.route (a route or an
// array of routes; handler or options.handler or config.handler) and the extensions of server.ext run with it
function Toolkit() {
  var self = this;
  this.response = function (value) { sink_hqbpillvul_http_write(value); return self; };
  this.file = function (loc) { sink_hqbpillvul_http_sendFile(loc); return self; };
  this.redirect = function () { return self; };
  this.code = function () { return self; };
  this.header = function () { return self; };
  this.continue = {};
}

function handle(route) {
  var OPGen_TAINTED_VAR_url = new __OpgTaintedFakeArg();
  var h = new Toolkit();
  route.handler(OPGen_TAINTED_VAR_url, h);
  route.options.handler(OPGen_TAINTED_VAR_url, h);
  route.config.handler(OPGen_TAINTED_VAR_url, h);
}

function Server(options) {
  var server = this;
  this.route = function (routes) {
    handle(routes);
    routes.forEach(function (route) { handle(route); });
  };
  this.ext = function (event, fn) {
    var OPGen_TAINTED_VAR_url = new __OpgTaintedFakeArg();
    fn(OPGen_TAINTED_VAR_url, new Toolkit());
    event.method(OPGen_TAINTED_VAR_url, new Toolkit());
  };
  this.register = function (plugin, options) {
    plugin.register(server, {});
    plugin.plugin.register(server, {});
  };
  this.start = function () { return {}; };
  this.stop = function () { return {}; };
  this.initialize = function () { return {}; };
  this.inject = function () { return {}; };
  this.state = function () {};
  this.auth = { strategy: function () {}, default: function () {}, scheme: function () {} };
}

module.exports = {
  server: function (options) { return new Server(options); },
  Server: Server
};
