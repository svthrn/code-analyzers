/* Run unchanged application closure with inert DOM and expose selected internal functions only to the test harness. */
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const v8 = require('node:v8');
const inspector = require('node:inspector');
const version = process.argv[2];
const base = path.resolve(__dirname, 'experiments/javascript', version, 'app.js');
let source = fs.readFileSync(base, 'utf8');
const marker = '  document.addEventListener("DOMContentLoaded", init);';
if (source.split(marker).length !== 2) throw new Error('instrumentation marker not unique');
source = source.replace(marker, '  globalThis.__test = {state, applyFilters, cartCount, cartTotal};\n' + marker);
const element = {querySelector: () => ({}), addEventListener: () => {}, classList: {add(){}, remove(){}}};
const context = {document: {getElementById: () => element, querySelector: () => element,
  querySelectorAll: () => [], addEventListener: () => {}}, window: {}, console, Intl,
  URL, URLSearchParams, customElements: {get(){}}};
vm.createContext(context);
vm.runInContext(source, context, {filename: base, timeout: 5000});
const {state, applyFilters, cartCount, cartTotal} = context.__test;
const results = [];
function check(name, test) { try { test(); results.push({name, passed:true}); }
  catch(e) { results.push({name, passed:false, message:e.message}); } }
function run() {
  state.products = [{id:'a', name:'Chair', category:'chairs', price:100},
                    {id:'b', name:'Table', category:'tables', price:150}];
  state.search = ''; state.category = 'all'; state.maxPrice = 100;
  state.cart = [{id:'a', qty:2}];
  check('D1_граница_цены', () => assert.equal(applyFilters().length, 1));
  check('D2_количество_товаров', () => assert.equal(cartCount(), 2));
  check('D3_общая_стоимость', () => assert.equal(cartTotal(), 200));
  state.search = 'absent';
  check('поиск_без_совпадений', () => assert.equal(applyFilters().length, 0));
  state.cart = [];
  check('пустая_корзина', () => assert.equal(cartTotal(), 0));
}
const output = path.join(__dirname, 'results/dynamic/javascript', version);
fs.mkdirSync(output, {recursive:true});
const session = new inspector.Session();
session.connect();
const post = (method, params={}) => new Promise((resolve,reject) => session.post(method, params, (err,data) => err ? reject(err) : resolve(data)));
(async () => {
  await post('Profiler.enable'); await post('Profiler.start');
  const before = v8.getHeapStatistics(); const start = process.hrtime.bigint();
  run();
  const elapsed = Number(process.hrtime.bigint() - start) / 1e6;
  const after = v8.getHeapStatistics();
  const profile = await post('Profiler.stop'); session.disconnect();
  fs.writeFileSync(path.join(output,'tests.json'), JSON.stringify(results,null,2)+'\n');
  fs.writeFileSync(path.join(output,'cpu-profile.json'), JSON.stringify(profile.profile));
  fs.writeFileSync(path.join(output,'v8-memory.json'), JSON.stringify({elapsed_ms:elapsed, before_used:before.used_heap_size, after_used:after.used_heap_size},null,2)+'\n');
  console.log(JSON.stringify(results,null,2));
  const condition = version === 'baseline' ? results.every(x => x.passed) : results.slice(0,3).every(x => !x.passed) && results.slice(3).every(x => x.passed);
  if (!condition) process.exitCode = 1;
})().catch(e => { console.error(e); process.exitCode = 1; });
