# Édition formation 3D / 3D training edition — 13 décembre 2026

La nouvelle édition utilise une séquence de six poses réellement recalculées avec
le moteur 3D direct et son profil SDH numérique. Deux manuels DOCX distincts,
PDF, présentations de 13 diapositives avec notes, vidéos de clics et calculs
non accélérés, JSON et fiches d’évaluation formateur sont produits dans
`/workspace/exports/BYTE_NDT_FORMATION_FR_EN_2026-12-13/`.
Les vidéos montrent des déplacements par coordonnées numériques et les actions
d’enregistrement/export/relecture, sans narration. Elles ne démontrent pas un
balayage continu à cadence matérielle ou une acquisition expérimentale.

The new edition uses six genuinely recalculated poses, direct 3D RF and its
numerical SDH profile. Separate FR/EN DOCX manuals, PDFs, 13-slide decks with
notes, actual browser-operation videos, JSON cases and trainer evaluation forms
are generated. Numeric moves are scripted through visible controls, computation
is not sped up, and no experimental or industrial qualification is claimed.

Build using `capture_training_3d.py`, `build_training_release.py`,
`record_training_operations.py`, `build_trainer_evaluation.py`, then
`finalize_training_release.py` in `communication/`. The recording scripts need
the local hosted app at port 8510. Sources and quality checks accompany the ZIP.
No private user dossier or third-party book archive is included.

---

## Ancienne édition scalaire conservée / Preserved older scalar edition

# Package de présentation / Presentation package

Édition de préparation FR/EN du 12 décembre 2026. Le geste et les écrans opérateur
précèdent les explications techniques. Les médias actuels montrent le RF direct
scalaire. Ils doivent être refaits après vérification du raccordement acoustique
complet ; cette génération n'annonce pas un modèle complet ou une qualification.

Bilingual preparation edition, 12 December 2026. Probe motion and familiar
operator displays precede technical explanation. Current media show direct
scalar RF and must be recaptured after full acoustic coupling is verified.

## Production des supports / Build

Les fichiers finaux sont créés dans :
`/workspace/exports/BYTE_NDT_TWIN_PACKAGE_FR_EN_2026-12-12/`.
Ce chemin et la date sont des paramètres explicites à adapter pour une nouvelle
édition. Conserver les sources de contenu et notes communes dans `content.py`.

The output path/date are explicit release settings. Shared content and speaker
notes live in `content.py`; update them together for a new edition.

Dépendances de génération seulement / build-only dependencies:
`playwright`, Chromium, ffmpeg/ffprobe (H.264), `python-pptx`, `reportlab`,
`python-docx`, Pillow, NumPy, Matplotlib, `pypdf`.
Ne pas les ajouter aux dépendances de production de l'application.
Do not add these to the production app requirements.

1. `python communication/capture_demo.py FR`
2. `python communication/capture_demo.py EN`
3. `python communication/record_demo.py FR` puis / then `EN`
4. `python communication/graphics.py FR` puis / then `EN`
5. `python communication/build_package.py`
6. Servir le répertoire de sortie sur 127.0.0.1:8139 pour les contrôles navigateur.
   Serve the output directory on localhost:8139 for browser checks.
7. `python communication/check_package_browser.py`
8. `python communication/build_package.py` (inclut les captures du guide / includes guide screenshots)
9. `python communication/workshop.py`
10. `python communication/build_video.py`
11. `python communication/finalize_package.py`

La capture vidéo utilise `/usr/bin/ffmpeg` via un chemin Playwright local au
workspace ; adapter `PLAYWRIGHT_BROWSERS_PATH` si nécessaire. Les mouvements de
sonde sont pilotés par l'API du twin et les réponses sont réellement calculées.
La disposition de capture est simplifiée pour rendre le signal lisible.
Les vidéos sont sans narration, avec textes à l'écran et pistes de sous-titres
FR/EN, ainsi que les fichiers SRT. Ce ne sont pas des animations d'un solveur
élastique complet.

Video capture uses workspace-local Playwright ffmpeg configuration. Probe poses
are scripted through the twin API and RF is actually computed. A presentation
layout improves legibility. Videos have no narration, with on-screen text and
FR/EN subtitle tracks plus SRT files; they are not full-elastic-solver animations.

## Traçabilité / Provenance

`capture_demo.py` crée un nouveau cas synthétique depuis les ressources publiques
actuelles. Aucun dossier privé, capture JMP ni archive Springer n'est lu.
V1/CAD/TCG et transfert sont des exercices numériques, non des mesures appareil.
Le ZIP contient un cas à six RF, un rapport exemple, une page autonome avec guide,
PDF et DOCX, PowerPoint modifiable, exercices et corrigé, vidéos, notes et sources.

A fresh synthetic case is generated from public assets. No private JMP dossier or
Springer archive is read. V1/DAC/TCG/transfer are numerical exercises, not hardware
measurements. The package includes a six-RF case, example report, offline twin
with side guide, paper PDF/DOCX, editable slides, exercises/key, videos and sources.

## Vérification / Checks

- Réouverture du cas autonome et six tableaux RF / standalone reload and six RF arrays.
- Démarrage FR/EN, palpage et guide côte à côte / bilingual scan and guide startup.
- PowerPoint relu via python-pptx, notes et limites des objets / PPTX structural readback.
- PDF relus et échantillons rendus en PNG / PDF readback and rendered-page inspection.
- MP4 H.264, durée, résolution, sous-titres et décodage / MP4 metadata and full decode.
- Liens locaux, manifestes SHA256 et archive ZIP / local links, hashes and ZIP integrity.

Aucun email ou autre message externe n'est envoyé par ces scripts.
No email or external message is sent by these scripts.
