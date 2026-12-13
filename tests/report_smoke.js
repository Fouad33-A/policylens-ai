// Node VM unit check of the production browser export handler, not a browser test.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const nodes=new Map();const node=id=>{if(!nodes.has(id))nodes.set(id,{addEventListener(){},value:'',checked:false});return nodes.get(id);};
const context=vm.createContext({document:{getElementById:node,querySelector:s=>({content:s.includes('ai-mode')?'local':s.includes('hosted')?'false':'test'})},console});
vm.runInContext(fs.readFileSync('policylens/web/app.js','utf8'),context);
const original=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));context.record=original;
vm.runInContext('let captured; exportFile=(content,mime,name)=>{captured={content,mime,name}};last=record;$("html").onclick();',context);
let r=vm.runInContext('captured',context);assert(r.content.includes('Model: BLOCK · Release: BLOCK · Native compiler: PASS'));assert(r.content.includes('Model: PASS · Release: PASS · Native compiler: PASS'));assert(!r.content.includes('native validation not established'));assert(r.content.includes('Compilation is not runtime verification'));assert.deepStrictEqual(JSON.parse(r.content.match(/<pre[^>]*>([\s\S]*?)<\/pre>/)[1].replaceAll('&lt;','<').replaceAll('&gt;','>').replaceAll('&amp;','&')),original);console.log('PASS actual interactive evidence HTML summary and complete JSON roundtrip');
vm.runInContext('last={...record.after,native_status:"NOT VERIFIED",release_status:"INCOMPLETE",test:"<script>&"};$("html").onclick();',context);r=vm.runInContext('captured',context);assert(r.content.includes('Release: INCOMPLETE · Native compiler: NOT VERIFIED'));assert(r.content.includes('&lt;script&gt;&amp;'));assert(!r.content.includes('<script>'));console.log('PASS unverified native status and escaped content');
