"""Build bilingual editable slides, printable papers and rehearsal notes.
All current screenshots remain explicitly labelled as a preparation edition.
"""
from pathlib import Path
import json,html,sys,re,shutil
from PIL import Image
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image as RLImage,PageBreak,Table,TableStyle,KeepTogether
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.colors import HexColor,white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from docx import Document
from docx.shared import Inches as DInches,Pt as DPt
from content import SLIDES,DATE,VERSION,APP
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from front_ui import operator_front
BASE=Path('/workspace/exports/BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12')
NAVY='0B2936';TEAL='087F82';ORANGE='E9A23B';INK='18343F';MUTED='58717B'
ORDER=[0,5,6,7,8,4,3,14,15,13,16,17,2,9,10,11,12,1]
# Fourteen spacious paper pages: familiar operator displays first, technical notes later.
PAPER=[('From probe motion to the report',[0],0),('Start with scanning',[5,3],5),('Read the A-scan',[6],6),('Preserve and replay',[7],7),('Compare one parameter',[8,9],8),('Prepare the numerical profile',[4],4),('Reference case',[2],2),('Reflection and edge diffraction',[10,11],10),('Size and wavelength',[12],12),('Engineering checks and scope',[13],13),('A service for trainers',[14,16],14),('VR with Fabien',[15],15),('Demonstration plan and files',[17],3)]
PAPER_FR=['Du geste au rapport','Commencer par le palpage','Lire l’A-scan','Conserver et relire','Comparer un paramètre','Préparer le profil numérique','Cas de référence','Réflexion et diffraction de bord','Dimensions et longueur d’onde','Vérifications d’ingénierie et périmètre','Un service pour les formateurs','RV avec Fabien','Déroulé et fichiers']
def asset(out,key):
 path=out/'visuels'/(key if key.endswith('.png') else key+'.png')
 return out/'visuels/workflow.png' if key=='11_guide.png' and not path.exists() else path
def fit(w,h,iw,ih):
 ratio=min(w/iw,h/ih);return iw*ratio,ih*ratio

def box(slide,x,y,w,h,text,size=22,bold=False,color=INK):
 sh=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=sh.text_frame;tf.word_wrap=True
 tf.margin_left=Pt(0);tf.margin_right=Pt(0);tf.margin_top=Pt(0);tf.margin_bottom=Pt(0)
 for i,line in enumerate(text.split('\n')):
  p=tf.paragraphs[0] if not i else tf.add_paragraph();p.text=line;p.font.name='Aptos';p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=RGBColor.from_string(color);p.space_after=Pt(10)
 return sh

