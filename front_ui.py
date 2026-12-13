"""Client-side language/help controls. Switching language retains the browser examination."""
import json
from pathlib import Path
from guide_view import embedded_guide

def _script_data(value):
    return json.dumps(value, ensure_ascii=True).replace('<', '\\u003c')

HANDOFF = r'''<script>
const sideHelp=document.createElement('button');sideHelp.id='showSideGuide';sideHelp.textContent=T('Afficher le manuel à côté','Show guide alongside');sideHelp.onclick=()=>window.parent.postMessage({type:'BYTE_NDT_OPEN_SIDE_GUIDE'},'*');document.getElementById('workflowNav').append(sideHelp);
const roleStyle=document.createElement('style');roleStyle.textContent='#step_flaws>label{display:inline-block;background:#eef5fa;color:#193145;padding:10px;margin:8px;border-radius:5px}';document.head.append(roleStyle);
window.BYTE_NDT.uiHandoff={
 capture(){
  const fields={};for(const e of document.querySelectorAll('input[id],select[id],textarea[id]'))if(e.type!=='file')fields[e.id]={value:e.value,checked:e.checked};
  const v={};for(const k of ['stage','front','model','instrument','captures','indexMeasurement','verification','distanceFit','studentSettings','range_mm'])v[k]=v1Bench[k];
  const b={};for(const k of ['label','length_mm','width_mm','thickness_mm','holes','x','angle','reflections','selected','instrument'])b[k]=blockWorkbench[k];
  const requirements=Array.from(document.querySelectorAll('#supplementaryRequirements [data-requirement]')).map(row=>{const q={id:row.dataset.requirementId};for(const e of row.querySelectorAll('[data-req-field]'))q[e.dataset.reqField]=e.type==='checkbox'?e.checked:e.value;return q;});
  return JSON.parse(JSON.stringify({fields,requirements,configurationCount:document.querySelectorAll('#manualRows [data-manual-row]').length,v1:v,block:b,calibrationDraft,living:{reference:livingEdit.reference,revision:livingEdit.revision,series_id:livingEdit.series_id,waiting:livingEdit.waiting},stage:document.querySelector('#workflowNav [aria-current="step"]')?.id.replace('stepButton_','')||'case'}));
 },
 restore(s){
  BYTE_NDT.manualWorkflow.show(s.stage);
  if(s.configurationCount)while(document.querySelectorAll('#manualRows [data-manual-row]').length<s.configurationCount)addManualConfiguration();
  const requirementRows=document.querySelector('#supplementaryRequirements > div');if(requirementRows&&s.requirements){requirementRows.replaceChildren();for(const q of s.requirements)BYTE_NDT.manualRequirements.add(q);}
  if(s.calibrationDraft)calibrationDraft=s.calibrationDraft;
  if(s.living)Object.assign(livingEdit,s.living);
  if(s.v1)Object.assign(v1Bench,s.v1);
  if(s.block){Object.assign(blockWorkbench,s.block);blockHoleControls();}
  for(const [id,q] of Object.entries(s.fields||{})){const e=document.getElementById(id);if(e&&e.type!=='file'){e.value=q.value;if(e.type==='checkbox')e.checked=q.checked;}}
  draw();if(s.stage==='v1')v1Request();if(s.stage==='dac')blockRequest();
 }
};
</script>'''

