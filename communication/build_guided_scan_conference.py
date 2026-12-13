"""Conference deck: concept and a single tested weld-guidance case, FR/EN."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from PIL import Image
B=Path('/workspace/exports/BYTE_NDT_GUIDED_SCAN_FR_EN')
slides=[
(('Le geste devient explicable','Making probe motion explainable'),('Un examen numérique de formation et d’étude','A numerical examination for training and study'),('Position → propagation → réponse → trace','Pose → propagation → response → record'),'VUE_PALPAGE.png'),
(('Un contrôle manuel complexe','A complex manual examination'),('Suivre une zone critique de la soudure','Follow a critical weld zone'),('Préparer les accès et les orientations','Prepare access and beam directions'),'VUE_PIECE.png'),
(('Un cas physique connu','A known physical case'),('Pièce, soudure et indication définies','Defined part, weld and flaw'),('Cas synthétique, paramètres traçables','Synthetic case, traceable parameters'),'VUE_PIECE.png'),
(('Voir où passe le faisceau','See where the beam travels'),('La sonde, la cible et le trajet sur la pièce','Probe, target and path on the part'),('La coupe explique la configuration choisie','The section explains the selected configuration'),'VUE_COUPE.png'),
(('Une réponse acoustique calculée','A calculated acoustic response'),('Propagation élastique 3D et fissure finie','3D elastic propagation and finite crack'),('Source effective dans le sabot, contact idéal','Effective wedge source, ideal contact'),'VUE_PALPAGE.png'),
(('Préparer la sensibilité numérique','Prepare numerical sensitivity'),('Quatre références SDH dans ce cas','Four SDH references in this case'),('Brut conservé, gain séparé et domaine explicite','Raw retained, separate gain and explicit domain'),'VUE_PALPAGE.png'),
(('Guider le geste de l’opérateur','Guide operator motion'),('Déplacement axial, circonférentiel et orientation','Axial motion, circumferential motion and heading'),('Objectif, écarts, nouveau RF, enregistrement','Objective, deviations, new RF, recording'),'VUE_PALPAGE.png'),
(('Conserver la preuve du parcours','Preserve the scan record'),('Pose réelle, RF et contexte du guide','Actual pose, RF and guidance context'),('JSON de reprise et rapport lisible','Resumable JSON and readable report'),'VUE_PALPAGE.png'),
(('Former puis étudier','Train, then investigate'),('Formation : procédure et objectifs prescrits','Training: prescribed procedure and objectives'),('Ingénierie : choix documentés et comparaison','Engineering: documented choices and comparison'),'VUE_PIECE.png'),
(('Un périmètre démontré','A demonstrated scope'),('Cas direct sur tube principal, vérifié au navigateur','Main-pipe direct case, checked in the browser'),('Couverture complète et autres accès à poursuivre','Complete coverage and further access remain open'),'VUE_COUPE.png'),
(('Construire un pilote avec les formateurs','Build a pilot with trainers'),('Définir un cas, un exercice et des critères','Define a case, exercise and criteria'),('Évaluer la compréhension, puis spécifier la suite','Assess understanding, then specify the next steps'),'VUE_PIECE.png')]
for lang in ['FR','EN']:
 n=0 if lang=='FR' else 1;d=B/lang;prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
 for i,(titles,a,b,image) in enumerate(slides):
  s=prs.slides.add_slide(prs.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor(247,250,252)
  def box(x,y,w,h,text,size,bold=False):
   t=s.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));t.text_frame.word_wrap=True;p=t.text_frame.paragraphs[0];p.text=text;p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string('123746');return t
  box(.55,.35,12.2,.9,titles[n],32,True)
  p=d/image
  if not p.exists():p=Path('/workspace/exports')/('WELD_GUIDANCE_MODEL.png' if image=='VUE_PIECE.png' else 'WELD_GUIDANCE_CUT.png' if image=='VUE_COUPE.png' else 'WELD_GUIDANCE_LIVE.png')
  im=Image.open(p);w,h=im.size;k=min(7.6/w,4.9/h);s.shapes.add_picture(str(p),Inches(.55+(7.6-w*k)/2),Inches(1.55+(4.9-h*k)/2),width=Inches(w*k),height=Inches(h*k))
  box(8.65,2.1,4,1.5,a[n],23,True);box(8.65,4.05,4,1.65,b[n],22)
  box(.55,7,12,.3,f'BYTE NDT · 13/12/2026 · {lang} · {i+1}/{len(slides)}',11)
  note=('Présenter le cas de soudure guidé effectivement testé. La vidéo montre une manipulation réelle de la souris. Distinguer cible géométrique de préparation et indication implantée. Les rapports conservent le brut et la correction. Les références SDH sont numériques, avec un modèle factorisé ; aucune qualification électrique ou expérimentale indépendante. Le RF général double skip, l’accès depuis le tube secondaire, le contrôle L 0° et la couverture continue complète ne sont pas déclarés validés. Le modèle vivant n’est pas un piston multi-gaussien complet.' if n==0 else 'Present the tested guided weld case. The video shows actual mouse interaction. Distinguish the geometric preparation target from the implanted flaw. Reports preserve raw and corrected data. SDH references are numerical and factorized; no electrical or independent experimental qualification. General double-skip RF, secondary-pipe access, straight L 0° and complete continuous coverage are not declared validated. The live model is not a full multi-Gaussian piston.')
  s.notes_slide.notes_text_frame.text=titles[n]+'\n'+a[n]+'\n'+b[n]+'\n\n'+note
 dest=d/f'CONFERENCE_TWIN_MANUEL_GUIDE_{lang}.pptx';prs.save(dest);check=Presentation(dest);assert len(check.slides)==11;assert all(s.notes_slide.notes_text_frame.text for s in check.slides);assert all(sh.left>=0 and sh.top>=0 and sh.left+sh.width<=check.slide_width and sh.top+sh.height<=check.slide_height for s in check.slides for sh in s.shapes)
 print(lang,'11 conference slides, notes and bounds checked')