def slides(lang,out):
 prs=Presentation();prs.slide_width=Inches(13.333333);prs.slide_height=Inches(7.5)
 prs.core_properties.title='BYTE NDT · Manual nozzle twin · '+lang;prs.core_properties.author='BYTE NDT'
 langkey=lang.lower()
 preview=[]
 for n,i in enumerate(ORDER):
  item=SLIDES[i];s=prs.slides.add_slide(prs.slide_layouts[6]);s.background.fill.solid();s.background.fill.fore_color.rgb=RGBColor(255,255,255)
  bar=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,0,0,prs.slide_width,Inches(.13));bar.fill.solid();bar.fill.fore_color.rgb=RGBColor.from_string(TEAL);bar.line.fill.background()
  tag=('ANNEXE TECHNIQUE' if lang=='FR' else 'TECHNICAL APPENDIX') if n>=12 else 'BYTE NDT · MANUAL NOZZLE TWIN'
  box(s,.55,.35,12.2,.35,tag,12,True,TEAL)
  box(s,.55,.87,12.2,.95,item[langkey],31,True)
  key='10_monitor_video.png' if i==0 else item['image'];path=asset(out,key);im=Image.open(path);w,h=fit(8.05,4.6,*im.size)
  s.shapes.add_picture(str(path),Inches(.5+(8.05-w)/2),Inches(2.0+(4.6-h)/2),width=Inches(w),height=Inches(h))
  for j,point in enumerate(item[langkey+'_points']):
   box(s,8.95,2.1+j*1.35,3.8,1.15,point,21,False)
  footer=('VERSION DE PRÉPARATION · acoustique complète à raccorder' if lang=='FR' else 'PREPARATION EDITION · full acoustics not yet coupled')
  box(s,.55,7.05,11.8,.26,f'{footer} · 12/12/2026',10,False,MUTED);box(s,12.1,7.02,.65,.3,f'{n+1:02}',12,True,TEAL)
  note=item[langkey+'_note']+'\n\n'+('Commenter l’image avant de lire les mots. Les schémas de principe ne sont pas des résultats calculés du nozzle.' if lang=='FR' else 'Explain the image before reading the words. Concept diagrams are not computed nozzle results.')
  s.notes_slide.notes_text_frame.text=note
  preview.append(f'<section><h2>{n+1:02} · {html.escape(item[langkey])}</h2><div class="row"><img src="visuels/{path.name}"><ul>'+''.join('<li>'+html.escape(t)+'</li>' for t in item[langkey+'_points'])+'</ul></div><p>'+html.escape(footer)+'</p><details><summary>Notes</summary>'+html.escape(note)+'</details></section>')
 prs.save(out/f'BYTE_NDT_PRESENTATION_{lang}.pptx')
 (out/f'APERÇU_SLIDES_{lang}.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font:20px system-ui;color:#18343f;background:#eef4f5;margin:20px}section{max-width:1280px;background:white;padding:25px;margin:20px auto;break-after:page}h2{font-size:30px}.row{display:flex;align-items:center;gap:30px}img{width:65%}ul{width:30%;font-size:24px}li{margin:25px 0}p,details{font-size:14px;color:#58717b}</style>'+''.join(preview))
 # Read the saved intended format, including editable text and speaker notes.
 check=Presentation(out/f'BYTE_NDT_PRESENTATION_{lang}.pptx')
 assert len(check.slides)==18 and all(s.notes_slide.notes_text_frame.text for s in check.slides)
 assert all(sh.left>=0 and sh.top>=0 and sh.left+sh.width<=check.slide_width+1000 and sh.top+sh.height<=check.slide_height+1000 for s in check.slides for sh in s.shapes)

