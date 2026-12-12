# Manuel nozzle — version de démonstration 3D / 3D demonstration version

## Français

Dans l’application, ouvrir **Moteur 3D avec sabot — validation**, puis activer **Activer le RF 3D avec sabot**. À l’étape **7 · Palpage**, déplacer la sonde à gauche ; le RF bleu et son enveloppe orange apparaissent à droite après calcul. Attendre **Enregistrable** avant d’enregistrer. L’étape **8 · Relecture / rapport** relit le RF enregistré sans le recalculer.

Le bouton **JSON de démonstration** fournit quatre captures synthétiques calculées pour une fissure plane 6 × 3 mm à 4 MHz. Charger ce fichier dans **Reprendre un dossier JSON** puis ouvrir l’étape 8 pour une lecture immédiate. Les échantillons RF sont conservés dans le JSON. Le HTML autonome relit ces captures ; un nouveau calcul 3D nécessite le serveur de l’application.

Le modèle utilise une source mécanique effective dans un sabot d’exemple, un contact parfaitement lié, une transmission par rayons et une fissure finie 3D dans un acier homogène. Les contributions P/P, P/T, T/P et T/T sont cohérentes. Les propriétés du sabot sont des hypothèses affichées, pas une identification certifiée de la sonde MWB. Les retours de paroi, le couplant, l’électronique et l’étalonnage instrument ne sont pas inclus. Le mode scalaire historique reste distinct.

Ce livrable constitue une démonstration de recherche vérifiée analytiquement et numériquement, sans qualification industrielle ni comparaison expérimentale indépendante. Sur l’environnement Cloud de développement, les contrôles du mode direct ont mesuré environ 4–9 s du geste à l’affichage avec opérateurs numériques déjà préparés. Le premier calcul peut nécessiter plusieurs minutes. La fluidité continue reste à améliorer ; la latence dépend aussi du code, du cache, du serveur et des communications.

## English

Open **3D wedge engine — validation** and enable **Enable wedge-coupled 3D RF**. In **7 · Scanning**, move the probe on the left; computed blue RF and orange envelope appear on the right. Wait for **Recordable** before recording. **8 · Review / report** replays saved RF without recomputing it.

The **Demo JSON** download contains four synthetic 3D RF records for a 6 × 3 mm planar crack at 4 MHz. Load it through **Resume an examination JSON**, then open step 8 for immediate review. RF samples are retained in the JSON. Standalone HTML can replay the archive; new 3D calculations require the application server.

Scope: effective mechanical source in an example wedge, perfectly bonded contact, ray transmission and a finite 3D crack in homogeneous steel. P/P, P/T, T/P and T/T contributions are coherent. Wedge properties are declared assumptions, not certified MWB probe data. Wall returns, couplant, electronics and instrument calibration are excluded. The legacy scalar mode remains separate.

This is an analytically and numerically checked research demonstration, without industrial qualification or independent experimental comparison. Development Cloud checks of the direct mode measured approximately 4–9 s from gesture to display with prepared numerical operators. Cold preparation can take several minutes. Continuous interaction still requires optimisation; latency depends on code, cache, server and communication as well as hardware.


## Extension avec réflexion intérieure / Inner reflection extension

L’option **Inclure les trajets réfléchis sur la paroi intérieure (validation)**
ajoute une réflexion par trajet entre sonde et indication, sur le cylindre
principal. Choisir Total, DD, DR, RD ou RR pour examiner les contributions avec
la même échelle physique en pm. Les enveloppes ne s’additionnent pas : le total
provient des amplitudes complexes cohérentes. Le RF de chaque famille reste
conservé dans les captures et le JSON ; la relecture permet de choisir une autre
échelle d’affichage sans modifier ces valeurs. Un dossier contenant des points
s’ouvre directement sur la relecture.

Le **JSON avec réflexions — indication 1 × 0,75 mm** contient quatre captures
synthétiques à 4 MHz, immédiatement lisibles à l’étape 8. Son cas diffère du JSON
direct de 6 × 3 mm ; pour isoler l’effet des réflexions, comparer DD et Total
**dans le même dossier avec réflexions**. La première préparation hors ligne sur
le petit cas a demandé environ 4,5 minutes ; les essais navigateur avec cache
préparé ont mesuré environ 10 s du geste à l’affichage. Une grande indication
peut demander plusieurs dizaines de minutes de préparation. Ce mode reste lent.
Il exclut l’écho de fond seul, la jonction du piquage et l’interaction répétée
entre fissure et parois. Le contrôle 6 × 3 mm avec réflexion est effectué à
4 MHz, pas encore sur tout le spectre.

