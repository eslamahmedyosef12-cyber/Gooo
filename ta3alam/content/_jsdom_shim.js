// Dev-only helper (content build machine only): gives lesson examples a real
// DOM via jsdom so browser code can actually run and its real output is stored.
// Only preloaded when a JavaScript lesson example mentions document/window.
const base = process.env.JSDOM_DIR || '/tmp/jsd/node_modules/jsdom';
const { JSDOM } = require(base);
const dom = new JSDOM('<!doctype html><html><body></body></html>');
global.window = dom.window;
global.document = dom.window.document;
global.navigator = dom.window.navigator;
global.Event = dom.window.Event;
