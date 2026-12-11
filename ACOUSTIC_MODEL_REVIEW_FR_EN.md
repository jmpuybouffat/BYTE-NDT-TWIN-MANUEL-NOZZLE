# Calcul acoustique — constat technique et validation à obtenir

Audit du noyau embarqué dans la version FR de l’application. Les valeurs ci-dessous concernent le cas numérique MF1 visible dans les captures ; elles ne sont pas des mesures UT ni une validation des fichiers d’examen importés.

## Ce qui est calculé

- Champ complexe monochromatique, émission cohérente sur une ouverture finie.
- Interaction de surface scalaire de type Kirchhoff, propagation par fonction de Green dans un milieu homogène équivalent.
- Réception cohérente intégrée sur l’ouverture, influence de la position, de la fréquence, des dimensions et de la normale du réflecteur.
- Conversion en niveau relatif, puis CAD/TCG et transfert déclarés, distincts du calcul acoustique brut.

Le calcul n’impose pas l’amplitude en fonction de la position. La quadrature discrétise l’ouverture et la surface ; les phases sont sommées.

## Reproduction du cas MF1

Tube OD 400 mm, défaut plan 6 × 3 mm à Az −50°, Z −90 mm, profondeur 10 puis 11 mm. Sonde équivalente 8 × 9 mm, 4 MHz, 45°, pose Az −50°, Z −100 mm, orientation 0°. Vitesse équivalente 3240 m/s.

| Points de quadrature par longueur d’onde | Amplitude relative à 10 mm | Amplitude relative à 11 mm | Variation dB | Variation de temps géométrique µs |
|---|---:|---:|---:|---:|
| 2 | 0,06213264 | 0,06009467 | −0,28968 | +0,44687 |
| 3 (application) | 0,06193713 | 0,06003753 | −0,27057 | +0,44687 |
| 4 | 0,06187307 | 0,06001680 | −0,26458 | +0,44687 |
| 5 | 0,06184025 | 0,06000748 | −0,26132 | +0,44687 |

Le cas reproduit les valeurs montrées dans l’interface. Entre les résolutions 3 et 5, l’amplitude de référence change d’environ 0,16 % et la différence de niveaux d’environ 0,009 dB. C’est une vérification numérique interne du modèle, pas une comparaison indépendante avec la réalité.

Autres vérifications existantes réussies : convergence de quadrature, superposition complexe, inversion de phase, réciprocité émission/réception, réponse à l’inclinaison, zéro de diffraction d’une surface rectangulaire en champ lointain, surface sphérique éclairée.

## Limites déterminantes

- Le modèle n’est pas un solveur élastodynamique vectoriel de l’acier. Il ne traite pas la conversion des modes L/T ni la transmission réelle sabot–couplant–acier.
- Le nozzle ne dispose pas encore du champ acoustique réfléchi ni des trajets acoustiques complets en double skip ; un rayon dessiné ne suffit pas.
- La fissure est représentée par une surface plane et l’inclusion par une sphère de diffusion scalaire : leur réponse n’est pas celle d’une fissure ou inclusion matérielle entièrement modélisée.
- Une fréquence unique est calculée. L’A-scan affiché utilise une enveloppe gaussienne approchée autour d’un temps géométrique ; il n’est pas une réponse RF transitoire large bande issue d’un calcul spectral.
- La référence d’amplitude est numérique ; aucune pression ou tension instrumentale absolue n’est établie.
- Les échos géométriques du nozzle ne sont pas couplés au champ des indications.
- Born et GTD ne sont pas des solveurs distincts disponibles dans cette livraison.

## Exigence de fin pour une revendication physique

Définir un cas de validation indépendant avec géométrie, propriétés du matériau, sonde et sabot, fréquence/bande passante, positions, couplage et signaux de référence documentés. Fixer à l’avance les observables et tolérances : temps de vol, position du maximum, niveaux relatifs, directivité, dimensions apparentes et réponse aux variations. Vérifier séparément le maillage, la réciprocité et les erreurs numériques. Comparer ensuite avec des mesures et/ou un calcul de référence indépendant dont les hypothèses correspondent au cas.

Le développement acoustique doit ensuite traiter les mécanismes nécessaires à ce cas, notamment le signal large bande, la transmission et les réflexions. Un autre code ou un couplage à un moteur reconnu doit être évalué selon sa licence, son domaine physique, sa vérification et les résultats comparatifs ; les noms de méthodes ne constituent pas une validation.

## Formulation de communication actuelle

« Twin manuel de formation et d’étude de cas, intégrant un calcul acoustique scalaire direct de Kirchhoff. Les comparaisons de variantes sont calculées ; la fidélité physique et le domaine de validité restent à établir par confrontation à des références indépendantes. »

# English — acoustic model audit

The embedded code performs coherent, finite-aperture monochromatic scalar emission, Kirchhoff-type surface scattering and finite-aperture reception using homogeneous-medium Green propagation. The MF1 depth-variation case above reproduces the displayed values and shows numerical convergence. The audit checks that its kernel is present in the deployed FR asset. This is an internal numerical check, not physical validation or analysis of an imported examination file.

Current nozzle fields are direct; elastic mode conversion, wedge/couplant transmission, reflected nozzle fields and coupled geometry echoes are not implemented. The displayed A-scan uses an approximate Gaussian envelope at geometric arrival time, not a broadband RF response from spectral synthesis. Amplitude normalization is numerical, not absolute instrument voltage or pressure. Born/GTD are not separate solvers here.

A physical claim requires an independently documented benchmark, matching probe/specimen/material assumptions, predeclared observables and tolerances, numerical verification and comparison against measurements and/or an independent reference calculation. Required mechanisms must then be implemented and validated. Public descriptions must identify the present scalar/direct scope and unvalidated mechanisms.

Run the reproducible numerical audit with `node acoustic_audit/mf1_convergence.js`. Its case is synthetic and contains no private examination data.