**Include inner-wall reflected paths (validation)** adds one main-cylinder inner
reflection per probe–flaw leg. Total/DD/DR/RD/RR and their saved RF arrays can be
reviewed at fixed physical display scales without altering the calculation.
The reflected-path demo JSON contains four synthetic 1 × 0.75 mm flaw captures
at 4 MHz. Compare DD with Total within this dossier to isolate reflected paths;
the separate direct demo uses a different, 6 × 3 mm flaw. Saved records open in
review immediately. Warm browser latency is approximately 10 s; cold small-case
preparation took about 4.5 minutes. Large flaws can require tens of minutes.
This remains a slow validation mode, excluding the bare backwall echo, branch
junction and repeated crack–wall interaction. The full-size reflected check is
at 4 MHz only, not over the entire band.


La comparaison des variantes utilise maintenant le moteur RF 3D quand ce mode
est actif : référence figée, modification d'un seul paramètre, retour à la
référence. La pose, le matériau, la sonde, la porte et la configuration doivent
rester compatibles. Le contrôle navigateur du trajet direct vérifie la longueur
et les trois rotations, le retour exact au RF de référence et la conservation
des points précédents. Cela ne constitue pas un étalonnage instrument.
Le B-scan 3D de relecture utilise les enveloppes effectivement sauvegardées,
à échelle mécanique fixe et par ordre des points, sans preuve de couverture.

Variant comparison now uses the 3D RF engine when active: freeze a reference,
change one parameter and restore the reference. Pose, material, probe, gate and
configuration must remain compatible. The direct-path browser check covers
length, three rotations, exact RF restoration and unchanged previous records.
This does not constitute instrument calibration. The 3D review B-scan uses the actual saved envelopes
at a fixed mechanical scale, in record order, without a coverage claim.

Le journal conserve les événements et les versions complètes des profils.
L'affichage distingue le profil enregistré du profil effectivement appliqué.
Les profils d'étalonnage scalaires ne sont pas appliqués au RF mécanique 3D.
Le calcul des références d'étalonnage par le moteur élastique reste à raccorder.

The journal preserves events and complete profile versions. The display
distinguishes a saved profile from an applied profile. Scalar calibration
profiles are not applied to mechanical 3D RF. Elastic calibration-reference
calculation remains to be connected.


Le rapport d’examen HTML exporte désormais les RF 3D enregistrés, le modèle et
le contexte de chaque point (géométrie, indication, matériau et vitesses). Il
n’effectue aucun nouveau calcul. La version du code chargée en mémoire est
contrôlée avant une nouvelle réponse RF ; si le serveur garde une ancienne
version après une mise à jour, son redémarrage est nécessaire. Les anciennes
captures restent lisibles.

The examination HTML report includes the saved 3D RF and each point’s own
model, material velocities and geometry. No new acoustic calculation is made.
The loaded engine revision is checked before computing: a server retaining old
code after an update must be restarted. Saved records remain readable.


L’export HTML inclut les A-scans signés du total et, si elle est sélectionnée,
de la famille de trajets relue, avec leurs échelles explicites en pm. Les
courbes sont des images des données sauvegardées ; les valeurs complètes
restent dans le JSON. Les légendes et le rapport identifient le mode RF 3D.

HTML export includes signed total RF and the selected reviewed path family,
with explicit pm scales. Plots are images of saved data; full values remain in
the JSON. Labels and reports identify the 3D RF model.


## Commandes de contrôleur / Controller commands

L’adaptateur JavaScript fonctionne dans la même page, y compris si la vue de
palpage est masquée. `setPose` attend le RF courant ; `streamPose` renvoie un
état d’attente et conserve la dernière pose demandée. `getRF()` renvoie une copie
du RF courant ou refuse une réponse périmée. `record()` attend une réponse
courante avant de l’enregistrer. L’événement `bytendt:manual-vr-state` identifie
le mode 3D et n’annonce pas une réponse scalaire comme prête pour le 3D.

```javascript
const api = BYTE_NDT.manualExam;
await api.setPose({azimuth_deg: -50, z_mm: -100, heading_deg: 0});
const rf = api.getRF(); // time_us en µs ; rf_displacement_m en mètres
api.setRFDisplayRangePm(5); // affichage seulement, sans gain acoustique
await api.record();
```

Ces commandes et leur conservation des données sont testées dans le navigateur.
Le transport distant, le casque et la précision du suivi RV ne sont pas testés.
La cadence reste celle du calcul physique mesuré, pas celle d’un rendu RV.

