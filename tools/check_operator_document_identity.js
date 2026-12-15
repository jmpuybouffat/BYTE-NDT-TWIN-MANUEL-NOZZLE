const fs=require('fs'),vm=require('vm'),assert=require('assert');
const code=fs.readFileSync('elastic_component/index.html','utf8').match(/<script>([\s\S]*)<\/script>/)[1];let receive;const loads=[],messages=[],child={postMessage:m=>messages.push(m)},shell={contentWindow:child};Object.defineProperty(shell,'srcdoc',{set:value=>loads.push(value)});
const context={document:{getElementById:()=>shell},parent:{postMessage:()=>{}},window:{addEventListener:(type,fn)=>receive=fn},setTimeout:()=>{},Set};vm.createContext(context);vm.runInContext(code,context);
const render=(html,key,configuration={active:true})=>receive({data:{type:'streamlit:render',args:{html,document_key:key,configuration}}});
render('starting document','case-A');assert.strictEqual(loads.length,1);
// The browser may now contain a native JSON import, three records and unsaved edits.
render('new UI code around server starting document','case-A',{active:true,front_revision:'new'});assert.strictEqual(loads.length,1);assert.strictEqual(messages.length,1);
render(null,'case-A');assert.strictEqual(loads.length,1);
render('explicitly selected new case','case-B');assert.strictEqual(loads.length,2);
console.log('PASS UI revision does not reload live dossier; explicit new case does');
