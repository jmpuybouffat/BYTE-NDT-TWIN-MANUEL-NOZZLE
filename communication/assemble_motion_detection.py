from pathlib import Path
import subprocess,json
from docx import Document
from docx.shared import Inches
BASE=Path('/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13')
checks={}
for lang in ['FR','EN']:
 d=BASE/lang;fr=lang=='FR';dest=d/f'EXAMEN_GESTE_DETECTION_{lang}.mp4'
 filt='[0:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=25,setpts=PTS-STARTPTS[a];[1:v]setsar=1,fps=25,setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]'
 subprocess.run(['ffmpeg','-y','-v','error','-i',str(d/f'EXECUTION_SCAN_{lang}.mp4'),'-i',str(d/f'GESTE_PARCOURS_DETECTION_{lang}.mp4'),'-filter_complex',filt,'-map','[v]','-c:v','libx264','-preset','fast','-crf','22','-pix_fmt','yuv420p',str(dest)],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(dest)]))
 subprocess.run(['ffmpeg','-v','error','-i',str(dest),'-f','null','-'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 duration=float(probe['format']['duration']);checks[lang]={'duration_s':duration,'decode':'passed','resolution':[1280,720],'experimental':False,'live_coupled_section_in_app':False,'chapters':['actual browser operations','saved-pose explanatory replay'],'narration':False}
 doc=Document();doc.add_heading('Geste, parcours et détection — lire le film' if fr else 'Motion, path and detection — film guide',0)
 doc.add_paragraph('BYTE NDT · 13/12/2026 · '+('Première version à examiner ensemble' if fr else 'First version for joint review'))
 doc.add_paragraph('Le premier chapitre montre les opérations réellement exécutées dans l’application : six déplacements par coordonnées, attente du calcul, enregistrements, export et relecture. Le second est un débriefing construit à partir des mêmes poses et des mêmes RF sauvegardés ; ce n’est pas une capture de coupe mobile déjà intégrée dans l’application.' if fr else 'Chapter one shows actual operations in the application: six numeric moves, computation waits, recordings, export and replay. Chapter two is a debriefing constructed from the same saved poses and RF traces; it is not a recording of a moving section already integrated in the application.')
 doc.add_picture(str(BASE/'motion_detection_sources'/lang/'frame_04.png'),width=Inches(6.3))
 doc.add_heading('Les quatre vues' if fr else 'The four views',1)
 texts=(['La pose sur la surface : le point jaune identifie la sonde, MF1 est la cible révélée au formateur.','La coupe : les trajets géométriques longitudinaux et transversaux réfractés sont calculés de la source effective du sabot au centre de MF1, sur le cylindre. Les axes ont la même échelle.','L’A-scan : RF signé et enveloppe bruts, conservés sans modification. Les repères L/L, L/T=T/L et T/T sont des temps centraux aller-retour, pas une identification complète des paquets issus de la fissure finie.','Le B-scan : six réponses distinctes, à échelle fixe. Les zones grises sont hors des fenêtres RF sauvegardées ; elles ne représentent pas une absence d’écho mesurée.'] if fr else ['Surface pose: yellow identifies the probe; MF1 is the target revealed to the trainer.','Section: longitudinal and transverse refracted geometric paths are calculated from the effective wedge source to the MF1 centre on the cylinder. Axes use equal scale.','A-scan: saved raw signed RF and envelope, unchanged. L/L, L/T=T/L and T/T markers are central round-trip times, not a complete identification of finite-crack wave packets.','B-scan: six discrete responses at fixed scale. Grey areas lie outside saved RF windows; they do not represent a measured absence of echo.'])
 for t in texts:doc.add_paragraph(t,style='List Bullet')
 doc.add_paragraph('L’objectif pédagogique est de comprendre le lien entre pose, trajet et réponse. Le film ne prouve ni la couverture complète de la soudure ni une qualification instrument. Le parcours suit ici une ligne à azimut constant ; le parcours suivant la zone critique de la soudure reste à définir à partir de sa géométrie.' if fr else 'The learning objective is to understand the link between pose, path and response. The film proves neither complete weld coverage nor instrument qualification. This path follows a constant-azimuth line; a path following the critical weld zone remains to be defined from its geometry.')
 doc.save(d/f'LIRE_FILM_GESTE_DETECTION_{lang}.docx')
 print(lang,duration,flush=True)
(BASE/'ASSEMBLY_CHECKS.json').write_text(json.dumps(checks,indent=2))
