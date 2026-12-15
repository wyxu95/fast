#!/usr/bin/env node

const fs = require('fs');
const os = require('os');
const path = require('path');
const builtInModules = require('module').builtinModules;
const ansicolor = require('ansicolor').nice;
const plus = require('./plus.js');

// FAST_BABEL: TypeScript and JSX sources are modules too
const SOURCE_EXTENSIONS = process.env.FAST_BABEL ? ['.ts', '.tsx', '.mts', '.cts', '.jsx'] : [];

function searchModule(moduleName, requiredBy) {
    // FAST_SINK_LIST, FAST_SOURCES (plus.js): the models of listed sink modules and of source modules come first
    const plusModel = plus.sourceModel(moduleName) || plus.sinkModel(moduleName);
    if (plusModel) {
        console.error(`Package ${moduleName} found at ${plusModel}.`.white.inverse);
        return [plusModel, path.dirname(plusModel)];
    }
    var selfBuiltPackages = ['yargs', 'execa', 'express', 'send', 'async', 'mz/child_process', 'denodeify','commander', 'platform-command', 'grunt', 'pm', 'boom', 'async'];
    selfBuiltPackages = selfBuiltPackages.concat(['mongodb', 'monk']);
    // FAST_NO_PACKAGE_MODELS (Wenyuan's fix 07404f5): the packages above come from node_modules, not from FAST's models
    if (process.env.FAST_NO_PACKAGE_MODELS) selfBuiltPackages = [];
    if (builtInModules.includes(moduleName) || selfBuiltPackages.indexOf(moduleName) >= 0) {
        // console.error(`${moduleName.blue.bright} is a built-in module.`);
        let searchPaths = new Set();
        let currentSearchPath = __dirname;
        // search JavaScript-modeled built-in modules
        while (currentSearchPath != path.resolve(currentSearchPath, '..')) {
            searchPaths.add(path.resolve(currentSearchPath, 'builtin_packages'));
            currentSearchPath = path.resolve(currentSearchPath, '..');
        }
        for (let p of searchPaths) {
            filePath = path.resolve(p, moduleName + '.js');
            if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
                console.error(`Package ${moduleName} found at ${filePath}.`.white.inverse);
                return [filePath, p];
            }
        }
        // unmodeled built-in modules
        return ['built-in', 'built-in'];
    }
    // FAST_NO_DEPS: a package required by name (from node_modules) is not loaded: FAST models its calls as calls of an
    // unknown function, as for a package that is not installed; the package's own files (relative or absolute paths)
    // are loaded
    if (process.env.FAST_NO_DEPS && !moduleName.startsWith('.') && !path.isAbsolute(moduleName)) {
        console.error(`Error: required package ${moduleName} not found (FAST_NO_DEPS).`.lightRed.inverse);
        return [undefined, undefined];
    }
    let searchPaths = new Set();
    if (fs.existsSync(requiredBy) && fs.statSync(requiredBy).isFile()) {
        requiredBy = path.resolve(requiredBy, '..');
    }
    searchPaths.add(requiredBy); // TODO: logic is not the same as Node
    let currentSearchPath = requiredBy;
    while (currentSearchPath != path.resolve(currentSearchPath, '..')) { // this probably will only work under Linux/Unix
        searchPaths.add(path.resolve(currentSearchPath, 'node_modules'));
        currentSearchPath = path.resolve(currentSearchPath, '..');
    }
    searchPaths.add('/node_modules');
    searchPaths.add(path.resolve(os.homedir(), '.node_modules'));
    searchPaths.add(path.resolve(os.homedir(), '.node_libraries'));
    searchPaths.add(path.resolve(os.homedir(), 'packagecrawler'));
    console.error(`Searching ${moduleName.blue.bright} in ${Array.from(searchPaths).toString().green}`);
    let found = false;
    let mainPath, modulePath;
    for (let p of searchPaths) {
        let currentPath = path.resolve(p, moduleName);
        // search file
        // console.error(currentPath);
        if (fs.existsSync(currentPath) && fs.statSync(currentPath).isFile()) {
            console.error(`Package ${moduleName} found at ${currentPath}`.white.inverse);
            found = true;
            modulePath = currentPath;
            mainPath = currentPath;
            break;
        }
        if (!found) {
            // search directory
            currentPath = path.resolve(p, moduleName);
            // console.error(currentPath);
            if (fs.existsSync(currentPath) && fs.statSync(currentPath).isDirectory()) {
                mainPath = searchMain(currentPath);
                if (mainPath != null) {
                    console.error(`Package ${moduleName} found at ${mainPath}.`.white.inverse);
                    found = true;
                    modulePath = currentPath;
                    break;
                }
            }
        }
        if (!found && !moduleName.endsWith('.js')){
            currentPath += '.js';
            if (fs.existsSync(currentPath) && fs.statSync(currentPath).isFile()) {
                console.error(`Package ${moduleName} found at ${currentPath}`.white.inverse);
                found = true;
                modulePath = currentPath;
                mainPath = currentPath;
                break;
            }
        }
        if (!found && SOURCE_EXTENSIONS.length) {
            // './foo' or './foo.js' for foo.ts (the import of a TypeScript source), or a folder's index.ts
            const base = path.resolve(p, moduleName);
            const stem = base.replace(/\.(c|m)?js$/, '');
            const hit = SOURCE_EXTENSIONS.map(e => stem + e).concat(SOURCE_EXTENSIONS.map(e => path.join(base, 'index' + e)))
                .find(c => fs.existsSync(c) && fs.statSync(c).isFile());
            if (hit) {
                console.error(`Package ${moduleName} found at ${hit}`.white.inverse);
                found = true;
                modulePath = hit;
                mainPath = hit;
                break;
            }
        }
    }
    if (!found) {
        console.error(`Error: required package ${moduleName} not found.`.lightRed.inverse);
    }
    return [mainPath, modulePath];
}

function searchMain(packagePath) {
    // check if package.json exists
    let jsonPath = path.resolve(packagePath, 'package.json');
    let main;
    if (fs.existsSync(jsonPath) && fs.statSync(jsonPath).isFile()) {
        try {
            main = JSON.parse(fs.readFileSync(jsonPath, 'utf8'))['main'];
        } catch (e) {
            console.error(`Error: package.json (${jsonPath}) does not include main field.`.lightRed.inverse);
        }
    }
    main = main || 'index.js';
    let mainPath = path.resolve(packagePath, main);
    if (fs.existsSync(mainPath) && fs.statSync(mainPath).isDirectory()) {
        mainPath = path.resolve(mainPath, 'index.js');
    }
    if (fs.existsSync(mainPath) && fs.statSync(mainPath).isFile()) {
        return mainPath;
    }
    mainPath += '.js';
    if (fs.existsSync(mainPath) && fs.statSync(mainPath).isFile()) {
        return mainPath;
    }
    return null;
}

module.exports.searchModule = searchModule;
module.exports.searchMain = searchMain;

if (require.main === module) {
    if (process.argv.length != 4) {
        console.error('Wrong arguments, usage: search.js <module name> <search path>');
    } else {
        var mainPath, modulePath;
        [mainPath, modulePath] = searchModule(process.argv[2], process.argv[3]);
        if (mainPath && modulePath){
            console.log(mainPath);
            console.log(modulePath);
        } else {
            console.log();
        }
    }
}