def operator_front(html, manual, teaching=""):
    shell = r'''<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;font:15px system-ui;color:#193145}#frontBar{display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:9px;background:#eef5fa;border-bottom:2px solid #087c78}button{padding:9px 14px;cursor:pointer;border:1px solid #8095a1;border-radius:5px;background:white;color:#193145;font:inherit}button[aria-pressed=true]{background:#087c78;color:white}#frontStatus{font-size:13px}#frontPanels{display:grid;grid-template-columns:1fr;height:1030px}#frontPanels.helpOpen{grid-template-columns:60% 40%}iframe{width:100%;height:100%;border:0}#guidePane{display:none;border-left:2px solid #087c78}#frontPanels.helpOpen #guidePane{display:block}@media(max-width:950px){#frontPanels.helpOpen{grid-template-columns:1fr 1fr}}#helpActions{padding:8px;background:#eef5fa}#guideFrame{height:calc(100% - 55px)}
</style><div id="frontBar"><strong>Langue / Language</strong><button id="frontFR" aria-pressed="true">Français</button><button id="frontEN" aria-pressed="false">English</button><button id="frontLoad">Charger mon JSON</button><input id="frontLoadFile" type="file" accept=".json,application/json" hidden><button id="frontHelp">Afficher le manuel à côté</button><button id="frontTeaching">Comprendre les ondes</button><span id="frontStatus" role="status"></span></div><div id="frontPanels"><iframe id="twinFrame" title="Twin manuel nozzle"></iframe><section id="guidePane"><div id="helpActions"><button id="frontDownload">Télécharger le manuel</button><button id="frontCloseHelp">Fermer l’aide</button></div><iframe id="guideFrame" title="Mode d’emploi / User guide"></iframe></section></div><script>
const base=__BASE__,manual=__MANUAL__,teaching=__TEACHING__,handoff=__HANDOFF__;
const twin=document.getElementById('twinFrame'),guide=document.getElementById('guideFrame');let guideKind='manual';let active='FR',pendingUI=null,changing=false,resumeCount=null;
const marker=/\/\*CONFIG_START\*\/[\s\S]*?\/\*CONFIG_END\*\//;
function text(){document.getElementById('frontLoad').textContent=active==='FR'?'Charger mon JSON':'Load my JSON';document.getElementById('frontTeaching').textContent=active==='FR'?'Comprendre les ondes':'Understand waves';document.getElementById('frontFR').setAttribute('aria-pressed',active==='FR');document.getElementById('frontEN').setAttribute('aria-pressed',active==='EN');document.getElementById('frontHelp').textContent=active==='FR'?'Afficher le manuel à côté':'Show guide alongside';document.getElementById('frontDownload').textContent=active==='FR'?'Télécharger le manuel':'Download guide';document.getElementById('frontCloseHelp').textContent=active==='FR'?'Fermer l’aide':'Close guide';}
window.addEventListener('message',e=>{if(e.source===twin.contentWindow&&e.data?.type==='BYTE_NDT_ELASTIC_REQUEST')window.parent.postMessage(e.data,'*');else if(e.source===window.parent&&e.data?.type==='BYTE_NDT_ELASTIC_SERVER'){window.elasticServerMessage=e.data;twin.contentWindow.postMessage(e.data,'*');}});
function code(data){const encoded=JSON.stringify(data).replace(/</g,'\\u003c');return base.replace(marker,()=> '/*CONFIG_START*/'+encoded+'/*CONFIG_END*/').replace('</body>',handoff+'</body>');}
function focusGuide(){try{const target=guide.contentDocument.getElementById(active);if(target)guide.contentWindow.scrollTo({top:Math.max(0,target.getBoundingClientRect().top+guide.contentWindow.scrollY-(guide.contentDocument.querySelector('nav')?.getBoundingClientRect().height||0)-16),left:0,behavior:'auto'});}catch(e){}}
async function switchLanguage(lang){if(changing||lang===active)return;changing=true;document.getElementById('frontStatus').textContent=lang==='FR'?'Changement de langue…':'Changing language…';try{const win=twin.contentWindow;if(!win.BYTE_NDT?.manualExam)throw Error('Application en cours de chargement / Application loading');const data=win.BYTE_NDT.manualExam.snapshot();pendingUI=win.BYTE_NDT.uiHandoff.capture();data.language=lang;data.manual_resume=true;data.reset_token=Date.now();active=lang;text();twin.srcdoc=code(data);try{sessionStorage.setItem('BYTE_NDT_MANUAL_LANGUAGE',lang);}catch(e){}focusGuide();}catch(e){document.getElementById('frontStatus').textContent=e.message;changing=false;}}
twin.onload=()=>{if(window.elasticServerMessage)twin.contentWindow.postMessage(window.elasticServerMessage,'*');try{if(pendingUI){twin.contentWindow.BYTE_NDT.uiHandoff.restore(pendingUI);pendingUI=null;}if(resumeCount!==null){twin.contentWindow.BYTE_NDT.manualWorkflow.show(resumeCount?'report':'case');document.getElementById('frontStatus').textContent=resumeCount+(active==='FR'?' points repris':' points resumed');resumeCount=null;}else document.getElementById('frontStatus').textContent='';}catch(e){document.getElementById('frontStatus').textContent=e.message;}finally{changing=false;}};
function resumeDossier(data){
 if(changing)throw Error('Application loading / Chargement en cours');
 const api=twin.contentWindow.BYTE_NDT?.manualWorkflow;if(!api)throw Error('Application loading / Chargement en cours');api.validateCase(data);
 data=JSON.parse(JSON.stringify(data));data.language=active;data.manual_resume=true;data.reset_token=Date.now();
 if(!data.acoustic_signal)data.acoustic_signal={mode:data.calibration_session||data.manual_scan?.samples?.length?'LEGACY_MONOCHROMATIC':'BROADBAND_DIRECT',amplitude_bandwidth_fraction:.5};
 pendingUI=null;resumeCount=data.manual_scan?.samples?.length||0;changing=true;document.getElementById('frontStatus').textContent=active==='FR'?'Reprise du dossier…':'Resuming dossier…';twin.srcdoc=code(data);
}
document.getElementById('frontLoad').onclick=()=>document.getElementById('frontLoadFile').click();
document.getElementById('frontLoadFile').onchange=async e=>{try{const file=e.target.files[0];if(!file)return;if(file.size>32*1024*1024)throw Error('JSON > 32 MB');resumeDossier(JSON.parse((await file.text()).replace(/^\uFEFF/,'')));}catch(error){document.getElementById('frontStatus').textContent=error.message;}finally{e.target.value='';}};
window.addEventListener('message',e=>{if(e.source!==twin.contentWindow||e.data?.type!=='BYTE_NDT_RESUME_DOSSIER')return;try{resumeDossier(e.data.payload);}catch(error){document.getElementById('frontStatus').textContent=error.message;}});
document.getElementById('frontFR').onclick=()=>switchLanguage('FR');document.getElementById('frontEN').onclick=()=>switchLanguage('EN');
function openGuide(kind='manual'){guideKind=kind;const content=kind==='teaching'?teaching:manual;document.getElementById('frontPanels').classList.add('helpOpen');if(guide.srcdoc!==content){guide.onload=focusGuide;guide.srcdoc=content;}else focusGuide();}document.getElementById('frontHelp').onclick=()=>openGuide();document.getElementById('frontTeaching').onclick=()=>openGuide('teaching');window.addEventListener('message',e=>{if(e.source===twin.contentWindow&&e.data?.type==='BYTE_NDT_OPEN_SIDE_GUIDE')openGuide();});document.getElementById('frontCloseHelp').onclick=()=>document.getElementById('frontPanels').classList.remove('helpOpen');document.getElementById('frontDownload').onclick=()=>{const a=document.createElement('a'),url=URL.createObjectURL(new Blob([guideKind==='teaching'?teaching:manual],{type:'text/html;charset=utf-8'}));a.href=url;a.download=guideKind==='teaching'?'FICHES_ACOUSTIQUE_FR_EN.html':'MANUEL_TWIN_MANUEL_FR_EN.html';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);};
const match=base.match(marker);if(match){const data=JSON.parse(match[0].slice('/*CONFIG_START*/'.length,-'/*CONFIG_END*/'.length));active=data.language==='EN'?'EN':'FR';try{const pref=sessionStorage.getItem('BYTE_NDT_MANUAL_LANGUAGE');if(pref==='FR'||pref==='EN')active=pref;}catch(e){}data.language=active;text();twin.srcdoc=code(data);}
</script>'''
    bridge=HANDOFF+'<script>'+(Path(__file__).parent/'engine'/'elastic_transaction.js').read_text()+'\n'+(Path(__file__).parent/'engine'/'elastic_section.js').read_text()+'\n'+(Path(__file__).parent/'engine'/'elastic_operator_ui.js').read_text()+'\n'+(Path(__file__).parent/'engine'/'elastic_comparison.js').read_text()+'\n'+(Path(__file__).parent/'engine'/'elastic_calibration_ui.js').read_text()+'</script>'
    return shell.replace('__BASE__', _script_data(html)).replace('__MANUAL__', _script_data(embedded_guide(manual))).replace('__TEACHING__', _script_data(embedded_guide(teaching))).replace('__HANDOFF__', _script_data(bridge))
