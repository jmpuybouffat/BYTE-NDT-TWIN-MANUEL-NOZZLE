from pathlib import Path
import hashlib,json,zipfile,subprocess,shutil,html
from pptx import Presentation
from docx import Document
from pypdf import PdfReader
B=Path('/workspace/exports/BYTE_NDT_GUIDED_SCAN_FR_EN');ROOT=Path(__file__).resolve().parents[1]
checks={}
for lang in ['FR','EN']:
 d=B/lang;movie=d/f'PALPAGE_GUIDE_{lang}.mp4';probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(movie)]));assert probe['streams'][0]['codec_name']=='h264'
 subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 case=json.loads((d/f'EXAMEN_GUIDE_{lang}.json').read_text());samples=case['manual_scan']['samples'];assert len(samples)==3;assert all(s['elastic_3d_rf']['pose']['z_mm']==s['z_mm'] for s in samples);assert samples[-1]['scan_guidance']['compatibility']=='COMPATIBLE'
 assert len(Document(d/f'MODE_EMPLOI_PALPAGE_GUIDE_{lang}.docx').paragraphs)>10
 pdf=PdfReader(d/f'MODE_EMPLOI_PALPAGE_GUIDE_{lang}.pdf');assert all(p.extract_text().strip() for p in pdf.pages)
 prs=Presentation(d/f'CONFERENCE_TWIN_MANUEL_GUIDE_{lang}.pptx');assert len(prs.slides)==11
 v=json.loads((d/'VIDEO_CHECKS.json').read_text());assert v['actual_mouse_motion'] and v['before_mouse']!=v['after_mouse'] and not v['accelerated']
 checks[lang]={'video_duration_s':float(probe['format']['duration']),'video_decode':'passed','actual_mouse_motion':True,'RF_records':3,'DOCX_readback':'passed','PDF_pages':len(pdf.pages),'conference_slides':11,'native_office_rendered':False}
 links=[(f'MODE_EMPLOI_PALPAGE_GUIDE_{lang}.docx','Mode d’emploi DOCX / DOCX instructions'),(f'MODE_EMPLOI_PALPAGE_GUIDE_{lang}.pdf','PDF'),(f'PALPAGE_GUIDE_{lang}.mp4','Vidéo / Video'),(f'PALPAGE_GUIDE_{lang}.srt','Sous-titres séparés / Separate subtitles'),(f'CONFERENCE_TWIN_MANUEL_GUIDE_{lang}.pptx','Conférence PowerPoint / Conference slides'),(f'EXAMEN_GUIDE_{lang}.json','Examen enregistré : 3 points / Saved examination: 3 points')]
 (d/'START.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font:20px system-ui;max-width:900px;margin:40px auto;line-height:1.6}li{margin:18px}</style><h1>BYTE NDT · Palpage guidé / Guided scanning · '+lang+'</h1><p><a href="https://byte-ndt-twin-manuel-nozzle.streamlit.app/">Application Streamlit</a></p><ul>'+''.join('<li><a href="'+p+'">'+label+'</a></li>' for p,label in links)+'</ul><p>Cas synthétique, tube principal, trajet direct. Couverture complète non validée. / Synthetic case, main pipe, direct path. Complete coverage not validated.</p>')
 for p,_ in links:assert (d/p).exists()
(B/'START_FR_EN.html').write_text('<!doctype html><meta charset="utf-8"><h1>BYTE NDT · Palpage guidé / Guided scanning</h1><p><a href="FR/START.html">Français</a></p><p><a href="EN/START.html">English</a></p>')
(B/'LIRE_D_ABORD_READ_FIRST.txt').write_text('Extraire tout puis ouvrir START_FR_EN.html. / Extract all and open START_FR_EN.html.\nDans Streamlit, choisir Ouvrir le cas soudure — vue et palpage guidé. / In Streamlit, choose Open weld case — view and guided scan.\nLes vidéos montrent de vrais gestes souris et de vrais recalculs, sans accélération. Elles sont sans narration ; SRT séparés de même nom disponibles. / Videos show actual mouse gestures and recalculation without speed-up. No narration; separate matching SRT subtitles supplied.\nLe JSON contient trois points du cas synthétique, pas des données utilisateur. / JSON contains three synthetic-case records, not user data.\nLe paquet ne fournit pas un calcul RF 3D hors ligne. Utiliser Streamlit. / This package does not provide offline 3D RF computation. Use Streamlit.\n')
(B/'QUALITY_CHECKS.json').write_text(json.dumps(checks,indent=2));shutil.copyfile(ROOT/'assets/BYTE_NDT_WELD_GUIDANCE_DEMO.json',B/'CAS_SOUDURE_GUIDE.json')
source=B/'BUILD_SOURCES';source.mkdir(exist_ok=True)
for name in ['tools/build_weld_guidance_demo.py','tools/record_guided_scan.py','communication/build_guided_scan_usage.py','communication/build_guided_scan_conference.py','communication/finalize_guided_scan.py']:shutil.copyfile(ROOT/name,source/Path(name).name)
files=[p for p in B.rglob('*') if p.is_file() and 'sources' not in p.parts and p.name!='MANIFEST_SHA256.json'];manifest=B/'MANIFEST_SHA256.json';manifest.write_text(json.dumps({str(p.relative_to(B)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2))
out=Path(str(B)+'.zip')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
 for p in files+[manifest]:z.write(p,str(p.relative_to(B.parent)))
with zipfile.ZipFile(out) as z:assert z.testzip() is None
print(json.dumps(checks));print(out,out.stat().st_size)
