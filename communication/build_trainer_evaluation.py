from pathlib import Path
from docx import Document
from docx.shared import Pt
BASE=Path('/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13')
ROWS=[
('Ouvrir et identifier le cas','Open and identify the case','Identifier sonde, matériau, indication et point préchargé.','Identify probe, material, flaw and preloaded point.'),
('Préparer le profil','Prepare the profile','Distinguer profil sauvegardé, activé et réellement appliqué.','Distinguish a saved, enabled and actually applied profile.'),
('Déplacer la sonde','Move the probe','Montrer Az, Z, orientation et arrêter à une pose choisie.','Show Az, Z, heading and stop at a chosen pose.'),
('Attendre le calcul','Wait for computation','Expliquer pourquoi enregistrer est bloqué pendant le calcul.','Explain why recording is blocked during computation.'),
('Lire le RF','Read RF','Distinguer RF signé, enveloppe, amplitude et temps.','Distinguish signed RF, envelope, amplitude and time.'),
('Chercher le maximum','Search for the maximum','Comparer à réglages fixes et resserrer le pas sans conclure sur six points seuls.','Compare with fixed settings and refine the step without claiming a global maximum from six points alone.'),
('Expliquer un écran vide','Explain a blank display','Vérifier attente, fenêtre temporelle, échelle et domaine du profil.','Check pending computation, time window, scale and profile domain.'),
('Enregistrer et exporter','Record and export','Ajouter un point, vérifier le compteur, exporter puis rouvrir le JSON.','Add a point, check the counter, export and reopen JSON.'),
('Relire et comparer','Replay and compare','Retrouver chaque pose et son RF, sans changer l’archive.','Find each pose and its RF without changing the archive.'),
('Connaître le périmètre','Understand scope','Expliquer la différence entre calcul pédagogique, vérification et qualification expérimentale.','Explain the difference between training computation, verification and experimental qualification.')]
for lang in ['FR','EN']:
 fr=lang=='FR';doc=Document();doc.styles['Normal'].font.size=Pt(10)
 doc.add_heading('Évaluation formateur et spécifications du twin' if fr else 'Trainer evaluation and twin specifications',0)
 doc.add_paragraph('BYTE NDT · 13/12/2026 · Normandy · '+('Fiche à remplir pendant le déroulé ; aucun résultat n’est présumé.' if fr else 'Complete during the walkthrough; no outcome is presumed.'))
 doc.add_paragraph('Formateur / Trainer : __________________  Date : __________\nApprenant / Learner : __________________  Version / Case : __________________')
 doc.add_paragraph('Noter A = autonome, H = avec aide, N = non réalisé. Fixer les critères de réussite avec le formateur avant la séance.' if fr else 'Mark A = independent, H = with help, N = not completed. Agree success criteria with the trainer before the session.')
 table=doc.add_table(rows=1,cols=4);table.style='Table Grid'
 for c,t in zip(table.rows[0].cells,(['Étape','Action observable','A / H / N','Difficulté / modification'] if fr else ['Step','Observable action','A / H / N','Issue / change'])):c.text=t
 for row in ROWS:
  cells=table.add_row().cells
  cells[0].text=row[0 if fr else 1];cells[1].text=row[2 if fr else 3];cells[2].text='____';cells[3].text='________________'
 doc.add_page_break();doc.add_heading('Transformer les observations en spécifications' if fr else 'Turn observations into specifications',1)
 questions=(['Public et prérequis : qui doit apprendre quoi ?','Cas et géométries : quelles pièces, quels matériaux, quelles indications ?','Scénarios : quel parcours, quelles erreurs à provoquer et à expliquer ?','Interface : quelles vues simultanées, quels zooms, quelles unités ?','Formateur : quels réglages verrouiller, quelles variantes autoriser ?','Acoustique : quels trajets et phénomènes sont requis, quelles références de comparaison ?','Réactivité : quelle attente acceptable sur quel ordinateur et quelle connexion ?','Traçabilité : quelles données, quels rapports et quelle durée de conservation ?','Validation : quels critères mesurables, quels essais indépendants, qui les approuve ?','Pilote : périmètre, livrables, accompagnement, calendrier et coût à convenir.'] if fr else ['Audience and prerequisites: who needs to learn what?','Cases and geometry: which parts, materials and flaws?','Scenarios: which scan path and which mistakes should be provoked and explained?','Interface: which simultaneous views, zooms and units?','Trainer controls: which settings must be locked and which variants allowed?','Acoustics: which paths and mechanisms are required, and which comparison references?','Responsiveness: what waiting time is acceptable on which computer and connection?','Traceability: which data, reports and retention period?','Validation: which measurable criteria, independent tests and approver?','Pilot: agree scope, deliverables, support, schedule and price.'])
 for q in questions:doc.add_paragraph(q);doc.add_paragraph('________________________________________________________________')
 doc.save(BASE/lang/f'EVALUATION_FORMATEUR_{lang}.docx')
print('Created separate FR/EN trainer evaluation forms')
