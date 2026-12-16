# V1 avec sabot — version de recherche / Wedge-coupled V1 research version

## Utilisation

1. Sauvegarder le dossier JSON courant.
2. Ouvrir **4 · Sonde / V1**, puis cliquer **ACTIVER LE V1 ÉLASTIQUE AVEC SABOT**. Ce bouton active les deux options nécessaires sans quitter le dossier.
3. Le panneau élastique apparaît. Le nouveau panneau remplace visuellement l'atelier scalaire tant que cette option est active.
4. Choisir R100, SDH Ø1,5 ou Ø50 PMMA, définir la position du repère avant et l'ouverture mécanique, puis **Calculer le RF V1 élastique**.
5. Observer RF signé, enveloppe et contributions. P dans les données signifie L ; les choix affichés sont LL, LT, TL, TT. Pour le SDH seules LL et TT sont calculées ; LT/TL sont indisponibles, jamais assimilées à zéro.
6. **Conserver ce RF V1**, puis **Sauvegarder JSON**. Les captures sont dans `elastic_v1_readings`, indépendamment des points de palpage et du profil SDH existant.

La fréquence et l'angle nominal T proviennent de la sonde active. Les propriétés acier/sabot et la hauteur de source sont celles du moteur 3D. L'ouverture V1 est un ensemble cohérent de forces internes, de force totale 1 N ; ce n'est pas le piston piézoélectrique mesuré d'une sonde commerciale. Le repère mécanique de 8 mm est une valeur de modèle explicite. Aucun retard d'horloge pédagogique n'est ajouté au RF : les temps proviennent des trajets de Fermat dans le sabot et l'acier.

**Ce raccordement fournit le champ direct et les RF des réflecteurs. Il ne remplace pas encore le circuit de vérifications distance/angle et de rattachement automatique au profil SDH.** Les captures élastiques ne sont jamais présentées comme des vérifications V1 scalaires ni injectées dans leur ajustement. L'atelier scalaire reste accessible en désactivant l'option V1 élastique.

## Modèle physique et limites

- Acier et sabot : solides élastiques homogènes isotropes, contact local parfaitement lié. Source longitudinale radiative dans le sabot ; transmission P/SV dans l'acier.
- R100 : intégrale de surface de Kirchhoff élastique, normale extérieure et condition de traction libre. Conversion P/SV/SH traitée dans le plan tangent local.
- Ø50 PMMA : même intégrale avec conditions locales de continuité déplacement/traction acier-PMMA. Valeurs d'exemple déclarées : 1180 kg/m³, CL 2730 m/s, CT 1350 m/s. Les faces d'extrémité de l'insert ne sont pas incluses.
- SDH Ø1,5 : solution modale élastique exacte du cylindre infini, dans les canaux même mode PP/TT, avec illumination axiale intégrée sur 25 mm. Section supposée uniformément illuminée et correction d'obliquité locale absente ; conversions bistatiques et extrémités absentes.
- Réception par réciprocité avec la même ouverture. La forme de Kirchhoff locale est explicitement symétrisée entre émission et réception. Cela n'en fait pas la solution exacte du bloc entier.
- RF issu de l'intégration fréquentielle du transfert complexe ; enveloppe = module du signal analytique. Aucune enveloppe gaussienne ajustée ne remplace le RF.
- Carte de champ : norme du déplacement complexe P+T cohérent à la fréquence centrale, référence fixe 1 pm sous 1 N. Ce champ direct n'inclut pas les ondes diffusées du bloc.
- Pas de multiples du bloc, diffraction d'arêtes, ondes rampantes, film couplant, absorption, grains ou électronique. Pas de tolérances normatives ni qualification instrument automatique.

## Vérifications numériques

`test_v1_elastic.py` : propagation comparée au propagateur de Fermat existant, coefficients P/SV/SH confrontés au solveur indépendant d'interface, bilan énergétique, traction libre nulle, interface entre solides identiques sans diffusion, invariance au partage de source, somme cohérente RF/enveloppe et rejet des entrées invalides.

`tools/check_v1_elastic_ui.py` : demande explicite, résultat physique réel de petite quadrature, affichage, garde contre capture d'une ancienne pose, conservation des captures et du profil de palpage, changement FR/EN et reprise JSON.

`tools/check_v1_streamlit.py` : chemin serveur réel Streamlit → file du composant → calcul Python → réponse navigateur, sur le serveur local 8520.

`validation/V1_NUMERICAL_CHECKS.json` : pour les trois cas 45°/4 MHz étudiés, passage de 257 à 513 fréquences : écart relatif L2 du RF < 0,04 %. Le traitement exact des fréquences par lots conserve le RF à environ 9e-15 près. Ces contrôles ne valident pas la quadrature spatiale pour toutes les poses.

Les essais de raffinement spatial sont conservés dans `validation/V1_SPATIAL_SAMPLES.json`. Ils portent sur trois fréquences et quelques poses. Ils ne constituent pas une convergence globale sur toute la bande ni une comparaison expérimentale. La surface PMMA demande une quadrature plus fine que R100 ; ses calculs restent sensiblement plus longs.

L'empreinte du moteur de palpage reste strictement inchangée : `7006064b521cb8155de1cba8a9a7cc21ee3c6a992d69b211d2a1213ae6f0aabc`. Le V1 dispose de son propre identifiant de code ; un changement de ce code impose un redémarrage du serveur avant nouveau calcul.

## English

Opt-in research workbench: enable 3D wedge RF and **V1: elastic wedge RF — research**, then open **4 · Probe / V1**. Select reflector and position, compute, inspect signed RF/envelope and available modal contributions, save the V1 RF, and export the examination JSON.

The engine uses a radiative elastic wedge Green and reciprocal local elastic Kirchhoff integration for R100/PMMA. SDH uses the exact infinite-cylinder same-mode solution with factorized finite axial illumination. Missing converted SDH channels are explicitly unavailable. No fitted display envelope substitutes for a received broadband calculation.

This is a numerical research model, not an experimentally qualified commercial probe or a full-wave model of the complete V1 block. No block multiple scattering, end diffraction, electronics or physical coupling film is included. V1 captures are archived separately; the existing scan calibration is not replaced. Automatic distance/angle verification and attachment to the scanning profile are not yet connected to this new workbench.
