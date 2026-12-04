// يشغّل كود الطالب في sandbox معزول: من غير process ولا require ولا fetch ولا ملفات ولا شبكة.
// بيقرأ الكود من stdin وبيرجّع JSON على stdout: {ok, out, err}
const vm = require('vm');
const fs = require('fs');

const src = fs.readFileSync(0, 'utf8');

const BOOT = [
  'var __out = [];',
  'var console = {',
  '  log: function () { __out.push(Array.prototype.slice.call(arguments).map(function (x) {',
  '    try { return typeof x === "string" ? x : JSON.stringify(x); } catch (e) { return String(x); }',
  '  }).join(" ")); },',
  '  error: function () {}, warn: function () {}, info: function () {}, table: function () {}',
  '};',
].join('\n');

// DONT_CONTEXTIFY بيخلي الـ global جوه الـ realm نفسه (مش object من الـ host)،
// فمفيش طريق من الـ sandbox لهوست Function/Object → مفيش هروب لـ process.
const ctx = vm.constants && vm.constants.DONT_CONTEXTIFY !== undefined
  ? vm.createContext(vm.constants.DONT_CONTEXTIFY)
  : vm.createContext(Object.create(null));

const GEN_OFF = { strings: false, wasm: false };

vm.runInContext(BOOT, ctx, { timeout: 1000, codeGeneration: GEN_OFF });

let ok = true;
let err = '';
try {
  vm.runInContext(src, ctx, {
    timeout: 2000,
    displayErrors: false,
    codeGeneration: GEN_OFF,
    importModuleDynamically: function () {
      throw new Error('import is not allowed');
    },
  });
} catch (e) {
  ok = false;
  err = String((e && e.message) || e).split('\n')[0].slice(0, 300);
}

let out = '';
try {
  out = ctx.__out ? ctx.__out.join('\n') : '';
} catch (e) {
  out = '';
}

process.stdout.write(JSON.stringify({ ok: ok, out: String(out), err: err }));
