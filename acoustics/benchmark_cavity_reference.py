"""Elastic cylindrical reference response, no finite SDH/probe inference."""
import json,math
from pathlib import Path
import numpy as np
from elastic_interface import Solid
from cavity_cylinder import modal_solution, far_field, pulse_echo_per_length, cylindrical_s_matrix

solid=Solid(7850,5920,3240);angles=np.linspace(0,360,361);frequencies=np.linspace(1e6,6e6,81)
report=dict(model='ELASTIC_TRACTION_FREE_INFINITE_CIRCULAR_CAVITY',radius_mm=1.5,
    material_SI=vars(solid),angles_deg=angles.tolist(),frequencies_hz=frequencies.tolist(),incident={},
    scope='Plane P/SV incidence; infinite cylindrical hole; no finite ends, probe, wedge, grain background or nozzle junction',operator_signal_connected=False)
for mode in ('P','SV'):
    solution=modal_solution(solid,1.5,4e6,mode);field=far_field(solution,angles)
    refined=far_field(modal_solution(solid,1.5,4e6,mode,terms=solution['terms']+10),angles)
    error=max(np.linalg.norm(field[k]-refined[k])/max(np.linalg.norm(refined[k]),1e-30) for k in ('P','SV'))
    spectrum=np.array([pulse_echo_per_length(modal_solution(solid,1.5,float(f),mode)) for f in frequencies])
    ci=solid.longitudinal if mode=='P' else solid.shear
    report['incident'][mode]=dict(
        displacement_amplitude_P_sqrt_mm=abs(field['P']).tolist(),displacement_amplitude_SV_sqrt_mm=abs(field['SV']).tolist(),
        differential_cross_section_P_mm=(solid.longitudinal/ci*abs(field['P'])**2).tolist(),
        differential_cross_section_SV_mm=(solid.shear/ci*abs(field['SV'])**2).tolist(),
        pulse_echo_same_mode_per_length_real=spectrum.real.tolist(),pulse_echo_same_mode_per_length_imag=spectrum.imag.tolist(),
        partial_wave_terms=solution['terms'],relative_truncation_change=error,
        converted_backscatter_amplitude_sqrt_mm=float(abs(field['SV' if mode=='P' else 'P'][180])),
        max_modal_energy_residual=max(float(np.linalg.norm(cylindrical_s_matrix(solid,1.5,4e6,n).conj().T@cylindrical_s_matrix(solid,1.5,4e6,n)-np.eye(2))) for n in range(20)))
    assert error<1e-8
    assert report['incident'][mode]['converted_backscatter_amplitude_sqrt_mm']<1e-9
Path(__file__).with_name('CAVITY_REFERENCE_BENCHMARK.json').write_text(json.dumps(report,indent=2)+'\n')
asset=Path(__file__).resolve().parents[1]/'assets/REFERENCE_SDH_ELASTIQUE_FR_EN.html'
html='''<!doctype html><meta charset="utf-8"><style>body{font:16px system-ui;color:#193145;margin:15px}label,select{font:inherit;margin:8px}canvas{width:100%;max-width:1000px;height:auto}p{max-width:1000px}</style><h2>Référence élastique SDH / Elastic cylindrical reference</h2><p>Solution par ondes cylindriques P/SV : réflexion, conversions et effets ondulatoires de diffraction. Cavité circulaire infinie Ø3 mm ; onde plane incidente. <b>Ce calcul de référence ne remplace pas le signal du nozzle.</b> / Elastic circular-cavity reference, not the operator nozzle signal.</p><label>Onde incidente / Incident mode <select id="mode"><option>P / L</option><option>SV / T</option></select></label><p>Diagramme à 4 MHz / Pattern at 4 MHz : bleu = P sortant / outgoing P ; orange = SV sortant / outgoing SV. Sections différentielles en mm par radian. 180° = retour vers la source / backscatter.</p><canvas id="angular" width="1000" height="320"></canvas><p>Amplitude de retour dans le même mode, divisée par la longueur du SDH : A/L sans dimension. Bleu : partie réelle, orange : partie imaginaire. / Same-mode pulse-echo amplitude per length, dimensionless A/L. Blue: real; orange: imaginary.</p><canvas id="spectrum" width="1000" height="320"></canvas><p id="status"></p><p>À 180°, la conversion croisée s’annule par symétrie dans ce cas idéal. Cela n’annule pas le couplage élastique dans la solution. Sans fond diffus de grains, sans sabot, sans extrémités finies et sans jonction du nozzle. / Cross-mode backscatter vanishes by symmetry in this ideal geometry; elastic coupling remains in the solution. No grain background, wedge, finite ends or nozzle junction.</p><script>const DATA='''+json.dumps(report).replace('<','\\u003c')+''';function plot(id,x,curves,signed,unit){const c=document.getElementById(id),g=c.getContext('2d');g.fillStyle='#071f29';g.fillRect(0,0,1000,320);const maximum=Math.max(1e-20,...curves.flatMap(a=>a.map(v=>Math.abs(v))));const base=signed?160:270,height=signed?110:220;g.font='13px Arial';g.fillStyle='#d5e7ee';g.fillText('Échelle commune / Common scale: '+maximum.toPrecision(4)+' '+unit,20,20);g.strokeStyle='#435d68';g.beginPath();g.moveTo(55,base);g.lineTo(960,base);g.stroke();curves.forEach((ys,j)=>{g.strokeStyle=['#65d8fa','#ffb347'][j];g.beginPath();ys.forEach((v,i)=>{const xx=55+(x[i]-x[0])/(x[x.length-1]-x[0])*905,yy=base-v/maximum*height;i?g.lineTo(xx,yy):g.moveTo(xx,yy);});g.stroke();});for(let i=0;i<5;i++){const value=x[0]+(x[x.length-1]-x[0])*i/4;g.fillStyle='#d5e7ee';g.fillText(value.toFixed(1),50+905*i/4,305);}}function draw(){const mode=document.getElementById('mode').selectedIndex===0?'P':'SV',r=DATA.incident[mode];plot('angular',DATA.angles_deg,[r.differential_cross_section_P_mm,r.differential_cross_section_SV_mm],false,'mm');plot('spectrum',DATA.frequencies_hz.map(f=>f/1e6),[r.pulse_echo_same_mode_per_length_real,r.pulse_echo_same_mode_per_length_imag],true,'A/L');document.getElementById('status').textContent='N = '+r.partial_wave_terms+' · erreur troncature / truncation error '+r.relative_truncation_change.toExponential(2)+' · résidu énergie / energy residual '+r.max_modal_energy_residual.toExponential(2);}document.getElementById('mode').onchange=draw;draw();</script>'''
asset.write_text(html)
print(json.dumps({m:{k:report['incident'][m][k] for k in ['relative_truncation_change','max_modal_energy_residual','converted_backscatter_amplitude_sqrt_mm']} for m in ['P','SV']}))
