const fs=require('fs'),path=require('path'),assert=require('assert'),{calc}=require('../local-drift.js');
const file=process.argv[2]||path.join(__dirname,'../examples/expected_results.json'),fixtures=JSON.parse(fs.readFileSync(file));
const keys=['global_width','anchor_bound','local_bound','historical_gain','observed_gain','realized_pair_drift','conditional_lower_bound','slack'];
for(const f of fixtures){
 const got=calc(f.inputs),ref=f.result;
 for(const k of keys)assert(Math.abs(got[k]-ref[k])<1e-9,f.case+' '+k);
 assert(got.supports.length===ref.supports.length);
 for(let i=0;i<got.supports.length;i++){
  assert(Math.abs(got.supports[i].bound-ref.supports[i].bound)<1e-9,f.case+' radius '+i);
  const other={...f.inputs,k:i,candidate:got.supports[i].witness};
  assert(Math.abs(calc(other).realized_pair_drift-got.supports[i].bound)<1e-9,f.case+' witness '+i);
 }
}
console.log('Python–JavaScript parity and attaining witnesses:',fixtures.length,'cases');
