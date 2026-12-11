# Twin manuel nozzle — essais avec Fabien / VR integration tests

## Statut / Status

Version d'essai : formation au geste et étude numérique en trajet direct
scalaire. Le signal large bande, sa relecture, les captures SDH compatibles,
la CAD/TCG et les variations d'indication ont des tests numériques et fonctionnels.
Ce statut ne constitue pas une validation physique indépendante du nozzle.
Les réflexions et conversions L/T ne contribuent pas encore à son A-scan.

Test version for probe-motion training and scalar direct-path numerical study.
Broadband signals, archived review, compatible SDH references, DAC/TCG and flaw
variations have numerical and functional checks. This is not independent physical
validation. Wall reflections and L/T conversions do not yet contribute to the
nozzle A-scan.

## Parcours de démonstration / Demonstration route

1. Ouvrir https://byte-ndt-twin-manuel-nozzle.streamlit.app/ et **Charger mon JSON**.
   Le dossier enregistré ouvre directement sa relecture, sans nouvelle page HTML.
2. À l'étape 8, choisir un point, **RF signé**, **RF redressé** ou **Enveloppe** ;
   choisir le zoom écho et l'échelle. Les données restent celles de la capture.
3. Cliquer **Comparer au maximum des points enregistrés** : maximum parmi ces
   points compatibles, pas un maximum global démontré sur toute la surface.
   La sonde reprend la pose, le gain et la porte du point ; une référence est figée.
4. À l'étape 3, modifier un seul paramètre puis appliquer. Superposition des
   A-scans : gris référence, orange variante, une même échelle pour les deux.
5. Restaurer la référence entre les essais : longueur, orientation de normale,
   inclinaison de normale, rotation dans le plan. Ces trois angles suivent la
   convention cylindrique du modèle ; ce ne sont pas trois rotations XYZ fixes.
6. Sauvegarder le JSON et le rapport. Conserver le dossier témoin original.

Open the app and **Load my JSON**. Review points with signed/rectified RF or
envelope. **Compare at recorded-point maximum** restores a compatible saved pose,
gain and gate, then freezes a reference. Change one flaw parameter at a time in
step 3, apply, compare grey/orange waveforms on a common scale, and restore the
reference between tests. Save the JSON and report; keep the original dossier.

## Travail demandé à Fabien / Fabien's tasks

- Reproduire le nozzle, la sonde et les repères sans modifier le modèle acoustique.
- Recaler le suivi du contrôleur sur le point d'entrée acoustique de la sonde.
  Les unités sont le mm ; l'axe du tube est Z ; Az 0° est +X, positif vers +Y ;
  orientation de surface 0° vers +Z. Un décalage contrôleur/sonde doit être mesuré.
- Transformer la pose suivie en azimut, Z et orientation de surface. L'API actuelle
  suppose la sonde en contact et ne modélise pas un couplage réel ou le décollement.
  Définir explicitement l'état hors contact dans l'expérience RV.
- Tester déplacement et rotation, limites et obstacles, retour du signal et
  sélection/enregistrement d'un point. Un aperçu ne doit pas être enregistré.
- Mesurer la latence et la cadence sur le matériel cible. Le premier retour
  numérique est un aperçu ; le calcul affiné nécessite un délai supplémentaire.
  Les essais Chromium locaux ne garantissent pas une cadence sur casque.
- Relire les mêmes points, comparer leurs données au JSON témoin, vérifier le
  changement FR/EN et l'export. Retourner logiciel/casque utilisés, mesures de
  latence, captures d'écran et problèmes reproductibles.

Reproduce the scene and register controller tracking to the acoustic entry point.
Convert tracked motion to azimuth/Z/surface heading. Define out-of-contact states
explicitly: physical coupling/lift-off is not modeled. Test movement, rotation,
limits, signal response, point recording, replay, language switching and export.
Measure latency and frame rate on the target hardware; report software/headset,
measurements, screenshots and reproducible issues. Do not equate VR usability
with acoustic validation.

## API et limites d'intégration / API and integration limits

Les fonctions sont dans le contexte JavaScript de la page HTML autonome ou de
l'iframe du twin, pas dans une API HTTP Streamlit. Le transport vers un moteur RV
séparé et le suivi matériel sont à développer et tester avec Fabien.

```js
// Flux non bloquant de poses déjà recalées sur le nozzle :
const result = BYTE_NDT.manualExam.streamPose({
  azimuth_deg: -50, z_mm: -98, heading_deg: 0
});
// accepted : validation géométrique de la commande, pas fin du calcul.
const state = BYTE_NDT.manualExam.getState();
// preview/pending : le résultat affiné n'est pas encore disponible.
const savedPoint = await BYTE_NDT.manualExam.record();
```

`setPose()` conserve son comportement séquentiel avec attente du calcul. Ne pas
mélanger une commande séquentielle active et un flux de poses. L'interface actuelle
ne fournit pas de passerelle réseau, de session WebXR ni de pilote de casque.

These functions run inside the standalone HTML/twin iframe JavaScript context,
not as a Streamlit HTTP API. A separate VR engine needs a tested transport and
tracking bridge. `setPose()` remains sequential and awaits calculation;
`streamPose()` is nonblocking. Recording waits for refined results. No headset
driver, network bridge or WebXR session is provided.

## Avant une présentation comme modèle acoustique complet

Raccorder les trajets réfléchis, les polarisations et conversions L/T jusqu'à la
réception, puis vérifier leur cohérence et les comparer à des références
indépendantes. Le sabot et la jonction nécessitent également un périmètre défini.
D'ici là, présenter le périmètre direct effectivement démontré.

Before claiming a complete acoustic model, connect reflected paths, polarizations
and L/T conversions through reception, and check against independent references.
Wedge and junction physics also require a defined scope. Until then, demonstrate
the implemented direct-path scope.
