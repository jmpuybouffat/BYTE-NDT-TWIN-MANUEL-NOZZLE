# Manuel nozzle — version de démonstration 3D / 3D demonstration version

## Français

Dans l’application, ouvrir **Moteur 3D avec sabot — validation**, puis activer **RF 3D direct avec sabot**. À l’étape **7 · Palpage**, déplacer la sonde à gauche ; le RF bleu et son enveloppe orange apparaissent à droite après calcul. Attendre **Enregistrable** avant d’enregistrer. L’étape **8 · Relecture / rapport** relit le RF enregistré sans le recalculer.

Le bouton **JSON de démonstration** fournit quatre captures synthétiques calculées pour une fissure plane 6 × 3 mm à 4 MHz. Charger ce fichier dans **Reprendre un dossier JSON** puis ouvrir l’étape 8 pour une lecture immédiate. Les échantillons RF sont conservés dans le JSON. Le HTML autonome relit ces captures ; un nouveau calcul 3D nécessite le serveur de l’application.

Le modèle utilise une source mécanique effective dans un sabot d’exemple, un contact parfaitement lié, une transmission par rayons et une fissure finie 3D dans un acier homogène. Les contributions P/P, P/T, T/P et T/T sont cohérentes. Les propriétés du sabot sont des hypothèses affichées, pas une identification certifiée de la sonde MWB. Les retours de paroi, le couplant, l’électronique et l’étalonnage instrument ne sont pas inclus. Le mode scalaire historique reste distinct.

Ce livrable constitue une démonstration de recherche vérifiée analytiquement et numériquement, sans qualification industrielle ni comparaison expérimentale indépendante. Sur l’environnement Cloud de développement, le dernier contrôle mesurait environ 4,8 s du geste à l’affichage avec opérateurs numériques déjà préparés. Le premier calcul peut nécessiter plusieurs minutes. La fluidité continue reste à améliorer ; la latence dépend aussi du code, du cache, du serveur et des communications.

## English

Open **3D wedge engine — validation** and enable **Direct 3D RF with wedge**. In **7 · Scanning**, move the probe on the left; computed blue RF and orange envelope appear on the right. Wait for **Recordable** before recording. **8 · Review / report** replays saved RF without recomputing it.

The **Demo JSON** download contains four synthetic 3D RF records for a 6 × 3 mm planar crack at 4 MHz. Load it through **Resume an examination JSON**, then open step 8 for immediate review. RF samples are retained in the JSON. Standalone HTML can replay the archive; new 3D calculations require the application server.

Scope: effective mechanical source in an example wedge, perfectly bonded contact, ray transmission and a finite 3D crack in homogeneous steel. P/P, P/T, T/P and T/T contributions are coherent. Wedge properties are declared assumptions, not certified MWB probe data. Wall returns, couplant, electronics and instrument calibration are excluded. The legacy scalar mode remains separate.

This is an analytically and numerically checked research demonstration, without industrial qualification or independent experimental comparison. The latest development Cloud check measured approximately 4.8 s from gesture to display with prepared numerical operators. Cold preparation can take several minutes. Continuous interaction still requires optimisation; latency depends on code, cache, server and communication as well as hardware.
