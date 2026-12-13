"""Draw only locations explicitly stored in the recorded acoustic case."""
from pathlib import Path
import json,hashlib,math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches,Pt
BASE=Path('/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13')
SOURCE=BASE/'SEQUENCE_FORMATION_6_POINTS.json'
d=json.loads(SOURCE.read_text());samples=d['manual_scan']['samples'];ind=samples[0]['elastic_3d_rf']['indication'];geom=d['geometry']
assert all(s['elastic_3d_rf']['indication']==ind for s in samples)
poses=[{k:s[k] for k in ('azimuth_deg','z_mm','heading_deg')} for s in samples]
unlocated=[x['id'] for x in d['indications'] if any(x.get(k) is None for k in ['azimuth_deg','z_mm','depth_mm'])]
for lang in ['FR','EN']:
 fr=lang=='FR';out=BASE/lang
 for trainer in [False,True]:
  fig,(ax,bx)=plt.subplots(1,2,figsize=(12,6),gridspec_kw={'width_ratios':[1.4,1]})
  for a in (ax,bx):a.grid(alpha=.22);a.set_facecolor('#f4f8fa')
  xs=[p['azimuth_deg'] for p in poses];zs=[p['z_mm'] for p in poses]
  ax.plot(xs,zs,'o-',color='#087f82',label='Parcours enregistré' if fr else 'Recorded path')
  for i,(x,z) in enumerate(zip(xs,zs),1):ax.annotate(str(i),(x,z),xytext=(8,0),textcoords='offset points')
  ax.set(xlim=(-54,-46),ylim=(-108,-86),xlabel='Azimut (°)' if fr else 'Azimuth (°)',ylabel='Z (mm)')
  if trainer:
   ax.scatter([ind['azimuth_deg']],[ind['z_mm']],marker='x',s=110,color='#d36b18',label='Centre MF1' if fr else 'MF1 centre')
   ax.annotate('MF1',(-50,-90),xytext=(12,5),textcoords='offset points')
  ax.legend(loc='lower left');ax.set_title('Vue de surface : repères Az / Z' if fr else 'Surface coordinate view: Az / Z')
  bx.axhline(0,color='#29434f');bx.axhline(geom['main_thickness_mm'],color='#29434f')
  bx.plot(zs,[0]*6,'o',color='#087f82')
  if trainer:
   bx.scatter([ind['z_mm']],[ind['depth_mm']],marker='x',s=110,color='#d36b18');bx.annotate('MF1',(-90,10),xytext=(-35,8),textcoords='offset points')
  bx.set(xlim=(-108,-86),ylim=(23,-3),xlabel='Z (mm)',ylabel='Profondeur (mm)' if fr else 'Depth (mm)')
  bx.set_title('Centre en profondeur — schéma' if fr else 'Centre depth — schematic')
  fig.suptitle(('PLAN FORMATEUR — DÉBRIEFING' if fr else 'TRAINER PLAN — DEBRIEFING') if trainer else ('PARCOURS APPRENANT — INDICATION MASQUÉE' if fr else 'LEARNER PATH — FLAW HIDDEN'),fontweight='bold',fontsize=15)
  fig.text(.5,.015,'Repères du tube principal ; ni contour de soudure, ni trajet acoustique, ni preuve de couverture.' if fr else 'Main-tube coordinates; not a weld outline, acoustic ray trace or proof of coverage.',ha='center',fontsize=9)
  fig.tight_layout(rect=(0,.06,1,.93))
  name=('PLAN_IMPLANTATION_FORMATEUR_' if trainer else 'PLAN_PARCOURS_APPRENANT_')+lang
  for ext in ['png','pdf']:fig.savefig(out/(name+'.'+ext),dpi=160)
  plt.close(fig)
 doc=Document();doc.styles['Normal'].font.size=Pt(11)
 doc.add_heading('Implantation, parcours et débriefing' if fr else 'Flaw location, scan path and debriefing',0)
 doc.add_paragraph('BYTE NDT · 13/12/2026 · '+('Annexe au scénario vidéo et au manuel' if fr else 'Companion to the video storyboard and manual'))
 doc.add_heading('1. Parcours de l’apprenant' if fr else '1. Learner path',1)
 doc.add_paragraph('Les six poses sont enregistrées à Az −50°, orientation 0°, avec la sonde 45° / 4 MHz. Conserver les réglages, attendre le RF puis enregistrer chaque point. L’implantation reste masquée pendant l’exercice ; cette feuille contient le corrigé en seconde partie, à réserver au formateur.' if fr else 'Six poses were recorded at Az −50°, heading 0°, using the 45° / 4 MHz probe. Keep settings fixed, wait for RF and record each point. Flaw location stays hidden during the exercise; the second part of this document contains the answer key and is for the trainer.')
 doc.add_picture(str(out/f'PLAN_PARCOURS_APPRENANT_{lang}.png'),width=Inches(6.3))
 table=doc.add_table(rows=1,cols=4);table.style='Table Grid'
 for c,v in zip(table.rows[0].cells,['Point','Az (°)','Z (mm)','θ (°)']):c.text=v
 for i,p in enumerate(poses,1):
  for c,v in zip(table.add_row().cells,[i,p['azimuth_deg'],p['z_mm'],p['heading_deg']]):c.text=str(v)
 doc.add_page_break();doc.add_heading('2. Corrigé réservé au formateur' if fr else '2. Trainer answer key',1)
 doc.add_picture(str(out/f'PLAN_IMPLANTATION_FORMATEUR_{lang}.png'),width=Inches(6.3))
 fields=[('Repère / ID',ind['id']),('Az (°)',ind['azimuth_deg']),('Z (mm)',ind['z_mm']),('Profondeur / Depth (mm)',ind['depth_mm']),('Longueur / Length (mm)',ind['length_mm']),('Largeur / Width (mm)',ind['width_mm']),('Orientation (°)',ind['orientation_deg']),('Inclinaison normale / Normal tilt (°)',ind['normal_tilt_deg']),('Roulis / Roll (°)',ind['roll_deg'])]
 t=doc.add_table(rows=0,cols=2);t.style='Table Grid'
 for key,value in fields:
  a,b=t.add_row().cells;a.text=key;b.text=str(value)
 doc.add_paragraph('Ces valeurs proviennent de l’indication enregistrée avec les six RF. Le schéma place le centre ; il ne représente pas la surface 3D orientée de la fissure. Le libellé de localisation dans la préparation reste à préciser : le plan n’invente pas de flanc de soudure.' if fr else 'These values come from the flaw stored with all six RF records. The diagram locates its centre; it does not draw the oriented 3D crack surface. The preparation location label still needs specification: the plan does not invent a weld-flank position.')
 doc.add_heading('3. Débriefing et limites du parcours' if fr else '3. Debriefing and path limits',1)
 doc.add_paragraph('Comparer les six réponses à réglages identiques. La position de la sonde ne se confond pas avec le centre de l’indication : le trajet est oblique. Le maximum parmi six poses n’est pas nécessairement le maximum global. Ce parcours local ne démontre pas la couverture de toute la soudure. Le programme 0°/45°/60°/70° doit être défini dans le plan d’examen et exécuté séparément.' if fr else 'Compare all six responses with identical settings. Probe position differs from flaw centre because propagation is oblique. The largest of six poses need not be the global maximum. This local path does not demonstrate coverage of the entire weld. The 0°/45°/60°/70° programme must be defined in the examination plan and executed separately.')
 doc.add_paragraph(('Autres entrées de catalogue sans implantation complète dans ce dossier : ' if fr else 'Other catalogue entries without complete locations in this dossier: ')+', '.join(unlocated)+'.')
 doc.add_paragraph('Commentaires additionnels opérateur : motif d’un examen complémentaire, zone, réglages, constat et limites. Reporter les besoins du formateur dans la fiche d’évaluation.' if fr else 'Additional operator comments: reason for a supplementary examination, zone, settings, observation and limits. Record trainer requirements in the evaluation form.')
 doc.save(out/f'IMPLANTATION_ET_PARCOURS_{lang}.docx')
proof={'source':SOURCE.name,'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'recorded_points':len(poses),'same_flaw_in_all_records':True,'flaw':ind,'unlocated_catalogue_entries':unlocated,'weld_coverage_demonstrated':False,'diagrams':'coordinate schematics, centres only'}
(BASE/'IMPLANTATION_CHECKS.json').write_text(json.dumps(proof,indent=2,ensure_ascii=False))
print('Created FR/EN trainer and learner plans and companion DOCX; verified six RF indication snapshots.')
