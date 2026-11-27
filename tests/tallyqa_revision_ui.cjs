// Exercise the actual inline handlers with synthetic data and a minimal DOM.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(process.argv[2],'utf8');
const payload=html.match(/<script type="application\/json" id="payload">([\s\S]*?)<\/script>/)[1];
const script=html.match(/<script>\s*([\s\S]*?)<\/script>/)[1];
const elements=new Map();
function element(id){if(!elements.has(id)){let value='';const e={textContent:'',checked:false,hidden:false,files:[],append(){},click(){}};Object.defineProperty(e,'value',{get:()=>value,set:v=>{value=String(v);}});elements.set(id,e);}return elements.get(id);}
element('payload').textContent=payload;
const storage=new Map(),downloads=[];
const ctx=vm.createContext({document:{getElementById:element,createElement:()=>({click(){}})},window:{},
 localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},structuredClone,Blob,
 URL:{createObjectURL:b=>{downloads.push(b);return 'blob:synthetic';},revokeObjectURL(){}},setTimeout:fn=>fn()});
vm.runInContext(script,ctx);
const get=()=>JSON.parse(vm.runInContext('JSON.stringify(review)',ctx));
const cards=JSON.parse(payload).cards;
function approve(){cards.forEach((c,i)=>{element('s'+i).value='approved';element('n'+i).value=c.ground_truth;
 element('c'+i).value=c.proposed_category;element('t'+i).checked=true;element('q'+i).checked=true;});}
function switchTo(slot){element('slot').value=slot;element('slot').onchange();}
(async()=>{
 assert.match(element('progress').textContent,/0\/3/);
 element('reviewer').value='synthetic_test_only_A';approve();
 element('n0').value='99';assert.equal(element('save').onclick(),false);assert.equal(get().decisions[0].reviewer_a.status,'pending');
 element('n0').value=cards[0].ground_truth;
 vm.runInContext('cards[2].final_text_confirmed=false',ctx);assert.equal(element('save').onclick(),false);
 assert.match(element('notice').textContent,/chờ/);assert.equal(get().decisions[0].reviewer_a.status,'pending');
 vm.runInContext('cards[2].final_text_confirmed=true',ctx);assert.equal(element('save').onclick(),true);
 assert.match(element('progress').textContent,/0\/3/);
 element('note0').value='unsaved';element('download').onclick();assert.equal(downloads.length,0);
 element('note0').value='';switchTo('reviewer_b');approve();
 // Reusing A's identity cannot complete B.
 assert.equal(element('save').onclick(),false);assert.match(element('notice').textContent,/ID khác/);
 element('reviewer').value='synthetic_test_only_B';element('c0').value='complex';assert.equal(element('save').onclick(),true);
 assert.match(element('progress').textContent,/2\/3/);
 element('c0').value=cards[0].proposed_category;assert.equal(element('save').onclick(),true);
 assert.match(element('progress').textContent,/3\/3/);assert.equal(get().decisions[0].history.length,1);
 element('reviewer').value='synthetic_test_only_C';element('note0').value='attempted overwrite';assert.equal(element('save').onclick(),false);
 element('note0').value='';element('reviewer').value='synthetic_test_only_B';element('download').onclick();
 assert.equal(downloads.length,1);const saved=JSON.parse(await downloads[0].text());
 const bad=structuredClone(saved);bad.context.registry_sha256='bad';element('restore').files=[{text:async()=>JSON.stringify(bad)}];
 await element('restore').onchange();assert.deepEqual(get(),saved);
 element('restore').files=[{text:async()=>JSON.stringify(saved)}];await element('restore').onchange();assert.deepEqual(get(),saved);
 fs.writeFileSync(process.argv[3],JSON.stringify(saved,null,2)+'\n');
})().catch(e=>{process.stderr.write(e.stack);process.exitCode=1;});