The same-page JavaScript adapter supports hidden scan views. `setPose` waits for
the current RF; `streamPose` queues the latest pose and reports pending status.
`getRF()` returns a defensive copy or rejects stale data. `record()` waits for
current RF. 3D state events do not expose scalar events as physical RF. Use
`setRFDisplayRangePm` for the mechanical display, not the legacy percent scale.
No remote transport, headset or VR tracking accuracy has been tested.

### Loi de gain élastique / Elastic gain law

`acoustics/elastic_calibration.py` fournit une loi numérique séparée du RF brut :
interpolation en dB selon un parcours modèle explicitement fourni, transfert
signé et masque des échantillons hors domaine (aucune extrapolation). Les
références exigent un contexte sonde/matériaux/spectre/normalisation/famille de
trajet identique et une révision du solveur. La réponse corrigée reste en mètres,
sans conversion artificielle en pourcentage de hauteur d'écran. Les tests de
cette loi utilisent des références analytiques de test, pas des captures SDH
nouvellement calculées. Ce module n'est pas encore branché au poste opérateur :
les réponses élastiques des réflecteurs d'étalonnage restent à raccorder.

The module provides a numerical gain law distinct from raw RF: dB interpolation
against explicitly supplied model paths, signed transfer and unsupported-sample
masking without extrapolation. References require matching probe/materials/
spectrum/normalization/path-family context and a solver revision. Corrected
outputs retain metre units, with no artificial screen-height percentage mapping.
Tests use analytic fixtures, not newly computed SDH captures. This module is not
yet connected to the operator desk; elastic calibration-reflector responses
still need to be connected. Metadata alone does not validate reference physics.

### Ouverture mécanique distribuée / Distributed mechanical aperture

Le moteur hébergé propose désormais POINT ou RECTANGULAR (ouverture de forces
internes longitudinales cohérentes), avec dimensions explicites et quadrature
3×3, 5×5 ou 9×9. La force totale reste 1 N. Chaque source possède ses propres
trajets réfractés et phases ; le calcul additionne les contributions avant la
réponse de la fissure et utilise cette même ouverture en réception. Les sources
qui traversent le contact sont refusées. Ce n'est pas un modèle de piston
piézoélectrique ni une expansion multi-gaussienne. Une étude de convergence de
l'ouverture est nécessaire pour chaque taille/bande/pose ; les quatre tests du
module vérifient normalisation, géométrie, limite ponctuelle, directivité de
Fraunhofer et superposition cohérente au travers du sabot. Ils ne constituent
pas une validation complète des nouvelles captures RF distribuées. Le choix
POINT conserve le comportement précédent. Les anciens JSON sans choix
explicite sont repris en POINT. La nouvelle source n'achève pas le raccordement
des réflecteurs d'étalonnage ni la qualification de l'application.

The hosted engine now offers POINT or RECTANGULAR coherent longitudinal
internal-force apertures, explicit dimensions and 3×3, 5×5 or 9×9 quadrature.
Total force stays 1 N. Every source has independent refracted paths and phases;
contributions are summed before crack response, using the same receive aperture.
Sources crossing the contact are rejected. This is neither a piezoelectric
piston nor a multi-Gaussian expansion. Aperture convergence must be established
for each size/band/pose. Module tests check normalization, geometry, point limit,
analytic Fraunhofer directivity and coherent wedge-field superposition; they
are not complete validation of distributed-aperture RF captures. Old JSON files
without explicit aperture selection restore POINT. Calibration-reflector
connection and application qualification remain incomplete.

### Vérification indépendante du noyau SDH proposé / Independent proposed SDH kernel check

`CAVITY_KIRCHHOFF_CHECK.json` compare la représentation intégrale de Kirchhoff
locale à la solution élastique par ondes cylindriques d'une cavité infinie Ø3 mm.
À 4 MHz, l'écart SV est +1,677 dB et +18,577° (erreur complexe relative 0,4144),
alors que doubler les points de circonférence de 1024 à 2048 change la réponse
d'environ 4,51e-6. Cet écart relève du modèle local, pas de la quadrature.
À 5 MHz : -0,850 dB et -6,474°. Ce noyau n'est donc pas raccordé à l'étalonnage
opérateur. Ces résultats ne sont pas un essai du nozzle complet ni une mesure.

The local Kirchhoff boundary integral is independently compared with the elastic
partial-wave solution of an infinite Ø3 mm cylindrical cavity. At 4 MHz, SV
backscatter differs by +1.677 dB and +18.577 degrees (relative complex error
0.4144), while doubling circumference nodes from 1024 to 2048 changes the result
by about 4.51e-6. This is model error, not quadrature error. At 5 MHz: -0.850 dB
and -6.474 degrees. This proposed kernel is NOT connected to operator calibration.
These are numerical reference checks, not complete nozzle tests or measurements.
