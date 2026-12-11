# BYTE NDT — twin manuel nozzle / manual nozzle twin

Application dédiée au contrôle manuel, formation et exécution numérique. PA séparé ; moteur nozzle direct et scalaire.

## Local

```sh
pip install -r requirements.txt
streamlit run app.py
```

FR : Langue et reprise JSON se font par validation explicite du formulaire. Sauvegarder le JSON du twin avant de recharger, changer de langue ou fermer l’onglet. Les gestes de scan restent dans le navigateur. Les JSON chargés restent en mémoire de session : le code ne les écrit ni sur disque ni dans Git. Examiner séparément les garanties de l’hébergeur.

EN: Language and JSON recovery require explicit form submission. Save twin JSON before reload, language change or closing. Scan interactions stay in the browser. Uploaded JSON stays in session memory; app code does not write it to disk or Git. Assess hosting-provider guarantees separately.

## Streamlit Community Cloud

Repository: `jmpuybouffat/BYTE-NDT-TWIN-MANUEL-NOZZLE`.
Branch: `main`.
Main file: `app.py`.

Create a separate app. Existing nozzle and PA applications are not changed. Downloading this package does not deploy a live service. Final cloud creation requires the account owner's deployment session.

## Access / accès

An optional shared password gate is available. Set `manual_access_password` in Streamlit Secrets (never in Git or a shared report). Without that secret, the app is an unauthenticated review instance. This shared password is not per-user authorization or industrial dossier isolation. Use authenticated private hosting and an appropriate data policy before confidential industrial use. Instructor is a teaching display, not authentication. Keep real exports out of public repositories. No headset integration or physical registration is verified by this wrapper.

## Choix direct et aide / Direct language and help

Français / English se choisit directement dans la barre du twin. L’examen, le profil, les points et les champs en cours sont conservés dans le navigateur pendant le changement. Mode d’emploi / User guide ouvre le manuel à côté du twin. Le formulaire de reprise JSON reste réservé au chargement d’un dossier. Sauvegarder le JSON avant de fermer ou recharger la page.

Choose Français / English directly in the twin toolbar. Examination, profile, recorded points and in-progress fields are retained in the browser during the switch. User guide opens alongside the twin. The JSON form is only for loading a dossier. Save JSON before closing or reloading the page.

## Guide côte à côte / Side-by-side guide

Le bouton Afficher le manuel à côté est présent dans la barre des langues et dans la navigation des étapes. Les liens Français/English du manuel déplacent uniquement son propre défilement ; ils ne rouvrent pas Streamlit dans le cadre.

Show guide alongside is available in both the language toolbar and stage navigation. The guide language links scroll only the guide document; they never reopen Streamlit inside its viewer.
