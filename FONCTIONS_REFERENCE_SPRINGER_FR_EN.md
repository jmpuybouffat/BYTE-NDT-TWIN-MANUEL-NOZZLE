# Réponses des indications de référence / Reference-indication responses

## Français

Périmètre retenu avec Jean-Michel : **réflexion, conversions L/T et diffraction**.
Le fond diffus de grains ou d'hétérogénéités aléatoires n'est pas ajouté.
Le mot anglais *scattering* couvre l'interaction globale avec l'indication ;
il ne désigne pas nécessairement un fond diffus.

### Ressources effectivement examinées

Compléments fournis par l'utilisateur, ISBN Springer **978-0-387-49061-8** :
archive `9780387490618_Other_Material.zip`, sous-archive `matlab functions.zip`,
groupes G_4 et G_5, ainsi que la table des matières. Les fichiers sources
Springer restent dans les pièces jointes ; ils ne sont pas redistribués ici.
Les nouvelles implémentations emploient leurs équations et conventions explicites.

| Fonction du complément | Modèle annoncé et réponse | Limite importante |
| --- | --- | --- |
| A_crack | Fissure circulaire, Kirchhoff, amplitude complexe de rétrodiffusion en mm | Retour dans le mode choisi ; pas une solution complète de fissure finie avec tous les canaux convertis et les bords |
| A_SDH | SDH, Kirchhoff, amplitude A/L sans dimension | Modèle approché, distinct du modèle élastique par séparation des variables |
| A_void | Cavité sphérique, Kirchhoff, amplitude en mm | Approximation, pas une inclusion métallique quelconque |
| A_SDH_Psep / A_SDH_Ssep | Réponse élastique du cylindre par séparation des variables, A/L | Ces fonctions retournent le canal pulse-écho sélectionné ; elles ne livrent pas à elles seules tous les canaux angulaires |
| A_void_Psep / A_void_Ssep | Réponse élastique d'une cavité sphérique, séparation des variables | Géométrie et conditions de surface idéales à respecter |
| A_unity | Amplitude fixée à 1 pour isoler les autres facteurs du modèle de mesure | Ce n'est pas un modèle physique d'indication |
| TG_PE_MM / SDH_PE_MM | Faisceau, fonction système et réponse de l'indication combinés | Respecter les hypothèses sur les variations du faisceau et les unités ; ce ne sont pas de simples coefficients de rayon |

Une réponse par séparation des variables traite les conditions aux limites
élastiques couplées. On ne doit pas lui ajouter automatiquement un terme GTD
pour un effet déjà présent. La validité d'une approximation de Kirchhoff doit,
à l'inverse, être étudiée dans les régions où les bords, l'ombre ou les faibles
longueurs d'onde changent la réponse. Les éventuels défauts diffus de matériau
constituent un autre modèle, à spécifier séparément.

### Référence désormais calculée dans cette bibliothèque

`acoustics/cavity_cylinder.py` implémente une cavité cylindrique circulaire
infinie, sans traction, sous onde plane P ou SV perpendiculaire à son axe.
Les potentiels longitudinaux/transversaux satisfont Helmholtz et sont développés
en fonctions de Bessel régulières et de Hankel sortantes. Pour chaque ordre n,
un système de traction 2×2 détermine les deux amplitudes sortantes.

C'est une solution des équations élastiques pour **cette géométrie idéale**, avec
une série tronquée numériquement. Le diagramme angulaire donne séparément P et
SV ; la réponse pulse-écho dans le même mode est également fournie en A/L,
sans dimension. Ce résultat n'est pas le signal d'un SDH fini sous une sonde
réelle et ne remplace pas la CAD actuelle du nozzle.

Contrôles : traction libre vérifiée par différences finies cartésiennes du
champ total, unitarité énergétique de la matrice cylindrique, convergence de
la série, symétries de conversion et invariance d'échelle à ka constant.

Point pédagogique : pour cette cavité idéale, le canal converti s'annule
exactement en rétrodiffusion à 180° par symétrie, alors que le couplage P/SV
est présent dans le calcul et que les amplitudes converties hors axe sont
non nulles. L'absence d'un écho converti séparé ne suffit donc pas à conclure
à l'absence de conversion.

Dans l'application : **Recherche acoustique → Référence SDH élastique**.
Les figures sont des résultats précalculés reproductibles, pas un calcul
raccordé à la pose de la sonde opérateur.

### Autre contrôle mathématique conservé séparément

`elastic_green.py` et `born_density_port.py` fournissent un contrôle de chaîne
réception : tenseur de Green direct, termes réfléchis géométriques asymptotiques,
petite inclusion de contraste de masse volumique faible, source mécanique
équivalente et réception réciproque. Le transfert est bilinéaire complexe,
pas un carré de module. Ce cas Born n'est **ni un modèle du manque de fusion,
ni un fond diffus de grains** et n'est pas utilisé pour le signal opérateur.

### Raccordement encore nécessaire pour le nozzle

1. Choisir la loi de réponse correspondant à chaque indication et à son domaine.
2. Coupler le faisceau incident, les réflexions et les polarisations à cette réponse.
3. Calculer le retour et la réception sur l'ouverture, avec phases et unités cohérentes.
4. Synthétiser le RF sans double comptage et vérifier les limites analytiques.

Les tests sur ces références sont une vérification mathématique et numérique,
pas une validation indépendante de tous les examens d'un nozzle industriel.

## English

The agreed effects are **reflection, L/T conversion and diffraction**. No random
grain/material diffuse background is added. In the supplied Springer resources
(ISBN 978-0-387-49061-8), *scattering amplitude* denotes the flaw interaction,
not necessarily diffuse background.

The reviewed G_4 functions distinguish Kirchhoff crack/SDH/void approximations
from elastic separation-of-variables solutions for cylindrical and spherical
cavities. The returned pulse-echo channel is not a complete list of angular
mode-converted channels. `A_unity` deliberately removes the flaw factor; it is
not a physical reflector. G_5 measurement models combine beam, flaw and system
functions under stated assumptions. Already represented wave effects must not
be added twice through an extra GTD term.

The new cylindrical reference solves coupled P/SV traction-free boundary
conditions with Bessel/Hankel partial waves. It reports angular P/SV amplitudes
and same-mode pulse-echo A/L. Tests check free traction through independent
Cartesian differentiation, flux unitarity, series convergence, conversion
symmetries and ka scaling. It is an infinite-cylinder plane-wave reference,
not a finite SDH with a real probe or the nozzle operator signal. In this ideal
geometry, cross-mode backscatter at 180° vanishes by symmetry even though
P/SV coupling and off-axis converted fields remain present.

The separate weak-density Born inclusion is a mathematical reception-chain
control, not a missing-fusion crack or a random grain background model. Operator
RF still needs physically matched flaw response, incident/reflected beam,
polarization transport and finite-aperture reception before the full elastic
nozzle response can be claimed.
