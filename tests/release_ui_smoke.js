const fs=require('fs'),vm=require('vm'),assert=require('assert');
const nodes=new Map();const node=id=>{if(!nodes.has(id))nodes.set(id,{value:'',checked:false,disabled:false,hidden:false,addEventListener(){},replaceChildren(){},append(){}});return nodes.get(id);};
const ctx=vm.createContext({document:{getElementById:node,querySelector:s=>({content:s.includes('ai-mode')?'local':s.includes('hosted')?'false':'test'}),createElement:()=>({})},console,Date,setInterval:()=>42,clearInterval:()=>{}});
vm.runInContext(fs.readFileSync('policylens/web/app.js','utf8'),ctx);
const run=s=>vm.runInContext(s,ctx);
run(`$('approved').checked=true;$('contracts').value='old';$('proposed').value='old';requirementsChanged()`);
assert.equal(node('contracts').value,'');assert.equal(node('proposed').value,'');assert.equal(node('approved').checked,false);assert.equal(node('download').disabled,true);assert.equal(node('suggest').disabled,true);console.log('PASS requirements invalidate stale contracts, corrections, approval and exports');
run(`cooldown(20)`);assert(node('author').disabled);assert(node('suggest').disabled);assert.match(node('quotaStatus').textContent,/20s/);assert.equal(node('repairQuotaStatus').textContent,node('quotaStatus').textContent);run(`until=0;aiButtons()`);assert(!node('author').disabled);assert(node('suggest').disabled);console.log('PASS countdown locks both AI actions, keeps approval gate');
run(`$('approved').checked=true;aiBusy=true;aiButtons()`);assert(node('author').disabled&&node('suggest').disabled);run(`aiBusy=false;aiButtons()`);assert(!node('author').disabled&&!node('suggest').disabled);console.log('PASS mutual AI action exclusion');
