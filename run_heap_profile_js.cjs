/* Profile allocations during the same app-logic scenario, without replacing earlier reports. */
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const inspector = require('node:inspector');
const assert = require('node:assert/strict');
const version = process.argv[2];
if (!['baseline', 'dynamic'].includes(version)) throw new Error('Expected baseline or dynamic');
const sourcePath = path.join(__dirname, 'experiments/javascript', version, 'app.js');
const marker = '  document.addEventListener("DOMContentLoaded", init);';
let source = fs.readFileSync(sourcePath, 'utf8');
if (source.split(marker).length !== 2) throw new Error('Instrumentation marker is not unique');
source = source.replace(marker, '  globalThis.__test = {state, applyFilters, cartCount, cartTotal};\n' + marker);
const element = {querySelector: () => ({}), addEventListener: () => {}, classList: {add(){}, remove(){}}};
const context = {document: {getElementById: () => element, querySelector: () => element,
  querySelectorAll: () => [], addEventListener: () => {}}, window: {}, console, Intl,
  URL, URLSearchParams, customElements: {get(){}}};
vm.createContext(context);
vm.runInContext(source, context, {filename:sourcePath, timeout:5000});
const {state, applyFilters, cartCount, cartTotal} = context.__test;
const output = path.join(__dirname, 'results/dynamic/javascript', version, 'heap-profile.json');
if (fs.existsSync(output)) throw new Error('Output already exists: ' + output);
const session = new inspector.Session();
session.connect();
const post = (method, params={}) => new Promise((resolve,reject) =>
  session.post(method, params, (error,data) => error ? reject(error) : resolve(data)));
(async () => {
  await post('HeapProfiler.enable');
  await post('HeapProfiler.startSampling', {samplingInterval:512});
  state.products = [{id:'a',name:'Chair',category:'chairs',price:100},
                    {id:'b',name:'Table',category:'tables',price:150}];
  state.search=''; state.category='all'; state.maxPrice=100; state.cart=[{id:'a',qty:2}];
  const observed = [applyFilters().length, cartCount(), cartTotal()];
  state.search='absent'; observed.push(applyFilters().length);
  state.cart=[]; observed.push(cartTotal());
  const {profile} = await post('HeapProfiler.stopSampling');
  assert.ok(profile && profile.head && Array.isArray(profile.samples), 'Invalid allocation profile');
  assert.deepEqual(observed, version === 'baseline' ? [1,2,200,0,0] : [0,1,102,0,0]);
  fs.writeFileSync(output, JSON.stringify({version, observed, profile})+'\n', {flag:'wx'});
  console.log(JSON.stringify({version, observed, samples:profile.samples.length, output}));
})().catch(error => {console.error(error); process.exitCode=1;}).finally(() => session.disconnect());
