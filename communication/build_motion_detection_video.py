"""Saved-pose explanatory film: real RF plus checked central geometric paths.
This is a replay/debriefing film, not a live application screen recording.
"""
from pathlib import Path
import os,sys,json,math,subprocess,hashlib
os.environ.setdefault('MPLCONFIGDIR','/tmp/byte_ndt_mpl')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from acoustics.wedge_paths import cylinder_paths
from acoustics.elastic_interface import Solid
BASE=Path('/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13')
SOURCE=BASE/'SEQUENCE_FORMATION_6_POINTS.json'
data=json.loads(SOURCE.read_text());samples=data['manual_scan']['samples'];radius=data['geometry']['main_OD_mm']/2;thickness=data['geometry']['main_thickness_mm']
assert len(samples)==6
records=[]
for s in samples:
 r=s['elastic_3d_rf'];q=r['indication'];a=math.radians(q['azimuth_deg']);target=np.array([(radius-q['depth_mm'])*math.cos(a),(radius-q['depth_mm'])*math.sin(a),q['z_mm']])
 source=np.array(r['source_positions_mm'][0]);m=r['material'];solid=Solid(m['density_kg_m3'],m['longitudinal_m_s'],m['shear_m_s'])
 paths={}
 for mode in ['P','T']:
  found=cylinder_paths(solid,source,target,r['configuration']['wedge_longitudinal'],mode=mode,outer_radius_mm=radius,thickness_mm=thickness)
  assert found,mode
  paths[mode]=found[0];assert found[0]['snell_residual_us_per_mm']<1e-8
 records.append({'pose':s,'rf':r,'target':target,'source':source,'paths':paths})
# A fixed raw mechanical scale makes amplitude changes comparable.
limit=5.5;times=np.linspace(0,22,661);matrix=[]
for rec in records:
 r=rec['rf'];row=np.interp(times,r['time_us'],np.array(r['envelope_displacement_m'])*1e12,left=np.nan,right=np.nan);matrix.append(row)
