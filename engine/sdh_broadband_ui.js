let broadbandSDHBusy=false;
async function captureBroadbandSDH(){
 if(broadbandSDHBusy)throw Error('SDH_BROADBAND_BUSY');
 if(C.acoustic_signal?.mode!=='BROADBAND_DIRECT')throw Error(T('Choisir le mode RF large bande à l’étape 7.','Select broadband RF mode in step 7.'));
 const input=blockInput(),id=blockWorkbench.selected,instrument=livingClone(blockWorkbench.instrument),key=JSON.stringify([input,id,instrument]);
 if(input.reflections_before_target)throw Error(T('Capture large bande : trajet direct uniquement.','Broadband capture: direct path only.'));
 broadbandSDHBusy=true;const button=document.getElementById('captureBroadbandSDH');if(button)button.disabled=true;
 const message=document.getElementById('blockMessage');message.textContent=T('Calcul RF du SDH sélectionné…','Computing selected SDH RF…');
 try{
  const code=document.getElementById('scalarScatteringKernel').textContent+'\n'+document.getElementById('broadbandScatteringKernel').textContent+'\n'+computeBlockAcoustic.toString()+'\n'+computeBroadbandSDH.toString()+'\nonmessage=e=>{try{postMessage({event:computeBroadbandSDH(ScalarScattering,BroadbandScattering,e.data.input,e.data.id)})}catch(e){postMessage({error:e.message})}};';
  const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'})),worker=new Worker(url);URL.revokeObjectURL(url);
  const event=await new Promise((resolve,reject)=>{const timer=setTimeout(()=>{worker.terminate();reject(Error('SDH_COMPUTATION_TIMEOUT'));},90000);worker.onmessage=e=>{clearTimeout(timer);worker.terminate();e.data.error?reject(Error(e.data.error)):resolve(e.data.event);};worker.onerror=e=>{clearTimeout(timer);worker.terminate();reject(Error(e.message));};worker.postMessage({input,id});});
  if(key!==JSON.stringify([blockInput(),blockWorkbench.selected,blockWorkbench.instrument]))throw Error(T('Réglages modifiés pendant le calcul : refaire la capture.','Settings changed during calculation: repeat capture.'));
  const measurement=VirtualInstrument.evaluate(event,instrument);
  if(!measurement.threshold_crossed||measurement.display_saturated)throw Error(T('RF SDH hors porte, sous seuil ou saturé : ajuster puis refaire.','SDH RF outside gate, below threshold or saturated: adjust and repeat.'));
  const reading={...event,instrument:measurement,created_utc:new Date().toISOString()};virtualV1.readings.push(reading);C.virtual_calibration_readings=livingClone(virtualV1.readings);
  message.textContent=T('Capture RF large bande enregistrée : ','Broadband RF capture saved: ')+id+' · '+measurement.screen_percent.toFixed(3)+' %';return livingClone(reading);
 }finally{broadbandSDHBusy=false;if(button)button.disabled=false;}
}
window.addEventListener('load',()=>{
 const button=document.createElement('button');button.id='captureBroadbandSDH';button.textContent=T('Capturer le RF large bande du SDH sélectionné','Capture selected SDH broadband RF');
 button.onclick=()=>captureBroadbandSDH().catch(e=>{document.getElementById('blockMessage').textContent=e.message;});document.getElementById('blockCapture').after(button);
 BYTE_NDT.manualExam.captureBroadbandSDH=captureBroadbandSDH;
});