pdfmetrics.registerFont(TTFont('DemoSans','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DemoBold','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
styles=getSampleStyleSheet()
styles.add(ParagraphStyle('TitleDemo',fontName='DemoBold',fontSize=24,leading=29,textColor=HexColor('#'+NAVY),spaceAfter=18))
styles.add(ParagraphStyle('BodyDemo',fontName='DemoSans',fontSize=10.4,leading=15,textColor=HexColor('#'+INK),spaceAfter=10))
styles.add(ParagraphStyle('PointDemo',fontName='DemoBold',fontSize=12,leading=17,textColor=HexColor('#'+TEAL),spaceAfter=9))
styles.add(ParagraphStyle('SmallDemo',fontName='DemoSans',fontSize=8.5,leading=12,textColor=HexColor('#'+MUTED),spaceAfter=8))

def extras(lang,page):
 fr=lang=='FR'
 if page==0:return ['Formation et étude d’ingénierie · dossier de préparation · FR / EN' if fr else 'Training and engineering study · preparation package · FR / EN','Les captures correspondent à la version actuelle : RF direct scalaire. Actualiser vidéo et captures lorsque le raccordement acoustique complet est vérifié.' if fr else 'Captures show the current direct scalar RF release. Update the video and screenshots after full acoustic coupling has been checked.']
 if page==3:return ['Pour commencer : extraire le ZIP puis ouvrir START_TWIN_WITH_GUIDE.html. Les explications s’affichent à côté. Choisir 8 · Relecture / rapport pour les six captures ; choisir RF signé ou enveloppe. Pour importer un autre dossier, utiliser « Charger mon JSON ». Conserver l’original.' if fr else 'Start by extracting the ZIP and opening START_TWIN_WITH_GUIDE.html. Explanations appear alongside. Choose 8 · Review/report for the six captures, then signed RF or envelope. Use “Load my JSON” to import another dossier. Preserve the original.']
 if page==4:return ['Exemple réellement calculé : longueur 6 → 8 mm, au point Z −98 mm, Az −50°, orientation 0°, gain 3 dB. Variation du pic : +1,035 dB dans le modèle direct scalaire. Ne modifier qu’un paramètre et restaurer la référence entre essais indépendants.' if fr else 'Computed example: length 6 → 8 mm at Z −98 mm, Az −50°, heading 0°, gain 3 dB. Peak change: +1.035 dB in the direct scalar model. Change only one parameter and restore the reference between independent trials.']
 if page==8:return ['Support mathématique : vitesse et dérivées ; équation des ondes ; intégrales de surface ; amplitude complexe et phase ; Fourier ; convergence du maillage. Le document mathématique complet est joint dans le dossier commun.' if fr else 'Mathematical support: velocity and derivatives; wave equation; surface integrals; complex amplitude and phase; Fourier; mesh convergence. Full mathematical notes are included in the shared folder.']
 if page==9:return ['Les derniers contrôles du code portent sur 51 tests acoustiques et 4 tests du lien dossier, complétés par des essais de navigateur. Les essais du package vérifient six RF archivés et la réouverture. Ce sont des contrôles logiciels et analytiques, sans validation expérimentale indépendante du nozzle.' if fr else 'The latest checks cover 51 acoustic tests and four dossier-bridge tests, plus browser checks. Package checks verify six archived RF traces and reopening. These are software and analytical checks, not independent experimental nozzle validation.']
 if page==12:return ['Déroulé de 10 minutes : 0–1 contexte ; 1–3 geste et A-scan ; 3–5 six captures ; 5–7 une variante ; 7–8 profil numérique ; 8–9 rapport ; 9–10 périmètre et choix d’un pilote. Avant la diffusion externe : revoir le statut acoustique, actualiser les médias et vérifier le cas sur l’ordinateur de présentation.' if fr else 'Ten-minute sequence: 0–1 context; 1–3 motion and A-scan; 3–5 six captures; 5–7 one variant; 7–8 numerical profile; 8–9 report; 9–10 scope and pilot choice. Before external release, review acoustic status, update media and reopen the case on the presentation computer.']
 return []

def paper(lang,out):
 key=lang.lower();story=[];doc=Document();section=doc.sections[0];section.top_margin=DInches(.6);section.bottom_margin=DInches(.6)
 doc.styles['Normal'].font.name='Calibri';doc.styles['Normal'].font.size=DPt(11)
 for n,(title,indices,imgindex) in enumerate(PAPER):
  if n:story.append(PageBreak());doc.add_page_break()
  title=PAPER_FR[n] if lang=='FR' else title
  story.append(Paragraph('BYTE NDT · '+('FORMATION & ÉTUDE' if lang=='FR' else 'TRAINING & ENGINEERING STUDY'),styles['SmallDemo']))
  story.append(Paragraph(html.escape(title),styles['TitleDemo']));doc.add_heading(title,level=1)
  if n==0:
   for e in extras(lang,n):story.append(Paragraph(html.escape(e),styles['PointDemo']));doc.add_paragraph(e)
  imagekey='10_monitor_video.png' if n==0 else SLIDES[imgindex]['image'];path=asset(out,imagekey);im=Image.open(path);iw,ih=fit(475,205,*im.size)
  story.append(RLImage(str(path),width=iw,height=ih));story.append(Spacer(1,12));doc.add_picture(str(path),width=DInches(6.1))
  for j in indices:
   item=SLIDES[j]
   if len(indices)==1:
    for t in item[key+'_points']:story.append(Paragraph('• '+html.escape(t),styles['PointDemo']));doc.add_paragraph(t,style='List Bullet')
   story.append(Paragraph(html.escape(item[key+'_note']),styles['BodyDemo']));doc.add_paragraph(item[key+'_note'])
  if n:
   for e in extras(lang,n):story.append(Paragraph(html.escape(e),styles['BodyDemo']));doc.add_paragraph(e)
  if n in (0,12):
   label='Application en ligne' if lang=='FR' else 'Online app';story.append(Paragraph(f'{label} : <link href="{APP}" color="#087f82">{APP}</link>',styles['SmallDemo']));doc.add_paragraph(APP)
 def foot(canvas,document):
  canvas.saveState();canvas.setStrokeColor(HexColor('#'+TEAL));canvas.line(36,37,A4[0]-36,37);canvas.setFont('DemoSans',7.4);canvas.setFillColor(HexColor('#'+MUTED))
  text='Version de préparation · acoustique complète à raccorder' if lang=='FR' else 'Preparation edition · full acoustics not yet coupled'
  canvas.drawString(36,25,text+' · 12/12/2026');canvas.drawRightString(A4[0]-36,25,str(document.page));canvas.restoreState()
 pdf=SimpleDocTemplate(str(out/f'BYTE_NDT_DOSSIER_{lang}.pdf'),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=38,bottomMargin=50,title='BYTE NDT training and engineering study — '+lang,author='BYTE NDT')
 pdf.build(story,onFirstPage=foot,onLaterPages=foot);doc.save(out/f'BYTE_NDT_DOSSIER_EDITABLE_{lang}.docx')


def notes(lang,out):
 key=lang.lower();lines=['# BYTE NDT · '+('Conducteur de présentation' if lang=='FR' else 'Presenter rehearsal notes'),'','**'+('Version de préparation : actualiser après vérification du raccordement acoustique complet.' if lang=='FR' else 'Preparation edition: update after checking full acoustic coupling.')+'**','']
 for n,i in enumerate(ORDER):lines+=['## '+str(n+1)+' · '+SLIDES[i][key],'',SLIDES[i][key+'_note'],'']
 lines+=['## '+('Démarrage et vérification' if lang=='FR' else 'Launch and checks'),'']+extras(lang,3)+['']+extras(lang,12)
 (out/f'CONDUCTEUR_{lang}.md').write_text('\n'.join(lines))


PACKAGE_START_JS = """<script>
let packageInitialScan=false;
document.getElementById('guideFrame').addEventListener('load',()=>setTimeout(()=>{
 const doc=document.getElementById('guideFrame').contentDocument;
 if(!doc)return;
 const word=active==='FR'?'Palpage':'Scan';
 const entry=[...doc.querySelectorAll('summary')].find(s=>s.textContent.trim().startsWith('7')&&s.textContent.includes(word));
 if(entry){entry.closest('details').open=true;entry.scrollIntoView({block:'start'});}
},80));
document.getElementById('twinFrame').addEventListener('load',()=>{
 if(packageInitialScan)return;
 const api=document.getElementById('twinFrame').contentWindow.BYTE_NDT;
 if(api?.manualWorkflow){api.manualWorkflow.show('scan');packageInitialScan=true;}
});
document.getElementById('frontHelp').click();
</script>"""

def start_page(lang,out):
 standalone=(out/'OUVRIR_DEMO_HORS_LIGNE.html').read_text()
 # Keep all explanations alongside, with independent panel scrolling and FR/EN switch.
 wrapper=operator_front(standalone,(ROOT/'assets/MANUEL_TWIN_MANUEL_FR_EN.html').read_text(),(ROOT/'assets/FICHES_ACOUSTIQUE_FR_EN.html').read_text())
 wrapper+=PACKAGE_START_JS
 (out/'START_TWIN_WITH_GUIDE.html').write_text(wrapper)
 fr=lang=='FR';title='BYTE NDT · Formation et étude d’ingénierie' if fr else 'BYTE NDT · Training and engineering study'
 items=[('START_TWIN_WITH_GUIDE.html','Ouvrir le twin + explications à côté' if fr else 'Open twin + explanations alongside'),(f'BYTE_NDT_DOSSIER_{lang}.pdf','Document imprimable' if fr else 'Printable paper'),(f'BYTE_NDT_PRESENTATION_{lang}.pptx','PowerPoint modifiable' if fr else 'Editable PowerPoint'),(f'BYTE_NDT_VIDEO_{lang}.mp4','Vidéo sous-titrée, sans narration' if fr else 'Captioned video, without narration'),('CAS_DEMO_6_POINTS.json','Dossier synthétique — six captures RF' if fr else 'Synthetic dossier — six RF captures'),('RAPPORT_EXEMPLE_DEMO.html','Rapport exemple' if fr else 'Example report'),(f'CONDUCTEUR_{lang}.md','Notes pour présenter' if fr else 'Presenter notes'),(f'BYTE_NDT_WORKSHOP_{lang}.pdf','Exercices, corrigé et revue d’ingénierie' if fr else 'Exercises, instructor key and engineering review'),(f'BYTE_NDT_DOSSIER_EDITABLE_{lang}.docx','Document papier modifiable' if fr else 'Editable paper document')]
 page=f'<!doctype html><html lang="{key if (key:=lang.lower()) else "en"}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>body{{font:20px system-ui;color:#18343f;max-width:980px;margin:40px auto;padding:20px;background:#f3f7f8}}a{{color:#087f82}}li{{margin:20px 0}}.note{{padding:18px;border-left:5px solid #e9a23b;background:white}}</style><h1>{title}</h1><p class="note">'+('Version de préparation · 12/12/2026. Captures actuelles : RF direct scalaire. Le raccordement acoustique complet reste à vérifier ; actualiser les médias avant diffusion finale.' if fr else 'Preparation edition · 12/12/2026. Current captures use direct scalar RF. Full acoustic coupling remains to be verified; update media before final release.')+'</p><p>'+('Extraire tout le ZIP avant d’ouvrir les fichiers. Le twin autonome contient déjà six captures ; il n’est pas vide.' if fr else 'Extract the whole ZIP before opening files. The standalone twin already contains six captures; it is not empty.')+'</p><ul>'+''.join(f'<li><a href="{html.escape(path)}">{html.escape(label)}</a></li>' for path,label in items)+'</ul><p><a href="../START_FR_EN.html">Français / English</a></p></html>'
 (out/'START.html').write_text(page)


def main():
 for lang in ('FR','EN'):
  out=BASE/lang;slides(lang,out);paper(lang,out);notes(lang,out);start_page(lang,out)
  print('Built paper PDF/DOCX, 18 editable slides and side-by-side start page:',lang,flush=True)
 shared=BASE/'COMMON';shared.mkdir(exist_ok=True)
 for name in ['SUPPORT_MATHEMATIQUE_PROPAGATION_FR_EN.md','ESSAIS_RV_FABIEN_FR_EN.md','FINALISATION_TWIN_MANUEL_FR_EN.md']:
  shutil.copyfile(ROOT/name,shared/name)
 shutil.copyfile(ROOT/'assets/FICHES_ACOUSTIQUE_FR_EN.pptx',shared/'ACOUSTIC_TEACHING_CARDS_FR_EN.pptx')
 (BASE/'START_FR_EN.html').write_text('''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>body{font:22px system-ui;background:#edf4f5;color:#18343f;max-width:900px;margin:70px auto;padding:25px}a{display:block;background:#087f82;color:white;padding:25px;margin:25px 0;border-radius:8px;text-decoration:none}.note{font-size:18px}</style><h1>BYTE NDT · Manual nozzle twin</h1><h2>Formation & étude d’ingénierie<br>Training & engineering study</h2><a href="FR/START.html">Français →</a><a href="EN/START.html">English →</a><p class="note">Version de préparation / Preparation edition · 12 December 2026<br>RF opérateur direct scalaire / Direct scalar operator RF<br>Raccordement acoustique complet à vérifier / Full acoustic coupling requires verification.</p>''')
 (BASE/'README_FR_EN.txt').write_text('''BYTE NDT — PACKAGE DE PRÉPARATION / PREPARATION PACKAGE — 12/12/2026

1. Extraire le ZIP / Extract the ZIP.
2. Ouvrir START_FR_EN.html / Open START_FR_EN.html.
3. Choisir FR ou EN / Choose FR or EN.
4. START_TWIN_WITH_GUIDE.html ouvre le cas et les explications côte à côte.
   START_TWIN_WITH_GUIDE.html opens the case with explanations alongside.

Contenu / Contents
- 2 dossiers PDF et DOCX, FR et EN / 2 PDF and editable DOCX papers, FR and EN.
- 2 PowerPoint, 18 diapositives chacun avec notes / 2 PowerPoints, 18 slides each with notes.
- 2 vidéos MP4 sous-titrées sans narration / 2 captioned MP4 videos without narration.
- Cas synthétique, six captures RF, rapport HTML, application autonome et guide.
  Synthetic case, six RF captures, HTML report, standalone app and guide.
- Conducteurs et supports mathématiques/RV / Presenter notes, mathematical and VR support.

ÉTAT / STATUS
Supports prêts pour relecture, pas un lancement acoustique complet annoncé.
Materials for review, not an announcement of completed full acoustics.
Les captures actuelles montrent le RF direct scalaire. Refaire les prises après
vérification du raccordement élastique / GTD couplé et de son étalonnage.
Current captures show direct scalar RF. Recapture after checking coupled elastic/
GTD integration and its matching calibration.
Le profil du cas est un exercice NUMÉRIQUE V1/CAD/transfert, pas un étalonnage mesuré.
The case profile is a NUMERICAL V1/DAC/transfer exercise, not measured calibration.
Aucune donnée privée de dossier JMP ou archive Springer redistribuée.
No private JMP dossier data or Springer archive is redistributed.

Avant Marlier / Digital Normandy : revoir périmètre, médias et fichiers sur le poste.
Before Marlier / Digital Normandy: review scope, media and files on the demo computer.
Aucun email envoyé / No email sent.
''')
if __name__=='__main__':main()
