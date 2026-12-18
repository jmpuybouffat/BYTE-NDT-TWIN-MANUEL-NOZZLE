/* Elastic V1 research panel. Never forwards results into the scalar V1 profile.
 * Explicit compute, frozen request identity, coherent contributions, raw units.
 */
(function(){
 let configuration=null,flight=null,result=null,sequence=0,activation=null;
 const panel=document.createElement('section');panel.id='elasticV1Panel';panel.className='card';panel.hidden=true;panel.style.scrollMarginTop='150px';
 panel.innerHTML='<h2>'+T('V1 — RF élastique avec sabot · recherche','V1 — elastic RF with wedge · research')+'</h2><p>'+T('Propagation radiative sous sabot, modes L/T et intégrale élastique de surface. Source mécanique effective : aucune réponse électrique de sonde mesurée. Calcul indépendant de l’atelier V1 scalaire.','Radiative wedge propagation, L/T modes and elastic surface integral. Effective mechanical source: no measured probe electrical response. Independent of the scalar V1 workbench.')+'</p>'+
 '<label>'+T('Réflecteur ','Reflector ')+'<select id="ev1Stage"><option value="R100">R100</option><option value="SDH">SDH Ø1,5</option><option value="ANGLE">Ø50 PMMA</option></select></label> '+
 '<label>'+T('Repère avant x (mm) ','Front datum x (mm) ')+'<input id="ev1Front" type="number" min="0" max="300" step="0.1" value="208"></label> '+
 '<label>'+T('Repère mécanique émergence (mm) ','Mechanical index datum (mm) ')+'<input id="ev1Index" type="number" min="0" max="25" step="0.1" value="8"></label> '+
 '<label>'+T('Ouverture mécanique largeur × hauteur (mm) ','Mechanical aperture width × height (mm) ')+'<input id="ev1Width" type="number" min="0.1" max="20" value="6" style="width:65px"> × <input id="ev1Height" type="number" min="0.1" max="20" value="6" style="width:65px"></label> '+
 '<button id="ev1Compute">'+T('Calculer le RF V1 élastique','Compute elastic V1 RF')+'</button> '+
 '<label>'+T('Contribution ','Contribution ')+'<select id="ev1Contribution"><option value="TOTAL">Total</option><option value="PP">LL</option><option value="PT">LT</option><option value="TP">TL</option><option value="TT">TT</option></select></label> '+
 '<label>'+T('Échelle ± (pm) ','Scale ± (pm) ')+'<select id="ev1Scale"><option value="5">5</option><option value="20">20</option><option value="100" selected>100</option><option value="500">500</option></select></label> '+
 '<button id="ev1Record">'+T('Conserver ce RF V1','Save this V1 RF')+'</button><p id="ev1Status" role="status"></p><canvas id="ev1Canvas" width="1100" height="500" style="width:100%"></canvas><pre id="ev1Summary" style="white-space:pre-wrap"></pre><p>'+T('Limites : Kirchhoff local pour R100/PMMA ; SDH modal de cylindre infini, illumination axiale finie, LL/TT seuls. Absence des extrémités, des trajets multiples du bloc et de l’électronique. Le retard provient des trajets dans le sabot et l’acier ; aucun retard d’horloge pédagogique ajouté. Les captures restent séparées du profil SDH du palpage ; les vérifications distance/angle automatiques ne sont pas encore raccordées à ce panneau.','Limits: local Kirchhoff for R100/PMMA; infinite-cylinder modal SDH, finite axial illumination, LL/TT only. No end scattering, block multiple paths or electronics. Delay comes from wedge/steel propagation; no teaching clock delay added. Captures remain separate from the scanning SDH profile; automatic distance/angle checks are not yet connected to this panel.')+'</p>';
 const host=document.getElementById('v1Workbench');host.before(panel);
 const entryBox=document.createElement('section');entryBox.id='elasticV1Entry';entryBox.className='card';entryBox.style.cssText='border:2px solid #087c78;background:#e6f4f3;padding:16px;scroll-margin-top:150px';
 entryBox.innerHTML='<h3>'+T('V1 — choisir le calcul acoustique','V1 — choose acoustic calculation')+'</h3><p>'+T('Le panneau ci-dessous utilise l’atelier simplifié. Pour calculer le RF élastique avec propagation dans le sabot et l’acier, activer le nouveau mode ici.','The panel below uses the simplified workbench. Enable the new mode here to compute elastic RF with propagation in wedge and steel.')+'</p><button id="ev1Enable" style="background:#087c78;color:white;font-weight:bold">'+T('ACTIVER LE V1 ÉLASTIQUE AVEC SABOT','ENABLE ELASTIC V1 WITH WEDGE')+'</button><p id="ev1EnableStatus" role="status"></p>';
 document.getElementById('step_v1').prepend(entryBox);

 const openV1=document.getElementById('openV1Workbench'),legacyOpen=openV1.onclick;
 const el=id=>document.getElementById(id),status=el('ev1Status');
 function currentInput(){return {purpose:'elastic_v1',stage:el('ev1Stage').value,front_mm:Number(el('ev1Front').value),index_mm:Number(el('ev1Index').value),nominal_angle_deg:C.mwb.refracted_angle_deg,frequency_MHz:C.mwb.frequency_MHz,velocity_m_s:C.material.VT_m_s,aperture_width_mm:Number(el('ev1Width').value),aperture_height_mm:Number(el('ev1Height').value),aperture_order:el('ev1Stage').value==='ANGLE'?13:9,angular_order:el('ev1Stage').value==='ANGLE'?768:128,axial_order:el('ev1Stage').value==='ANGLE'?64:40,frequency_count:257,probe:JSON.parse(JSON.stringify(C.mwb))};}
 const sameInput=()=>result&&JSON.stringify(currentInput())===JSON.stringify(result.input);
 function render(){const on=!!configuration?.active&&!!configuration?.v1_elastic;entryBox.hidden=on;el('ev1Enable').disabled=!!activation||!configuration;panel.hidden=!on;if(on&&!host.hidden){clearTimeout(v1Bench.timer);if(v1Bench.worker)v1Bench.worker.terminate();v1Bench.worker=null;v1Bench.pending=false;v1Bench.key++;panel.scrollIntoView({block:'start'});}host.hidden=on;openV1.onclick=on?()=>panel.scrollIntoView({block:'start'}):()=>{if(legacyOpen)legacyOpen();entryBox.scrollIntoView({block:'start'});};
  el('ev1Compute').disabled=!!flight;for(const id of ['ev1Front','ev1Index','ev1Width','ev1Height','ev1Stage'])el(id).disabled=!!flight;el('ev1Record').disabled=!!flight||!sameInput();
  if(!on)return;const cv=el('ev1Canvas'),g=cv.getContext('2d');g.fillStyle='#071f29';g.fillRect(0,0,1100,500);g.fillStyle='#d5e7ee';g.font='16px Arial';
  if(!result){g.fillText(T('Choisir le réflecteur et la position, puis calculer.','Choose reflector and position, then compute.'),25,45);return;}
  const q=result,scale=Number(el('ev1Scale').value);
  for(const opt of el('ev1Contribution').options)opt.disabled=opt.value!=='TOTAL'&&!q.contributions[opt.value];
  if(el('ev1Contribution').selectedOptions[0].disabled)el('ev1Contribution').value='TOTAL';
  const key=el('ev1Contribution').value,signal=key==='TOTAL'?q:q.contributions[key];
  g.fillText('V1 · '+q.stage+' · x '+q.pose.front_mm.toFixed(2)+' mm',20,28);
  const ox=20,oy=90,s=1.65;
  g.save();g.beginPath();g.moveTo(ox,oy);g.lineTo(ox+300*s,oy);g.arc(ox+200*s,oy,100*s,0,65*Math.PI/180);g.lineTo(ox+200*s,oy+100*s);g.lineTo(ox,oy+100*s);g.closePath();g.fillStyle='#354650';g.fill();g.clip();
  if(q.field){const f=q.field;for(let j=0;j<f.nz;j++)for(let i=0;i<f.nx;i++){const value=f.cells[j*f.nx+i];if(value===null)continue;const a=Math.max(0,Math.min(1,(value+40)/100));g.fillStyle='rgb('+Math.round(255*a)+','+Math.round(170*Math.sin(Math.PI*a))+','+Math.round(180*(1-a))+')';g.fillRect(ox+i*300*s/f.nx,oy+j*100*s/f.nz,Math.ceil(300*s/f.nx),Math.ceil(100*s/f.nz));}}
  g.restore();g.strokeStyle='#c9dfe8';g.beginPath();g.moveTo(ox,oy);g.lineTo(ox+300*s,oy);g.arc(ox+200*s,oy,100*s,0,65*Math.PI/180);g.lineTo(ox+200*s,oy+100*s);g.lineTo(ox,oy+100*s);g.closePath();g.stroke();g.fillStyle='#d5e7ee';g.fillText('R100',ox+263*s,oy+70*s);
  for(const [x,z,r,label] of [[35,30,25,'Ø50 PMMA'],[35,85,.75,'Ø1,5']]){g.beginPath();g.arc(ox+x*s,oy+z*s,r*s,0,2*Math.PI);g.fillStyle='#716c91';g.fill();g.stroke();g.fillStyle='#d5e7ee';g.fillText(label,ox+(x+r+3)*s,oy+z*s);}
  const entry=q.pose.entry_mm,source=q.source_positions_mm.reduce((v,p,i)=>v.map((a,j)=>a+p[j]*q.force_weights[i]),[0,0,0]);
  const vertical=entry[2]===100?-1:1,sourceZ=entry[2]+vertical*source[2];
  g.fillStyle='#b8ced7';g.strokeStyle='#e3eef4';g.beginPath();g.moveTo(ox+(entry[0]-12)*s,oy+entry[2]*s);g.lineTo(ox+(entry[0]+12)*s,oy+entry[2]*s);g.lineTo(ox+(source[0]+5)*s,oy+(sourceZ-vertical*4)*s);g.lineTo(ox+(source[0]-5)*s,oy+(sourceZ-vertical*4)*s);g.closePath();g.fill();g.stroke();
  g.fillStyle='#ffcf5a';g.beginPath();g.arc(ox+source[0]*s,oy+sourceZ*s,3,0,2*Math.PI);g.fill();
  g.fillText(T('Sabot · source effective','Wedge · effective source'),ox+Math.min(190,entry[0]+15)*s,oy-25);
  g.fillStyle='#ffcf5a';g.fillRect(ox+entry[0]*s-3,oy+entry[2]*s-3,6,6);
  g.fillStyle='#d5e7ee';g.font='12px Arial';g.fillText(T('Champ direct à f₀ · dB réf. 1 pm / 1 N','Direct field at f₀ · dB ref. 1 pm / 1 N'),20,300);
  g.fillText(T('L/T propagés ; hors matière masqué','Propagated L/T; non-steel masked'),20,322);
  g.fillText(T('Ouverture de forces internes ; contact idéal','Internal-force aperture; ideal contact'),20,344);
  for(let i=0;i<200;i++){const a=i/199;g.fillStyle='rgb('+Math.round(255*a)+','+Math.round(170*Math.sin(Math.PI*a))+','+Math.round(180*(1-a))+')';g.fillRect(20+i,367,1,10);}g.fillStyle='#d5e7ee';g.fillText('−40          0          +60 dB',20,397);
  g.font='15px Arial';const t=q.time_us,lo=t[0],hi=t[t.length-1],x=v=>590+480*(v-lo)/(hi-lo),y=v=>240-v*1e12/scale*150;
  g.strokeStyle='#405766';g.beginPath();g.moveTo(590,240);g.lineTo(1070,240);g.stroke();
  g.save();g.beginPath();g.rect(590,90,480,300);g.clip();for(const [arr,color] of [[signal.rf_displacement_m,'#60d8f7'],[signal.envelope_displacement_m,'#ffca65']]){g.strokeStyle=color;g.beginPath();arr.forEach((v,i)=>i?g.lineTo(x(t[i]),y(v)):g.moveTo(x(t[i]),y(v)));g.stroke();}g.restore();
  g.fillStyle='#d5e7ee';g.fillText(key+' · ±'+scale+' pm · RF / '+T('enveloppe','envelope'),590,55);g.fillText(lo.toFixed(2)+' → '+hi.toFixed(2)+' µs',590,420);
  g.fillText(T('Bleu : RF signé · orange : enveloppe','Blue: signed RF · orange: envelope'),590,445);
  el('ev1Summary').textContent=T('Maximum enveloppe totale : ','Total-envelope peak: ')+q.peak_time_us.toFixed(4)+' µs · '+(q.peak_displacement_m*1e12).toPrecision(5)+' pm\nTT : '+q.tt_peak_time_us.toFixed(4)+' µs · '+(q.tt_peak_displacement_m*1e12).toPrecision(5)+' pm\n'+T('Calcul : ','Calculation: ')+q.evaluation_seconds.toFixed(2)+' s · '+q.model+'\n'+T('Captures V1 élastiques conservées : ','Saved elastic V1 captures: ')+(C.elastic_v1_readings||[]).length;
 }
 el('ev1Enable').onclick=()=>{if(activation||!configuration)return;const input={purpose:'enable_elastic_v1'},fingerprint=JSON.stringify({input,configuration}),request_id='V1_ENABLE_'+Date.now();activation={request_id,fingerprint};el('ev1EnableStatus').textContent=T('Activation du V1 élastique…','Enabling elastic V1…');render();window.parent.postMessage({type:'BYTE_NDT_ELASTIC_REQUEST',request:{input,fingerprint,request_id}},'*');};
 el('ev1Compute').onclick=()=>{try{if(flight)return;if(!configuration?.active)throw Error('ELASTIC_ENGINE_REQUIRED');if(C.acquisition?.startsWith('PHASED_ARRAY'))throw Error('PA_REQUIRES_SEPARATE_CALIBRATION');
  if(['ev1Front','ev1Index','ev1Width','ev1Height'].some(id=>!el(id).value.trim()))throw Error('NUMERIC_VALUES_REQUIRED');
  const input=currentInput();if(Object.values(input).some(v=>typeof v==='number'&&!Number.isFinite(v)))throw Error('FINITE_NUMERIC_VALUES_REQUIRED');
  const fingerprint=JSON.stringify({input,configuration}),request_id='V1_ELASTIC_'+Date.now()+'_'+(++sequence);flight={input,fingerprint,request_id};result=null;status.textContent=T('Calcul V1 élastique en cours… Le calcul PMMA peut prendre plusieurs minutes.','Elastic V1 calculation running… PMMA may take several minutes.');render();
  window.parent.postMessage({type:'BYTE_NDT_ELASTIC_REQUEST',request:{input,fingerprint,request_id}},'*');
 }catch(e){status.textContent=e.message;}};
 el('ev1Record').onclick=()=>{if(!sameInput()||flight){status.textContent=T('Calculer la pose courante avant de conserver.','Compute current pose before saving.');return;}const saved=JSON.parse(JSON.stringify(result));delete saved.field;saved.captured_utc=new Date().toISOString();(C.elastic_v1_readings=C.elastic_v1_readings||[]).push(saved);status.textContent=T('RF V1 conservé. Sauvegarder le dossier JSON.','V1 RF saved. Save the examination JSON.');render();};
 for(const id of ['ev1Front','ev1Index','ev1Width','ev1Height'])el(id).onchange=()=>{status.textContent=T('Paramètre modifié : calcul requis.','Parameter changed: calculation required.');render();};
 el('ev1Stage').onchange=()=>{const beta=C.mwb.refracted_angle_deg*Math.PI/180,index=Number(el('ev1Index').value),stage=el('ev1Stage').value;el('ev1Front').value=stage==='R100'?200+index:35+(stage==='ANGLE'?(C.mwb.refracted_angle_deg<=60?70:30):((35+85*Math.tan(beta)>290||Math.abs(85/Math.cos(beta)-.75-100)<10)?15:85))*Math.tan(beta)-index;result=null;status.textContent=T('Nouveau réflecteur : lancer le calcul.','New reflector: compute response.');render();};
 el('ev1Contribution').onchange=render;el('ev1Scale').onchange=render;
 window.addEventListener('message',e=>{if(e.source!==window.parent||e.data?.type!=='BYTE_NDT_ELASTIC_SERVER')return;const old=configuration;configuration=e.data.configuration;const response=e.data.response;
  if(activation&&response?.request_id===activation.request_id){el('ev1EnableStatus').textContent=response.error||(response.fingerprint!==activation.fingerprint?'V1_ACTIVATION_MISMATCH':'');const other=el('elasticEnableCalibrationStatus');if(other)other.textContent=el('ev1EnableStatus').textContent;activation=null;}
  if(flight&&response?.request_id===flight.request_id){if(response.error)status.textContent=response.error;else if(response.fingerprint!==flight.fingerprint)status.textContent='V1_FINGERPRINT_MISMATCH';else if(response.v1_rf){result=response.v1_rf;status.textContent=sameInput()?T('RF calculé pour la pose affichée.','RF computed for displayed pose.'):T('RF reçu pour une ancienne pose : recalculer la pose courante.','RF received for an older pose: compute current pose.');}flight=null;}
  if(old&&JSON.stringify(old)!==JSON.stringify(configuration)&&!flight){result=null;status.textContent=T('Configuration modifiée : nouveau calcul requis.','Configuration changed: new calculation required.');}render();
 });
 BYTE_NDT.elasticV1={enable:()=>el('ev1Enable').click(),get activating(){return !!activation;},compute:()=>el('ev1Compute').click(),getState:()=>({pending:!!flight,result:result?JSON.parse(JSON.stringify(result)):null}),refresh:render};
 render();
})();
