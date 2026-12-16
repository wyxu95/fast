// FAST_IMPORT_HELPERS: the import helpers of compiled TypeScript and Babel code, applied to require('<literal>'), give the
// module itself, so that FAST follows the module. FAST runs a call of the package's own function at a module's top level
// only later (its first pass returns it as unresolved), so `const fs_1 = __importDefault(require("fs"))` bound fs_1 to
// an unknown object, and `fs_1.default.readFileSync(x)` was no call of FAST's fs model.
//   __importStar(R), _interopRequireWildcard(R),
//   __importDefault(R), _interopRequireDefault(R)      (R.__esModule ? R : {default: R})
//   also as a method, such as tslib_1.__importDefault(R) (TypeScript's importHelpers, through the tslib package)
// R is a call require('<literal>'). FAST takes both branches of the conditional, so x.f reaches the module's f, and
// x.default reaches a module without __esModule (Node.js's, a CommonJS package; the helpers put it under default) and
// the default export of a module compiled from an ES module. A file without such a call keeps its tree as it is.
'use strict';

const SKIP = new Set(['loc', 'range', 'leadingComments', 'trailingComments', 'innerComments', 'comments', 'tokens', 'errors']);
const HELPERS = new Set(['__importStar', '_interopRequireWildcard', '__importDefault', '_interopRequireDefault']);

function at(place, node) {
    node.loc = place.loc;
    node.range = place.range;
    return node;
}

// an identifier that the source does not hold: its text is its name (getCode in main.js)
function ident(name, place) {
    return at(place, { type: 'Identifier', name: name, syntheticCode: name });
}

// require('<literal>')
function isRequire(node) {
    return node && node.type === 'CallExpression' && node.callee.type === 'Identifier' && node.callee.name === 'require'
        && node.arguments.length === 1 && node.arguments[0].type === 'Literal'
        && typeof node.arguments[0].value === 'string';
}

// the name of a helper call's callee: __importDefault, or tslib_1.__importDefault (TypeScript's importHelpers)
function helperName(callee) {
    if (callee.type === 'Identifier') return callee.name;
    if (callee.type === 'MemberExpression' && !callee.computed && callee.property.type === 'Identifier') return callee.property.name;
    return null;
}

function copy(node) {
    return JSON.parse(JSON.stringify(node));
}

function rewrite(node) {
    if (node.type !== 'CallExpression' || !HELPERS.has(helperName(node.callee)) || node.arguments.length !== 1
        || !isRequire(node.arguments[0])) return node;
    const r = node.arguments[0];
    const esModule = at(node, { type: 'MemberExpression', computed: false, object: copy(r), property: ident('__esModule', node) });
    const wrapped = at(node, { type: 'ObjectExpression', properties: [at(node, { type: 'Property', kind: 'init',
        key: ident('default', node), computed: false, value: copy(r), method: false, shorthand: false })] });
    return at(node, { type: 'ConditionalExpression', test: esModule, consequent: r, alternate: wrapped });
}

function walk(node) {
    if (Array.isArray(node)) {
        for (let i = 0; i < node.length; i++) node[i] = walk(node[i]);
        return node;
    }
    if (!node || typeof node !== 'object' || typeof node.type !== 'string') return node;
    for (const k of Object.keys(node)) {
        if (!SKIP.has(k)) node[k] = walk(node[k]);
    }
    return rewrite(node);
}

module.exports = walk;
