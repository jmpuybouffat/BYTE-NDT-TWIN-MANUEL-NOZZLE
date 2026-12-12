/* An exported HTML can review saved 3D RF; server-side recomputation needs the hosted app. */
window.addEventListener('load',()=>{
 if(!C.elastic_3d_configuration?.active||window.BYTE_NDT?.elasticOperator)return;
 const engineTitle=document.getElementById('workflowEngineTitle');if(engineTitle)engineTitle.textContent=T('BYTE NDT · Twin manuel · RF 3D archivé','BYTE NDT · Manual twin · Archived 3D RF');
 const panel=document.getElementById('broadbandLivePanel');
 const text=T('Dossier RF 3D : les captures restent lisibles à l’étape 8. Le nouveau calcul avec sabot demande l’application hébergée.','3D RF dossier: saved captures remain readable at step 8. New wedge-coupled calculations require the hosted application.');
 panel.replaceChildren(Object.assign(document.createElement('p'),{textContent:text}));
 const button=document.createElement('button');button.textContent=T('Relire les captures','Review saved captures');button.onclick=()=>BYTE_NDT.manualWorkflow.show('report');panel.append(button);
 document.getElementById('scanCorrection').hidden=true;
 const record=document.getElementById('record');record.disabled=true;record.onclick=()=>{};
 const original=draw;draw=function(){const value=original.apply(this,arguments);record.disabled=true;return value;};
 BYTE_NDT.manualExam.record=async()=>{throw Error('HOSTED_3D_ENGINE_REQUIRED');};
});
