# RF direct R01 — raccordement au palpage / Connection to scanning

## Français

Le moteur large bande est maintenant appelé dans le worker acoustique du twin,
à partir de la pose courante, de l'ouverture MWB, du matériau et des surfaces
actives des indications. Le graphe RF signé et son enveloppe sont visibles dans
l'étape **7 · Palpage**, avec la sonde. Le graphe se vide lors d'un changement de
pose jusqu'à réception d'un résultat correspondant à cette pose. Les réponses
obsolètes sont écartées. Les phases des indications sont sommées de manière
cohérente pour l'affichage, sans renormalisation d'amplitude à chaque pose.

Pendant le geste, une quadrature réduite donne un aperçu numérique explicitement
non enregistrable. Après 180 ms sans nouvelle pose, la quadrature plus fine est
calculée. Le champ monochromatique à la fréquence centrale est ensuite complété ;
il n'est pas présenté comme un volume large bande ou élastique.

Un point conserve les échantillons RF, la composante en quadrature, l'enveloppe,
le spectre complexe pondéré, les paramètres d'excitation et l'identité du modèle.
Relecture, JSON, rapport HTML et changement FR/EN conservent ces réponses.
Les anciens points sans signal RF gardent leur représentation historique :
aucun RF manquant n'est inventé.

### Calcul réellement raccordé

Milieu scalaire homogène équivalent, ouverture effective à l'entrée dans le
solide, diffusion unique de Kirchhoff sur une surface finie, émission/réception
monostatique. À chaque fréquence f, l'intégrale sur l'ouverture et la surface
conserve exp(i k r). Le signal analytique est obtenu par somme fréquentielle
avec exp(−i 2π f t). Sa partie réelle est le RF, son module l'enveloppe.
L'excitation déclarée a une largeur à mi-hauteur en amplitude de 50 % de f0.
Sa valeur de crête analytique est normalisée à 1 ; la référence fixe 0,05 est
conservée. Ce sont des unités du modèle, pas des volts ou une pression absolue.
Le temps du pic d'enveloppe est distingué du temps géométrique du centre.

**Ce raccordement n'est pas le modèle acoustique complet du nozzle.** Les
réflexions de la paroi et conversions L/T du module élastique ne participent pas
encore à ce signal ; le sabot et la diffusion élastique de la jonction sont
également absents. Aucune validation indépendante sur pièce n'est disponible.

### Références et compatibilité

Une CAD/TCG monochromatique existante ne devient pas automatiquement une
référence large bande. Les valeurs brutes sont conservées et la correction
renvoie `BROADBAND_REFERENCE_REQUIRED`. À l'étape 5, sélectionner chaque SDH,
rechercher sa réponse, puis utiliser « Capturer le RF large bande du SDH sélectionné ».
La capture utilise le même noyau spectral que le nozzle. Conserver un gain commun,
une réponse non saturée et la même géométrie de bloc pour 2 à 5 profondeurs.
Construire ensuite la CAD/TCG, rattacher les vérifications V1 et documenter le
transfert. Les références monochromatiques et large bande ne sont pas mélangées. L'ancien mode reste disponible pour reprendre les dossiers
étalonnés auparavant. Les comparaisons de variantes exigent le même mode de calcul.
Une reprise JSON ancienne conserve ce mode ; un nouvel examen démarre en RF direct.

### Fabien : mouvement suivi

Dans le contexte JavaScript du twin :

```js
// Sans attendre le calcul affiné à chaque position :
const result = BYTE_NDT.manualExam.streamPose({
  azimuth_deg: -50, z_mm: -103, heading_deg: 0
});
// result.accepted signale l'acceptation géométrique, pas la fin du calcul.
const state = BYTE_NDT.manualExam.getState();
// state.preview : aperçu ; state.pending : résultat affiné non disponible.
// Ne pas enregistrer un aperçu. record() attend le résultat affiné.
const point = await BYTE_NDT.manualExam.record();
```

`setPose()` conserve son comportement séquentiel avec attente du calcul. Ne pas
mélanger une commande séquentielle active et un flux de poses. `streamPose()`
retourne `SEQUENTIAL_COMMAND_ACTIVE` dans ce cas. L'interface attend des
coordonnées déjà recalées sur le nozzle ; aucun transport WebXR/réseau ni suivi
matériel n'est fourni. Le casque et la fréquence de mise à jour restent à tester.

### Vérifications reproductibles

- `node engine/test_broadband_scattering.js` : temps, RF signé, convergence,
  interférences destructives, anciennes enveloppes.
- `python test_connected_broadband.py` : pose → signal → point → rapport → FR/EN.
- `python test_motion_preview.py` : flux de poses, interdiction d'enregistrer un
  aperçu, variation d'indication et restauration exacte, mesures de latence.
