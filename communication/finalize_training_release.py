from pathlib import Path
import json,subprocess,hashlib,zipfile,html,shutil
BASE=Path('/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13')
ROOT=Path(__file__).resolve().parents[1]
def main():
 checks=json.loads((BASE/'DOCUMENT_CHECKS.json').read_text())
 data=json.loads((BASE/'SEQUENCE_FORMATION_6_POINTS.json').read_text())
 assert len(data['manual_scan']['samples'])==6
 for lang in ['FR','EN']:
  folder=BASE/lang;movie=folder/f'EXECUTION_SCAN_{lang}.mp4'
  probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(movie)]))
  dur=float(probe['format']['duration'])
  subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
  text=('Exécution guidée dans l’application · positions numériques · calculs non accélérés\nDéplacer → attendre le RF → enregistrer → exporter → relire' if lang=='FR' else 'Guided execution in the application · numeric poses · computations not accelerated\nMove → wait for RF → record → export → replay')
  (folder/f'EXECUTION_SCAN_{lang}.srt').write_text('1\n00:00:00,000 --> '+f'{int(dur)//3600:02}:{int(dur)%3600//60:02}:{int(dur)%60:02},000\n'+text+'\n')
  case=json.loads((folder/f'SCAN_VIDEO_{lang}.json').read_text());assert len(case['manual_scan']['samples'])==6
  checks[lang]['video']={'duration_s':dur,'codec':probe['streams'][0]['codec_name'],'full_decode':'passed','recorded_points':6,'method':'actual scripted browser clicks and numeric moves','narration':False}
  links=[(f'MANUEL_TWIN_NOZZLE_{lang}.docx','Manuel DOCX' if lang=='FR' else 'DOCX manual'),(f'MANUEL_TWIN_NOZZLE_{lang}.pdf','PDF'),(f'PRESENTATION_TWIN_NOZZLE_{lang}.pptx','PowerPoint'),(movie.name,'Vidéo' if lang=='FR' else 'Video'),(f'EXECUTION_SCAN_{lang}.srt','Sous-titres' if lang=='FR' else 'Subtitles'),(f'SCAN_VIDEO_{lang}.json','JSON — 6 points'),(f'EVALUATION_FORMATEUR_{lang}.docx','Évaluation formateur / Trainer evaluation')]
  (folder/'START.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font:20px system-ui;max-width:900px;margin:50px auto;line-height:1.6}li{margin:18px}</style><h1>BYTE NDT · '+lang+'</h1><p>Formation / Training · 13/12/2026</p><ul>'+''.join('<li><a href="'+p+'">'+label+'</a></li>' for p,label in links)+'</ul><p><a href="https://byte-ndt-twin-manuel-nozzle.streamlit.app/">Application Streamlit</a></p>')
 (BASE/'START_FR_EN.html').write_text('<!doctype html><meta charset="utf-8"><h1>BYTE NDT · Formation / Training</h1><p><a href="FR/START.html">Français</a></p><p><a href="EN/START.html">English</a></p>')
 (BASE/'QUALITY_CHECKS.json').write_text(json.dumps(checks,indent=2))
 source=BASE/'BUILD_SOURCES';source.mkdir(exist_ok=True)
 for name in ['capture_training_3d.py','build_training_release.py','record_training_operations.py','finalize_training_release.py','build_trainer_evaluation.py']:shutil.copyfile(ROOT/'communication'/name,source/name)
 files=[p for p in BASE.rglob('*') if p.is_file() and 'video_sources' not in p.parts and p.name!='MANIFEST_SHA256.json']
 (BASE/'MANIFEST_SHA256.json').write_text(json.dumps({str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},indent=2))
 with zipfile.ZipFile(str(BASE)+'.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in files+[BASE/'MANIFEST_SHA256.json']:z.write(p,str(p.relative_to(BASE.parent)))
 print(json.dumps(checks),flush=True)
if __name__=='__main__':main()
