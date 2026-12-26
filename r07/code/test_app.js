const fs=require('fs'),vm=require('vm');const h=fs.readFileSync(process.argv[2],'utf8');
class E{constructor(){this.options=[];this.value='';this.innerHTML='';this.textContent=''}add(o){this.options.push(o)}addEventListener(){}}
const es={},document={getElementById(id){return es[id]??=new E()}};const ctx=vm.createContext({document,Option:function(text,value){this.text=text;this.value=value},console});
vm.runInContext(h.match(/<script>([\s\S]*?)<\/script>/)[1],ctx);let n=0;
for(const s of es.setting.options)for(const m of es.method.options)for(const p of es.metric.options){es.setting.value=s.value;es.method.value=m.value;es.metric.value=p.value;vm.runInContext('update()',ctx);if(!es.cards.innerHTML||!es.rows.innerHTML||!es.bounds.innerHTML||!es.gate.textContent||[es.cards,es.rows,es.bounds].some(x=>x.innerHTML.includes('NaN')))throw Error('bad combination');n++}
console.log(n+' control combinations passed');
