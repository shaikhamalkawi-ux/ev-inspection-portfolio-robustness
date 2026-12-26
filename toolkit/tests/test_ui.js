/* Offline event and DOM-contract test; no browser or network required. */
const fs=require('fs'),vm=require('vm'),assert=require('assert'),path=require('path'),LocalDrift=require('../local-drift.js');
const html=fs.readFileSync(process.argv[2]||path.join(__dirname,'../local-drift.html'),'utf8');
class E {constructor(){this.value='';this.textContent='';this.innerHTML='';this.children=[];this.disabled=false;this.style={}}append(...v){this.children.push(...v)}replaceChildren(...v){this.children=v}click(){if(this.onclick)this.onclick()}}
const els={},doc={getElementById(id){return els[id]??=new E()},createElement(){return new E()}};doc.getElementById('fixtures').textContent=html.match(/<script id="fixtures" type="application\/json">([\s\S]*?)<\/script>/)[1];
const mocks={document:doc,LocalDrift,JSON,URL:{createObjectURL(){return'blob:mock'},revokeObjectURL(){}},Blob:class{},setTimeout:()=>{}};
vm.runInContext(html.match(/<script>\s*([\s\S]*?)<\/script>/)[1],vm.createContext(mocks));
for(const n of ['water','manufacturing','infrastructure_it']){els.example.value=n;els.example.onchange();assert(els.status.textContent.startsWith('All invariants'));assert.equal(els.cards.children.length,3);assert(els.bars.children.length>0);assert(!els.downloadResult.disabled)}
const input=els.input.value;els.input.value='{"ids":[]}';els.run.onclick();assert(els.error.textContent);assert(els.downloadResult.disabled);assert(!els.bars.children.length);els.input.value=input;els.run.onclick();assert(els.status.textContent.startsWith('All invariants'));els.downloadResult.onclick();els.downloadCase.onclick();els.input.oninput();assert(els.downloadResult.disabled);
console.log('All 3 example selectors, input edit, invalid case, recompute, and export handlers passed (offline DOM test).');
