const fs=require('node:fs'),assert=require('node:assert'),html=fs.readFileSync(process.argv[2],'utf8');
const result=html.split('id="data">')[1].split('</script>')[0];
const ctx=new Proxy({}, {get:()=>()=>{}});
class E {
 constructor(){this.options=[];this.children=[];this.complete=true;this.width=760}
 add(o){this.options.push(o)}
 set selectedIndex(j){this.value=this.options[j]?.value??(this===el.axis?'auto':'subset')}
 getContext(){return ctx}
 querySelector(k){return this[k]??=new E()}
 insertRow(){return new E()}
 insertCell(){return new E()}
 replaceChildren(){this.children=[]}
 append(c){this.children.push(c)}
 showModal(){this.open=true}close(){this.open=false}
 click(){blob=this.href}
}
const el={},document={getElementById:id=>el[id]??=new E(),querySelectorAll:()=>[],createElement:()=>new E()};
class Option{constructor(t,v){this.value=v}}
document.getElementById('data').textContent=result;

const listeners={},window={addEventListener:(kind,fn)=>{listeners[kind]=fn}},location={hash:''};
let blob;
URL.createObjectURL=b=>b;
URL.revokeObjectURL=()=>{};
const data=JSON.parse(result);
const route=data.rows.find(r=>r.m===5&&r.qualified===213&&r.limit===20&&r.axis==='Y');
assert(route);
location.hash='#route='+route.uuid+'&n=10&limit=20&coverage=subset';
eval(html.split('<script>')[1].split('</script>')[0]);
assert.match(el.desc.textContent,/213 peaks/);
assert.equal(el.confirm.disabled,true);
assert.equal(el.permalink.href,location.hash);
el.accept.checked=true;el.accept.onchange();
el.cycles.value=9;el.cycles.oninput();
assert.equal(el.confirm.disabled,true);
el.cycles.value=10;el.cycles.oninput();
el.accept.checked=true;el.accept.onchange();
assert.equal(el.confirm.disabled,false);
el.confirm.onclick().then(async()=>{
 assert(blob);
 const payload=JSON.parse(await blob.text());
 assert.equal(payload.route_uuid,route.uuid);
 assert.equal(payload.timepoints,10);
 assert.equal(payload.maximum_s,20);
 const hybrid=data.rows.find(r=>r.m===8);
 if(hybrid){
  location.hash='#route='+hybrid.uuid+'&n=10&limit='+hybrid.limit+'&coverage=subset';
  listeners.hashchange();
  assert.match(el.detailname.textContent,/Hybrid landing \+ treadmill/);
  assert.match(el.detailname.textContent,/XY/);
  assert.match(el.desc.textContent,/mixed landing \+ treadmill/);
  assert.match(el.settings.textContent,/landing burst or treadmill window/);
  assert.match(el.legs.innerHTML,/stationary landing/);
  assert.match(el.legs.innerHTML,/treadmill/);
  assert.equal(el.confirm.disabled,true);
  el.accept.checked=true;el.accept.onchange();
  assert.equal(el.confirm.disabled,false);
  await el.confirm.onclick();
  assert(blob);
  const hybridPayload=JSON.parse(await blob.text());
  assert.equal(hybridPayload.route_uuid,hybrid.uuid);
  assert.equal(hybridPayload.source_sha256,data.source_sha256);
  assert.equal(hybridPayload.maximum_s,hybrid.limit);
  assert.equal(hybridPayload.timepoints,10);
 }
 process.stdout.write(JSON.stringify(payload));
});