- `python test_broadband_calibration.py` : captures RF SDH réelles du modèle → CAD/TCG
  compatible → transfert → scan corrigé → point archivé.
- `python test_front_calibration.py` : ancienne chaîne V1/CAD/transfert conservée,
  rejet explicite de la CAD monochromatique pour le RF large bande.

Les délais mesurés dans Chromium local dépendent de la machine, des indications,
du maillage et des calculs concurrents ; ils ne constituent pas une garantie RV.
Le test de convergence ne constitue pas une validation physique.

## English

The operator worker now computes a coherent direct broadband scalar response
from the current probe pose and finite reflector surfaces. Step 7 displays signed
RF and its analytic envelope. Reduced-quadrature motion previews cannot be
recorded. Refined computation follows after settling. Stale results are rejected.
Saved points, JSON, HTML reports, replay and language switching retain the actual
waveform and spectrum. Legacy records without RF remain legacy records.

This is an effective-aperture, homogeneous scalar Kirchhoff single-scattering
model with a declared Gaussian excitation. Amplitudes are relative model units.
It is **not the complete elastic nozzle model**: wall-reflected paths, L/T
conversions, wedge and junction elastic scattering are not part of this signal.
Existing monochromatic DAC references are explicitly rejected for broadband
correction. Step 5 provides selected-hole broadband SDH capture using the same
spectral kernel. Matching readings build a separate DAC/TCG reference; geometry,
probe, common gain and transfer requirements remain enforced.

For tracked-pose input use synchronous `BYTE_NDT.manualExam.streamPose(pose)`;
acceptance concerns geometry, not acoustic completion. Poll `getState()` for
`preview`/`pending`. `record()` waits for refined results. Existing `setPose()`
remains sequential. No headset, tracking registration or network transport is
implemented or validated. Browser timing is machine-dependent.

Les noyaux autonomes se synchronisent dans les deux HTML livrés par `python engine/sync_modules.py`. Le code d’intégration opérateur est maintenu dans ces HTML. / Standalone kernels are synchronized into both delivered assets with this command; operator integration code is maintained in the HTML assets.

## Correction d'affichage / Display fix

Une session Streamlit ouverte conservait parfois un ancien document moteur dans
`manual_html`. Le chargement compare désormais l'empreinte des deux moteurs avec
la version de session et réinjecte la configuration conservée dans le moteur
courant. Les dossiers déjà étalonnés ou enregistrés conservent leur mode historique.
Un cas ancien sans référence ni point démarre en RF direct. Sauvegarder le JSON
reste nécessaire avant une mise à jour pour conserver les modifications du navigateur.

Le RF brut possède sa propre échelle graphique, ±20 % par défaut, indépendante de
l'échelle CAD/TCG à 400 %. Ce réglage ne modifie aucun échantillon ni amplitude
calculée. Le panneau porte le titre « Signal brut RF — visible sans CAD/TCG ».

Open Streamlit sessions now replace stale engine code with the current assets
while retaining their JSON configuration. Calibrated/recorded cases keep their
legacy mode. Raw RF uses a separate ±20% default display scale, without changing
computed data. Export browser work before application updates.

## Relecture et variantes / Replay and variants

Le bouton visible **Charger mon JSON** reprend le dossier directement dans la
relecture. Dans l'application hébergée, le sélecteur de l'étape 1 utilise aussi
cette reprise sans télécharger une page HTML intermédiaire. Les pages autonomes
conservent leur mécanisme de reprise portable.

La relecture propose RF signé, RF redressé ou enveloppe, zoom écho/porte enregistrée
et une échelle indépendante. Le gain et les signaux sauvegardés restent immuables.
**Comparer au maximum des points enregistrés** ne recherche pas un maximum global :
il sélectionne la plus forte réponse compatible parmi ces points, reprend pose,
gain et porte, puis fige une référence. Géométrie, matériau, sonde, indications et
mode acoustique doivent correspondre. Une référence existante n'est pas écrasée.
Les variations longueur/orientation/inclinaison/rotation dans le plan s'étudient
une à une, avec retour à la référence et superposition sur une échelle commune.

The visible **Load my JSON** button resumes directly into replay. Hosted step-1
imports use the same path without an intermediate HTML download. Replay offers
signed/rectified RF or envelope, echo zoom or saved gate and independent display
scale. Recorded data and gain are unchanged. The recorded-point maximum command
selects the strongest compatible saved response, not a global maximum; it restores
pose/gain/gate and freezes a reference. Existing references are not overwritten.
Each flaw variation is compared independently on a common waveform scale.

Regression scripts accept a local six-point dossier as a command-line argument:
`python test_archived_rf.py /path/to/dossier.json`,
`python test_json_direct_resume.py /path/to/dossier.json`,
`python test_recorded_variations.py /path/to/dossier.json`.
Private dossier files and their generated outputs are not committed to this repo.
