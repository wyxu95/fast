// FAST_SOURCES vsplugin: the workspace and external inputs of a VS Code extension (esprima-csv/plus.js), as jelly-taint's
// docs/sources-and-sinks.md ("VS Code extensions (vsplugin)") defines them. Other vscode members are not modeled.
function value() {
  var OPGen_TAINTED_VAR_vsplugin = new __OpgTaintedFakeArg();
  return OPGen_TAINTED_VAR_vsplugin;
}

// a setting: get(key) and a property read are sources; of inspect(key) workspaceValue and workspaceFolderValue
// (the methods are the object's own; its other properties come from a tainted prototype)
function configuration() {
  var config = Object.create(value());
  config.get = function (key, defaultValue) { return value(); };
  config.inspect = function (key) {
    return { key: key, workspaceValue: value(), workspaceFolderValue: value() };
  };
  config.has = function () { return true; };
  config.update = function () { return Promise.resolve(); };
  return config;
}

// a document: getText(), fileName and uri.fsPath
function document() {
  return {
    getText: function () { return value(); },
    fileName: value(),
    uri: { fsPath: value() }
  };
}

var workspace = {
  getConfiguration: function (section, scope) { return configuration(); },
  openTextDocument: function () { return Promise.resolve(document()); },
  onDidOpenTextDocument: function (listener) { listener(document()); return { dispose: function () {} }; },
  onDidSaveTextDocument: function (listener) { listener(document()); return { dispose: function () {} }; },
  onDidChangeTextDocument: function (listener) { listener({ document: document() }); return { dispose: function () {} }; },
  fs: { readFile: function (uri) { return Promise.resolve(value()); } },
  findFiles: function () { return Promise.resolve([{ fsPath: value(), path: value() }]); }
};

var window = {
  activeTextEditor: { document: document() },
  registerUriHandler: function (handler) {
    handler.handleUri({ query: value(), path: value(), fsPath: value() });
    return { dispose: function () {} };
  }
};

module.exports = { workspace: workspace, window: window };