matrix=np.array(matrix);proof=[]
for lang in ['FR','EN']:
 fr=lang=='FR';out=BASE/lang;frames=BASE/'motion_detection_sources'/lang;frames.mkdir(parents=True,exist_ok=True)
 for idx,rec in enumerate(records):
  r=rec['rf'];s=rec['pose'];p=rec['paths'];source=rec['source'];target=rec['target'];pose=r['pose']
  fig=plt.figure(figsize=(12.8,7.2),dpi=100);gs=fig.add_gridspec(2,2,left=.065,right=.97,bottom=.15,top=.85,hspace=.65,wspace=.25)
  ax=fig.add_subplot(gs[0,0]);bx=fig.add_subplot(gs[0,1]);cx=fig.add_subplot(gs[1,0]);dx=fig.add_subplot(gs[1,1])
  fig.suptitle(('GESTE → PARCOURS → DÉTECTION' if fr else 'MOTION → PATH → DETECTION')+f'  |  {idx+1}/6',fontsize=18,fontweight='bold',color='#123343')
  fig.text(.5,.91,f"Az {pose['azimuth_deg']:.1f}° · Z {pose['z_mm']:.1f} mm · θ {pose['heading_deg']:.1f}° · T nominal 45° / 4 MHz",ha='center',fontsize=12)
  for axis in [ax,bx,cx,dx]:axis.set_facecolor('#f1f7f8');axis.grid(alpha=.2)
  zs=[z['pose']['z_mm'] for z in records]
  ax.plot([-50]*6,zs,'o-',color='#087f82');ax.scatter([-50],[pose['z_mm']],s=120,color='#e7a63b',zorder=4)
  ax.scatter([-50],[-90],marker='x',s=90,color='#b52d50');ax.annotate('MF1',(-50,-90),xytext=(8,0),textcoords='offset points')
  ax.set(xlim=(-53,-47),ylim=(-108,-87),xlabel='Az (°)',ylabel='Z (mm)',title='Pose sur la surface — plan formateur' if fr else 'Surface pose — trainer plan')
  # For this sequence source/target share an azimuth and heading is axial.
  # Thus Z versus radial depth lies in the same meridional beam plane.
  assert abs(pose['azimuth_deg']-r['indication']['azimuth_deg'])<1e-10 and pose['heading_deg']==0
  bx.axhline(0,color='#29434f');bx.axhline(thickness,color='#29434f')
  for mode,col in [('P','#8757a6'),('T','#087f82')]:
   entry=np.array(p[mode]['entry_mm']);pts=np.array([source,entry,target]);depth=radius-np.linalg.norm(pts[:,:2],axis=1)
   bx.plot(pts[:,2],depth,'o-',color=col,label=('L' if mode=='P' else 'T')+f" : i {p[mode]['incidence_deg']:.1f}° → r {p[mode]['refracted_deg']:.1f}°\n{p[mode]['time_us']:.2f} µs "+('aller' if fr else 'one-way'),markersize=3)
   bx.plot([entry[2],entry[2]],[-3,5],':',color=col,lw=.7)
  bx.scatter([pose['z_mm']],[0],s=70,color='#e7a63b',zorder=4);bx.scatter([target[2]],[radius-np.linalg.norm(target[:2])],marker='x',s=80,color='#b52d50')
  bx.set(xlim=(-113,-87),ylim=(23,-11),xlabel='Z (mm)',ylabel='Profondeur (mm)' if fr else 'Depth (mm)',title='Coupe méridienne : trajets vers le centre MF1' if fr else 'Meridional section: paths to MF1 centre');bx.legend(fontsize=8,loc='lower left');bx.set_aspect('equal',adjustable='box')
  t=r['time_us'];cx.plot(t,np.array(r['rf_displacement_m'])*1e12,color='#188cbe',lw=.8,label='RF');cx.plot(t,np.array(r['envelope_displacement_m'])*1e12,color='#d68b2a',lw=1.5,label='Enveloppe' if fr else 'Envelope')
  
  for tm,lab in [(2*p['P']['time_us'],'L/L'),(p['P']['time_us']+p['T']['time_us'],'L/T = T/L'),(2*p['T']['time_us'],'T/T')]:
   cx.axvline(tm,color='#526e7b',lw=.6,ls='--',alpha=.6);cx.text(tm,5.1,lab,fontsize=7,ha='center',va='top')
  cx.set(xlim=(0,22),ylim=(-limit,limit),xlabel='Temps (µs)' if fr else 'Time (µs)',ylabel='RF brut (pm)' if fr else 'Raw RF (pm)',title='A-scan + temps centraux aller-retour' if fr else 'A-scan + central round-trip times');cx.legend(fontsize=8,loc='upper left');cx.text(.99,.06,('Pic RF total : ' if fr else 'Total RF peak: ')+f"{max(abs(v) for v in r['rf_displacement_m'])*1e12:.2f} pm",transform=cx.transAxes,ha='right',fontsize=8)
  cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#bfc9ce')
  dx.imshow(np.ma.masked_invalid(matrix),extent=[0,22,6.5,.5],aspect='auto',vmin=0,vmax=limit,cmap=cmap,interpolation='nearest')
  dx.axhline(idx+1,color='#ffb646',lw=2);dx.set(xlabel='Temps (µs)' if fr else 'Time (µs)',ylabel='Point enregistré' if fr else 'Recorded point',yticks=range(1,7),title='B-scan brut : six points, échelle 0–5,5 pm' if fr else 'Raw B-scan: six points, scale 0–5.5 pm')
  fig.text(.065,.075,'Relecture de poses calculées. Trajets géométriques centraux ; le RF inclut l’interaction avec la fissure finie.' if fr else 'Replay of computed poses. Central geometric paths; RF includes finite-crack interaction.',fontsize=10)
  fig.text(.065,.04,'Aucun bruit matériau ni retour complet de jonction. Gris du B-scan : hors fenêtre RF enregistrée.' if fr else 'No material noise or full junction return. Grey B-scan: outside the saved RF window.',fontsize=9,color='#536b76')
  fig.savefig(frames/f'frame_{idx+1:02}.png');plt.close(fig)
  if fr:proof.append({'point':idx+1,'pose':pose,'paths':p,'two_way_centre_times_us':{'LL':2*p['P']['time_us'],'LT_TL':p['P']['time_us']+p['T']['time_us'],'TT':2*p['T']['time_us']}})
 # Three seconds per saved pose, deliberately no interpolated physical positions.
 subprocess.run(['ffmpeg','-y','-v','error','-framerate','1/3','-i',str(frames/'frame_%02d.png'),'-c:v','libx264','-preset','fast','-crf','22','-r','25','-pix_fmt','yuv420p',str(out/f'GESTE_PARCOURS_DETECTION_{lang}.mp4')],check=True)
 print('Created',lang,'18-second explanatory replay',flush=True)
(BASE/'MOTION_DETECTION_CHECKS.json').write_text(json.dumps({'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'scope':'SAVED_RF_REPLAY_WITH_CENTRAL_GEOMETRIC_REFRACTION_PATHS','live_application_capture':False,'rf_modified':False,'amplitude_scale_pm':limit,'paths':proof},indent=2))
