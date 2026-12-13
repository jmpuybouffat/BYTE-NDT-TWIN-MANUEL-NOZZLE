"""Training-first bilingual documentation for the computed 3D nozzle workflow."""
from pathlib import Path
import json,html,shutil,hashlib,zipfile
from docx import Document
from docx.shared import Inches,Pt
from pptx import Presentation
from pptx.util import Inches as PI,Pt as PP
from pptx.dml.color import RGBColor
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage
ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13')
APP='https://byte-ndt-twin-manuel-nozzle.streamlit.app/'
SECTIONS=[
('Le geste, le signal, la décision pédagogique','Motion, signal and learning',
'Objectif : entraîner le geste de palpage, lire le RF et conserver une trace explicable. Le formateur observe la méthode et les justifications de l’apprenant. Le modèle permet une étude d’ingénierie dans son périmètre déclaré ; il ne prononce pas l’acceptation d’une pièce.',
'Objective: practise probe motion, read RF and preserve an explainable record. The trainer assesses the learner’s method and reasoning. The model supports engineering studies within its declared scope; it does not decide component acceptance.'),
('Démarrer un cas et préserver le travail','Start a case and preserve your work',
'Ouvrir l’application, choisir Français puis « Ouvrir le cas de test — RF et profil SDH ». Ce cas comporte un point préchargé : vérifier le compteur avant de commencer. Exporter son dossier avant de changer de cas ou d’actualiser. Le cas pédagogique joint comporte six points calculés séparément ; ce ne sont pas des mesures.',
'Open the application, select English, then “Open test case — RF and SDH profile”. This case includes one preloaded point: check the counter before starting. Export your dossier before changing case or refreshing. The supplied training case contains six separately computed points; these are not measurements.'),
('Repères et préparation','Coordinates and preparation',
'Parcourir les étapes 1 Nozzle, 2 Préparer, 3 Indications, 4 Sonde/V1, 5 CAD/TCG, 6 Transfert, 7 Palpage, 8 Relecture/rapport. Identifier géométrie, matériau, sonde, fréquence, angle et indication. Az est l’azimut, Z la position axiale, θ l’orientation de sonde. Les rotations X/Y/Z de l’indication sont des paramètres différents.',
'Review steps 1 Nozzle, 2 Prepare, 3 Indications, 4 Probe/V1, 5 DAC/TCG, 6 Transfer, 7 Scan, 8 Review/report. Identify geometry, material, probe, frequency, angle and flaw. Az is azimuth, Z is axial position and θ is probe heading. Flaw rotations X/Y/Z are separate parameters.'),
('Profil SDH numérique','Numerical SDH profile',
'À l’étape 5, calculer les références avec la configuration acoustique courante, examiner les trois SDH puis appliquer le profil. Le cas livré contient déjà un profil. Contrôler le profil effectivement appliqué au RF : un profil sauvegardé ne prouve pas son application. Gain et transfert sont des corrections numériques conservées séparément du brut. Aucune extrapolation hors du domaine des références.',
'At step 5, compute references using the current acoustic configuration, inspect the three SDHs and apply the profile. The supplied case already includes a profile. Check the profile actually applied to RF: saving a profile does not prove its application. Gain and transfer are numerical corrections stored separately from raw RF. No extrapolation beyond the reference domain.'),
('Déplacer n’est pas enregistrer','Moving is not recording',
'À l’étape 7, cliquer « Saisir la sonde », déplacer doucement puis arrêter le mouvement. Utiliser Arc/Z ou les coordonnées numériques pour un parcours reproductible. Attendre la fin du calcul et l’état « Enregistrable ». Pendant l’attente, l’enregistrement est bloqué afin de ne pas associer un ancien A-scan à une nouvelle pose. Chaque déplacement demande un nouveau calcul ; sa durée dépend aussi du code, du cache et de la charge serveur.',
'At step 7, click “Grab probe”, move slowly and stop. Use Arc/Z controls or numeric coordinates for a reproducible path. Wait until computation finishes and the state is “Recordable”. Recording is blocked while pending so an old A-scan cannot be assigned to a new pose. Each motion requires recalculation; duration also depends on code, cache and server load.'),
('Exercice : six positions','Exercise: six positions',
'Conserver Az = −50°, θ = 0°, sonde MWB 45° / 4 MHz et tous les autres paramètres. Parcourir Z = −105, −103, −101, −100, −99, −97 mm. À chaque pose : attendre le RF, noter l’amplitude avec les mêmes réglages, cliquer « Enregistrer point », contrôler le compteur. Le maximum parmi six points n’est pas nécessairement le maximum global : prolonger et resserrer le parcours pour le rechercher.',
'Keep Az = −50°, θ = 0°, MWB 45° / 4 MHz and all other parameters fixed. Visit Z = −105, −103, −101, −100, −99, −97 mm. At each pose: wait for RF, note amplitude using identical settings, click “Record point” and check the counter. The largest of six points is not necessarily the global maximum: extend and refine the scan to find it.'),
('Lire un A-scan','Read an A-scan',
'Le RF signé montre les oscillations ; l’enveloppe aide à suivre leur amplitude. Comparer à gain, fenêtre temporelle et échelle identiques. Les unités pm représentent le déplacement mécanique du modèle, pas la tension d’un instrument. La superposition des contributions est cohérente en phase. Ne pas attribuer automatiquement un petit paquet d’ondes à un trajet L/T sans analyse des composantes.',
'Signed RF shows oscillations; the envelope helps track amplitude. Compare using identical gain, time window and scale. The pm units represent model mechanical displacement, not instrument voltage. Contributions are summed coherently with phase. Do not assign a small wave packet to an L/T path without examining components.'),
('Quand aucun écho n’est visible','When no echo is visible',
'Distinguer trois états : calcul en attente ; réponse hors de la fenêtre temporelle ; réponse trop faible à l’échelle choisie. En relecture, sélectionner « Temps : Zoom sur les échos » puis réduire l’échelle mécanique si nécessaire. Modifier l’affichage ne modifie pas le RF enregistré. Une réponse hors du domaine SDH reste brute ; elle ne doit pas recevoir un gain extrapolé.',
'Distinguish three states: computation pending; response outside the time window; response too weak at the chosen scale. In review, select “Time: Echo zoom” and reduce the mechanical range if needed. Changing display settings does not change saved RF. A response outside the SDH domain remains raw; extrapolated gain must not be applied.'),
('Enregistrer, exporter, relire','Record, export and replay',
'« Enregistrer point » ajoute la pose courante et son RF à la session. « Exporter JSON » ou « Sauvegarder JSON » télécharge le dossier complet des points déjà enregistrés ; ce bouton n’ajoute pas un point. À l’étape 8, sélectionner chaque point, choisir Brut/Gain enregistré, RF/Enveloppe et Porte enregistrée/Zoom. Exporter le rapport HTML pour lecture et le JSON pour reprise. Vérifier la réouverture et le nombre de points avant transmission.',
'“Record point” adds the current pose and RF to the session. “Export JSON” or “Save JSON” downloads the complete dossier of already recorded points; it does not add a point. At step 8, select each point and choose Raw/Saved gain, RF/Envelope and Saved gate/Echo zoom. Export HTML for reading and JSON for resuming. Verify reopening and point count before sending.'),
('Étude d’ingénierie : une variable','Engineering study: one variable',
'Figer une référence, modifier une seule dimension ou rotation de l’indication, recalculer puis comparer le brut avec des réglages identiques. Restaurer la référence entre essais indépendants. Distinguer une variation d’indication d’un déplacement de sonde. Conserver paramètres, version du moteur, profil, brut et correction dans le journal ; ne pas corriger a posteriori les archives avec un nouveau profil.',
'Freeze a reference, change one flaw dimension or rotation, recalculate and compare raw RF using identical settings. Restore the reference between independent trials. Distinguish a flaw change from probe motion. Preserve parameters, engine version, profile, raw and corrected data in the log; do not retrospectively correct archives using a new profile.'),
('Périmètre acoustique à présenter','Acoustic scope to present',
'Le cas illustré utilise une fissure plane finie 3D, un matériau isotrope et une source mécanique effective dans le sabot, avec contact idéal et trajet direct. Le profil SDH emploie une approximation factorisée du champ sur la section du trou. Le modèle vivant n’est pas un piston multi-gaussien complet. Les retours de toute la jonction, le bruit de grains, l’anisotropie et l’étalonnage électrique ne sont pas démontrés ici. L’option de réflexion interne limitée est distincte du cas direct présenté.',
'The illustrated case uses a finite planar 3D crack, isotropic material and an effective mechanical source in the wedge, with ideal contact and direct paths. The SDH profile uses a factorized field approximation over the hole cross-section. The live model is not a complete multi-Gaussian piston. Full junction returns, grain noise, anisotropy and electrical calibration are not demonstrated here. The limited inner-reflection option is separate from the direct case shown.'),
('Évaluation avec les formateurs','Evaluation with trainers',
'Proposer un pilote : préparer un cas connu, faire exécuter le parcours sans aide, observer la recherche du maximum, demander la justification d’un écran vide, vérifier sauvegarde et reprise, puis recueillir temps, erreurs et compréhension. Définir ensemble des critères de réussite avant la séance. La vérification logicielle et analytique ne remplace pas une validation expérimentale indépendante du nozzle.',
'Propose a pilot: prepare a known case, have the learner perform the scan unaided, observe maximum searching, ask them to explain a blank display, verify saving and reopening, then collect time, errors and understanding. Agree success criteria before the session. Software and analytical checks do not replace independent experimental nozzle validation.'),
('Vers une première commande','Towards a first order',
'Proposer une prestation définie : adaptation d’un cas de formation, prise en main formateur, évaluation pilote et bilan. Pour les pièces CAD futures, demander unités, géométrie, matériau, sonde et références ; ne pas promettre un import CAD universel. Le PA offre une perspective d’économie de matériel à quantifier dans un pilote distinct. La RV et son matériel seront évalués ensuite, séparément du twin UT manuel.',
'Offer a defined service: tailor one training case, onboard the trainer, run a pilot and deliver findings. For future CAD parts request units, geometry, material, probe and references; do not promise universal CAD import. PA offers potential hardware savings to quantify in a separate pilot. VR and its hardware will be evaluated later, separately from the manual UT twin.')]
def build():
 checks={}
 for lang in ['FR','EN']:
  d=OUT/lang;d.mkdir(exist_ok=True)
  doc=Document();doc.styles['Normal'].font.size=Pt(11)
  title='Twin manuel nozzle — Formation et ingénierie' if lang=='FR' else 'Manual nozzle twin — Training and engineering'
  doc.add_heading(title,0);doc.add_paragraph('BYTE NDT · 13/12/2026 · '+APP)
  styles=getSampleStyleSheet();pdfmetrics.registerFont(TTFont('TrainingSans','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'));pdfmetrics.registerFont(TTFont('TrainingBold','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'));
  for sty in styles.byName.values():sty.fontName='TrainingBold' if sty.name in ('Title','Heading1') else 'TrainingSans'
  story=[Paragraph(html.escape(title),styles['Title']),Spacer(1,18)]
  prs=Presentation();prs.slide_width=PI(13.333);prs.slide_height=PI(7.5)
  for i,s in enumerate(SECTIONS):
   h=s[0 if lang=='FR' else 1];body=s[2 if lang=='FR' else 3]
   doc.add_heading(h,1);doc.add_paragraph(body)
   story.extend([Paragraph(html.escape(h),styles['Heading1']),Paragraph(html.escape(body),styles['BodyText']),Spacer(1,14)])
   image=OUT/(f'pose_{min(6,max(1,i-2)):02}.png' if i<9 else 'review.png')
   if lang=='EN':image=OUT/('operator_EN.png' if i<9 else 'review_EN.png')
   if i in (0,5,8):
    doc.add_picture(str(image),width=Inches(6));story.append(Image(str(image),width=460,height=460*PILImage.open(image).height/PILImage.open(image).width))
   slide=prs.slides.add_slide(prs.slide_layouts[6]);t=slide.shapes.add_textbox(PI(.5),PI(.35),PI(12.3),PI(.8));t.text=h;t.text_frame.paragraphs[0].font.size=PP(30)
   pic=slide.shapes.add_picture(str(image),PI(.5),PI(1.5),width=PI(7.2))
   tf=slide.shapes.add_textbox(PI(8),PI(1.5),PI(4.7),PI(4.9)).text_frame;tf.word_wrap=True
   # Three short extracts; full operational detail remains in speaker notes/manual.
   text=body.split('. ')
   for j,line in enumerate(text[:3]):
    p=tf.paragraphs[0] if j==0 else tf.add_paragraph();p.text=(line if len(line)<=125 else line[:122].rsplit(' ',1)[0]+'…')+'.';p.font.size=PP(18);p.space_after=PP(16)
   foot=slide.shapes.add_textbox(PI(.5),PI(7),PI(12),PI(.3));foot.text=f'BYTE NDT · {lang} · 13/12/2026 · {i+1}/{len(SECTIONS)}'
   slide.notes_slide.notes_text_frame.text=body
  answer_title='Exercice corrigé : résultats de cette exécution' if lang=='FR' else 'Worked exercise: results from this execution'
  doc.add_heading(answer_title,1)
  story.extend([Paragraph(answer_title,styles['Heading1'])])
  measured=json.loads((OUT/'SEQUENCE_CHECKS.json').read_text())['points']
  table=doc.add_table(rows=1,cols=3);table.style='Table Grid'
  for cell,value in zip(table.rows[0].cells,['Point','Z (mm)','RF brut / raw RF (pm)']):cell.text=value
  for row in measured:
   for cell,value in zip(table.add_row().cells,[str(row['point']),str(row['z_mm']),f"{row['raw_peak_pm']:.4f}"]):cell.text=value
  result=' ; '.join(f"Z {r['z_mm']} mm : {r['raw_peak_pm']:.4f} pm" for r in measured)
  story.extend([Paragraph(result,styles['BodyText']),Spacer(1,10)])
  answer=('À gain fixe, le pic brut augmente sur ces six poses. Le point 6 est le maximum de cet échantillon, pas une preuve de maximum global. Continuer de part et d’autre et réduire le pas. Réponses attendues : déplacer ne crée pas de point ; exporter ne crée pas de point ; un écran vide demande de vérifier calcul, temps et échelle ; un profil hors domaine ne s’extrapole pas.' if lang=='FR' else 'At fixed gain, the raw peak increases over these six poses. Point 6 is the maximum of this sample, not proof of a global maximum. Continue on both sides and reduce the step. Expected answers: moving does not create a point; exporting does not create a point; a blank display requires checking computation, time and scale; an out-of-domain profile is not extrapolated.')
  doc.add_paragraph(answer);story.append(Paragraph(answer,styles['BodyText']))
  docx=d/f'MANUEL_TWIN_NOZZLE_{lang}.docx';doc.save(docx)
  pdf=d/f'MANUEL_TWIN_NOZZLE_{lang}.pdf';SimpleDocTemplate(str(pdf)).build(story)
  ppt=d/f'PRESENTATION_TWIN_NOZZLE_{lang}.pptx';prs.save(ppt)
  text='\n'.join(p.text for p in Document(docx).paragraphs)
  assert all(s[0 if lang=='FR' else 1] in text for s in SECTIONS)
  assert len(Presentation(ppt).slides)==len(SECTIONS)
  assert len(PdfReader(pdf).pages)>0
  checks[lang]={'docx_sections':len(SECTIONS),'pptx_slides':len(SECTIONS),'pdf_pages':len(PdfReader(pdf).pages),'native_powerpoint_rendered':False}
 (OUT/'DOCUMENT_CHECKS.json').write_text(json.dumps(checks,indent=2))
 (OUT/'LIRE_D_ABORD_READ_FIRST.txt').write_text('FR : ouvrir FR/MANUEL_TWIN_NOZZLE_FR.docx. EN: open EN/MANUEL_TWIN_NOZZLE_EN.docx.\nApplication: '+APP+'\nSéquence JSON : six poses réellement recalculées, automatisées, synthétiques ; aucune donnée utilisateur. / JSON: six genuinely recalculated scripted synthetic poses; no user data.\nLes vidéos montrent une exécution guidée, sans accélération des calculs. / Videos show a guided execution without speeding up calculations.\nÉvaluation formation et étude ; aucune qualification industrielle revendiquée. / Training evaluation and study; no industrial qualification claimed.\n')
 print(checks,flush=True)
if __name__=='__main__':build()
