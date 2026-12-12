"""Generate a reproducible SH shadow-zone reference; no operator coupling."""
import json
from pathlib import Path
import math
from gtd_halfplane import diagnostics,exact_field,geometrical_field,diffracted_field

ROOT=Path(__file__).resolve().parents[1]

def build():
    speed=3240.;frequency=4e6;radius=.02;incident=55.
    rows=[]
    for index in range(1441):
        observed=index/4
        exact=exact_field(frequency,speed,radius,incident,observed)
        go=geometrical_field(frequency,speed,radius,incident,observed)
        domain=diagnostics(frequency,speed,radius,incident,observed)
        gtd=diffracted_field(frequency,speed,radius,incident,observed) if domain['gtd_domain_accepted'] else None
        rows.append(dict(angle_deg=observed,exact_real=exact.real,exact_imag=exact.imag,geometrical_real=go.real,geometrical_imag=go.imag,
                         diffracted_uniform_magnitude=abs(exact-go),gtd_magnitude=abs(gtd) if gtd is not None else None,**domain))
    result=dict(model='SOMMERFELD_NEUMANN_HALFPLANE_2D_SH',frequency_hz=frequency,shear_speed_m_s=speed,range_m=radius,
                incident_source_angle_deg=incident,rows=rows,normalization='UNIT_INCIDENT_SH_DISPLACEMENT',
                operator_connected=False,calibration_applied=False,
                scope='Infinite straight traction-free half-plane, invariant along edge; SH only. Exact uniform scalar reduction and nonuniform GTD asymptotic comparison. No coupled P/SV, finite crack corners, source aperture or nozzle junction.')
    data=json.dumps(result,allow_nan=False,separators=(',',':'))
    (ROOT/'acoustics/GTD_SH_BENCHMARK.json').write_text(json.dumps(result,allow_nan=False,indent=2)+'\n')
    html='''<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>
body{font:16px system-ui;margin:16px;color:#18323c}h2{font-size:23px}.note{padding:12px;background:#edf5f8;border-left:4px solid #087c80}canvas{width:100%;height:330px;background:#09202a;margin-top:12px}input{width:65%}p{line-height:1.5}button{padding:9px}#values{font:14px monospace;white-space:pre-wrap}label{display:block;margin:15px 0}</style>
<h2>Ombre et diffraction — référence SH / Shadow and diffraction — SH reference</h2>
<p class="note">Demi-plan opaque à faces libres, bord droit infini, onde SH. Solution uniforme exacte de Sommerfeld et approximation GTD. Ce n’est pas l’A-scan L/T du nozzle.<br>Opaque traction-free half-plane, infinite straight edge, SH wave. Exact uniform Sommerfeld solution and GTD approximation. This is not the nozzle L/T A-scan.</p>
<p>4 MHz · VT = 3240 m/s · λT = 0,81 mm · r = 20 mm · direction source = 55°. Angle d’observation autour du bord : 0–360°. Les faces sont aux angles 0° et 360°.<br>Observation angle around the edge: 0–360°. Faces at 0° and 360°.</p>
<label>Direction d’observation / Observation direction <input id="angle" type="range" min="0" max="360" step="0.25" value="300"> <b id="label"></b></label>
<canvas id="scene" width="900" height="330"></canvas>
<p>Bleu : |champ géométrique| · Orange : |diffraction uniforme = exact − géométrique| · Blanc : |champ total exact| · Vert : |GTD|, tracé seulement dans le domaine accepté. Les zones de transition exclues sont grisées.<br>Blue: |geometrical field| · Orange: |uniform diffraction = exact − geometrical| · White: |exact total field| · Green: |GTD|, shown only in the accepted domain. Excluded transition regions are shaded.</p>
<canvas id="plot" width="900" height="330"></canvas><p id="values"></p>
<p>Le champ géométrique change brutalement à une frontière d’ombre ; le champ exact reste continu. La GTD non uniforme devient singulière près de ces frontières. On utilise alors la solution uniforme, sans couper artificiellement l’amplitude.<br>The geometrical field jumps across a shadow boundary; the exact field stays continuous. Nonuniform GTD becomes singular near transitions. A uniform solution is required, rather than clipping amplitudes.</p>
<p>Pour cette référence, la diffraction uniforme est <b>exact − géométrique</b> : additionner encore le champ exact compterait deux fois la réponse. Pour une fissure finie, une correction GTD ajoutée à Kirchhoff doit également retirer le terme de bord déjà contenu dans Kirchhoff.<br>Here uniform diffraction is <b>exact − geometrical</b>: adding the exact field again double counts the response. A finite-crack GTD correction added to Kirchhoff must likewise subtract the overlapping Kirchhoff edge contribution.</p>
<p>Les champs complexes s’additionnent, pas leurs modules. Le découpage exact − géométrique est une décomposition mathématique ; seul le champ total uniforme décrit la transition physique.<br>Complex fields add, not their magnitudes. Exact minus geometrical is a mathematical decomposition; the uniform total field describes the physical transition.</p>
<button id="save">Exporter la référence / Export reference JSON</button>
<script>const data=DATA;
const $=id=>document.getElementById(id),mag=r=>Math.hypot(r.exact_real,r.exact_imag),go=r=>Math.hypot(r.geometrical_real,r.geometrical_imag);
function draw(){const angle=+$('angle').value,r=data.rows[Math.round(angle*4)];$('label').textContent=angle+'°';
 const c=$('scene').getContext('2d');c.clearRect(0,0,900,330);c.strokeStyle='#e6ac58';c.lineWidth=7;c.beginPath();c.moveTo(420,165);c.lineTo(850,165);c.stroke();
 function ray(angle,color,length){const a=angle*Math.PI/180;c.strokeStyle=color;c.lineWidth=3;c.beginPath();c.moveTo(420,165);c.lineTo(420+length*Math.cos(a),165-length*Math.sin(a));c.stroke();}
 ray(55,'#58bce9',120);ray(angle,'#ffb74c',135);c.fillStyle='white';c.font='15px system-ui';c.fillText('bord / edge',310,190);c.fillText('faces libres / free faces',590,200);c.fillText('source 55°',460,45);c.fillText('observation '+angle+'°',35,35);
 const p=$('plot').getContext('2d'),left=50,right=880,top=20,bottom=290,ymax=3;p.clearRect(0,0,900,330);
 const x=i=>left+(right-left)*i/360,y=v=>bottom-(bottom-top)*v/ymax;
 for(let i=0;i<data.rows.length-1;i++)if(!data.rows[i].gtd_domain_accepted){p.fillStyle='#455461';p.fillRect(x(data.rows[i].angle_deg),top,(right-left)/1440+1,bottom-top);}
 p.strokeStyle='#7d969e';p.lineWidth=1;p.beginPath();p.moveTo(left,top);p.lineTo(left,bottom);p.lineTo(right,bottom);p.stroke();p.fillStyle='white';p.font='14px system-ui';for(let i=0;i<=3;i++)p.fillText(i,15,y(i));for(let i=0;i<=360;i+=60)p.fillText(i+'°',x(i)-10,315);
 function line(color,fn){p.strokeStyle=color;p.lineWidth=2;p.beginPath();let valid=false;data.rows.forEach((v,i)=>{const a=fn(v);if(a===null){valid=false;return;}if(valid)p.lineTo(x(v.angle_deg),y(a));else p.moveTo(x(v.angle_deg),y(a));valid=true;});p.stroke();}
 line('#58bce9',go);line('#ffb74c',v=>v.diffracted_uniform_magnitude);line('#ffffff',mag);line('#62dfb2',v=>v.gtd_magnitude);
 p.strokeStyle='#ff7777';p.beginPath();p.moveTo(x(angle),top);p.lineTo(x(angle),bottom);p.stroke();
 $('values').textContent='|exact| = '+mag(r).toFixed(5)+' · |géométrique / geometrical| = '+go(r).toFixed(5)+' · |diffraction uniforme| = '+r.diffracted_uniform_magnitude.toFixed(5)+'\\nGTD : '+(r.gtd_domain_accepted?'domaine accepté / domain accepted':'transition exclue — solution uniforme / excluded transition — uniform solution')+' · kr = '+r.kr.toFixed(2)+' · paramètres Fresnel / Fresnel parameters = '+r.incident_transition_parameter.toFixed(2)+', '+r.reflected_transition_parameter.toFixed(2);
}
$('angle').addEventListener('input',draw);$('save').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='BYTE_NDT_GTD_SH_REFERENCE.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};draw();</script></html>'''.replace('DATA',data)
    (ROOT/'assets/REFERENCE_GTD_SH_FR_EN.html').write_text(html)
    print('Generated canonical SH shadow/GTD reference: 1441 angles; operator_connected=False')

if __name__=='__main__':build()
