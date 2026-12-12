"""Verify formats/provenance, retain reusable sources and create the release ZIP."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,zipfile,re
from html.parser import HTMLParser
from pptx import Presentation
from pypdf import PdfReader
from docx import Document
ROOT=Path(__file__).resolve().parents[1]
BASE=Path('/workspace/exports/BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12')
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[]
 def handle_starttag(self,tag,attrs):
  if tag=='a':self.links.extend(v for k,v in attrs if k=='href')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 results={'edition':'PREPARATION','date':'2026-12-12','operator_model':'DIRECT_SCALAR_KIRCHHOFF_BROADBAND','full_elastic_gtd_operator_coupling_complete':False,'languages':{},'private_dossiers_included':False,'springer_archives_included':False,'videos_have_narration':False}
 for lang in ('FR','EN'):
  out=BASE/lang
  for name in ['START.html','START_TWIN_WITH_GUIDE.html','OUVRIR_DEMO_HORS_LIGNE.html','CAS_DEMO_6_POINTS.json','RAPPORT_EXEMPLE_DEMO.html',f'BYTE_NDT_DOSSIER_{lang}.pdf',f'BYTE_NDT_DOSSIER_EDITABLE_{lang}.docx',f'BYTE_NDT_WORKSHOP_{lang}.pdf',f'BYTE_NDT_PRESENTATION_{lang}.pptx',f'BYTE_NDT_VIDEO_{lang}.mp4']:
   assert (out/name).is_file(),name
  case=json.loads((out/'CAS_DEMO_6_POINTS.json').read_text());samples=case['manual_scan']['samples']
  assert case['package_provenance']['case']=='SYNTHETIC_PUBLIC_TRAINING_DEMO'
  assert len(samples)==6 and all(any(e.get('waveform',{}).get('rf') for e in s.get('echo_events',[])) for s in samples)
  prs=Presentation(out/f'BYTE_NDT_PRESENTATION_{lang}.pptx');assert len(prs.slides)==18
  assert all(s.notes_slide.notes_text_frame.text.strip() for s in prs.slides)
  paper=PdfReader(out/f'BYTE_NDT_DOSSIER_{lang}.pdf');worksheet=PdfReader(out/f'BYTE_NDT_WORKSHOP_{lang}.pdf')
  assert len(paper.pages)==13 and len(worksheet.pages)==3
  assert all(len(p.extract_text().strip())>100 for p in paper.pages)
  doc=Document(out/f'BYTE_NDT_DOSSIER_EDITABLE_{lang}.docx');assert len(doc.paragraphs)>50
  movie=out/f'BYTE_NDT_VIDEO_{lang}.mp4'
  probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(movie)]))
  video=next(s for s in probe['streams'] if s['codec_type']=='video');assert video['codec_name']=='h264' and video['width']==1280 and video['height']==720
  duration=float(probe['format']['duration']);assert abs(duration-142)<.3
  subs=[s for s in probe['streams'] if s['codec_type']=='subtitle'];assert {s.get('tags',{}).get('language') for s in subs}=={'fra','eng'}
  subprocess.run(['ffmpeg','-hide_banner','-v','error','-i',str(movie),'-map','0:v:0','-f','null','-'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
  timing=json.loads((out/'sources_video/capture_timing.json').read_text());raw=out/'sources_video'/timing['raw_file']
  sources=BASE/'VIDEO_SOURCES'/lang;sources.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(raw,sources/'ACTUAL_PROBE_RF_CAPTURE.webm')
  timing['original_capture_filename']=timing['raw_file'];timing['raw_file']='ACTUAL_PROBE_RF_CAPTURE.webm'
  (sources/'CAPTURE_TIMING.json').write_text(json.dumps(timing,indent=2))
  for file in (out/'sources_video/edit').glob('*.png'):shutil.copyfile(file,sources/file.name)
  for htmlfile in [out/'START.html',out/f'APERÇU_SLIDES_{lang}.html']:
   parser=Links();parser.feed(htmlfile.read_text())
   for link in parser.links:
    if link.startswith(('http:','https:','#','javascript:')):continue
    assert (htmlfile.parent/link).resolve().exists(),link
  results['languages'][lang]={'paper_pages':13,'worksheet_pages':3,'editable_slides':18,'speaker_notes':True,'recorded_rf_points':6,'video_duration_s':duration,'video_resolution':'1280x720','video_codec':'H264','embedded_subtitles':['fra','eng'],'full_video_decode':'passed','docx_readback':'passed'}
 # Keep generation sources without Python caches or private external data.
 sources=BASE/'BUILD_SOURCES';sources.mkdir(exist_ok=True)
 for file in (ROOT/'communication').iterdir():
  if file.suffix in ('.py','.md'):shutil.copyfile(file,sources/file.name)
 for name in ['REFERENCE_GTD_SH_FR_EN.html','REFERENCE_SDH_ELASTIQUE_FR_EN.html']:
  shutil.copyfile(ROOT/'assets'/name,BASE/'COMMON'/name)
 results['browser_checks']=json.loads((BASE/'BROWSER_CHECKS.json').read_text())
 results['app_source_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 results['pptx_verification']='Structural readback, editable text/notes and bounds; HTML layout preview. Native Microsoft PowerPoint rendering not performed here.'
 (BASE/'QUALITY_CHECKS.json').write_text(json.dumps(results,indent=2,ensure_ascii=False)+'\n')
 # Exclude scratch encodes, old failed raw recordings and browser working files.
 files=[p for p in BASE.rglob('*') if p.is_file() and 'sources_video' not in p.parts and '__pycache__' not in p.parts and p.name!='MANIFEST_SHA256.json']
 manifest={str(p.relative_to(BASE)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(files)}
 (BASE/'MANIFEST_SHA256.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
 files.append(BASE/'MANIFEST_SHA256.json')
 archive=BASE.with_suffix('.zip')
 with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
  for file in files:z.write(file,arcname=str(Path(BASE.name)/file.relative_to(BASE)))
 with zipfile.ZipFile(archive) as z:assert z.testzip() is None
 print(json.dumps({'zip':str(archive),'size_mb':round(archive.stat().st_size/1024/1024,2),'files':len(files),'checks':results['languages']},indent=2),flush=True)
if __name__=='__main__':main()
