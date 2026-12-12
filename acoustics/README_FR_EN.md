# Interface élastique plane / Plane elastic interface

> État actuel (12 décembre 2026) : le RF 3D direct avec sabot est raccordé au
> poste opérateur dans le mode optionnel de validation. Les nouvelles réponses
> sur indication avec une réflexion intérieure par trajet sont calculées et
> vérifiées dans `wedge_wall_crack_port.py`, et sont accessibles en option de validation lente dans
> ce poste. Elles ne comprennent pas l’écho de fond sans indication.
>
> Current status: optional direct wedge-coupled 3D RF is connected to the operator.
> The one-inner-wall-reflection-per-crack-leg extension is a checked research
> calculation, available as a slow optional operator mode, not a bare backwall echo.

## Français

Cette brique résout les conditions aux limites des ondes longitudinales P (L),
transversales SV et SH dans des solides isotropes, homogènes, sans pertes.
Elle traite une surface libre ou une interface parfaitement soudée entre deux
solides. Elle intervient dans le mode 3D direct optionnel avec sabot ; les
sections ci-dessous distinguent les briques de recherche de leur raccordement.

Les entrées sont la masse volumique (kg/m³), les vitesses L/T (m/s), l'angle
par rapport à la normale (degrés) et la fréquence (Hz). Les valeurs acier
7850/5920/3240 et aluminium 2700/6320/3130 des essais sont des exemples déclarés,
pas des caractéristiques certifiées de votre pièce.

Avec exp(i(k·x−ωt)), le nombre d'onde tangentiel est conservé :
kx = ω sin(θ)/c incident. Pour chaque mode, q² = (ω/c)²−kx².
Le signe de q sélectionne l'onde sortante ou la décroissance évanescente.
La polarisation P est (kx,0,q)/k ; SV est (q,0,−kx)/k ; SH est (0,1,0).
Avec μ=ρcT² et λ=ρ(cL²−2cT²), la traction divisée par i est :
t = λ(k·e)n + μ(qe + k e_z).

Le système impose traction nulle à une surface libre ; à une interface soudée,
il impose continuité des déplacements et des tractions. Le flux énergétique
normal est ω Re(e*·t)/2. Les fractions réfléchies et transmises tiennent compte
de ce flux, et ne sont donc pas simplement les carrés des amplitudes.
Une onde évanescente seule ne transporte pas d'énergie normale moyenne.

Les coefficients sont exprimés dans les bases de polarisation ci-dessus.
À incidence normale, la réflexion libre P/SV vaut −1 dans cette convention,
SH vaut +1 ; ne pas confondre ce signe avec un déplacement dans un axe fixe.
À 45° en SV libre, une phase nulle est un cas particulier possible ; on ne doit
pas imposer une phase complexe non nulle à tous les angles supercritiques.

Vérifications : interface entre milieux identiques, impédances à incidence
normale, bilan d'énergie, résidus des conditions aux limites, conversion de
modes, passage critique, réciprocité et invariance en fréquence du modèle sans
pertes. Ces vérifications analytiques et numériques ne remplacent pas une
comparaison avec des mesures indépendantes.

Suite nécessaire pour le nozzle : recherche des trajets sur ses surfaces,
transport des polarisations, réflexions et conversions successives, champ de
sonde et sabot, interaction avec les indications, réponse large bande et
réception cohérente. Ajouter un coefficient à l'ancien champ scalaire ne
constituerait pas cette intégration complète.

Exécution (Python + NumPy ; dépendance de recherche séparée de Streamlit) :
`python -m unittest discover -s acoustics -v`
`python acoustics/benchmark.py`

## English

This research module solves lossless isotropic P, SV and SH plane-wave boundary
conditions at a free surface or a perfectly welded solid/solid interface.
It is used by the optional wedge-coupled 3D operator mode. Inputs use SI units,
angles from the normal in degrees, and frequency in Hz. Test materials are
declared examples, not certified specimen properties.

Tangential wavenumber is conserved. Outgoing/decaying vertical wavenumbers are
selected for each mode. A linear system enforces displacement and traction
continuity, or zero free-surface traction. Energy fractions use normal elastic
energy flux; evanescent waves have zero individual mean normal energy flux.
P/SV travelling polarization conventions give −1 for normal free reflection;
fixed-y SH gives +1. Coefficient phases must be interpreted in these bases.

Tests cover identical media, normal impedance formulas, energy conservation,
boundary residuals, conversion, critical angles, reciprocity and frequency
invariance. These are mathematical checks, not independent experimental
validation. Curved nozzle paths, probe/wedge coupling, successive mode
conversions, flaw scattering and broadband reception remain integration work.

## Tracés méridiens du tube / Meridional pipe paths

`cylindrical_paths.py` raccorde les coefficients élastiques aux segments entre
parois interne et externe du tube principal. Dans le plan méridien (sans skew),
les normales radiales restent colinéaires : le trajet correspond exactement à
une coupe de la paroi cylindrique, hors jonction du piquage. Chaque réflexion
crée les branches propagatives P/SV autorisées par Snell et transporte leurs
fractions d'énergie. Les champs évanescents sont traités à l'interface mais ne
sont pas propagés comme des rayons. Les énergies écartées par le seuil sont
comptabilisées. La phase de chaque coefficient est conservée dans l'historique ;
aucune somme RF cohérente ni amplitude reçue n'est encore produite.

Exemple déclaré : rayon externe 200 mm, épaisseur 20 mm, cT=3240 m/s.
Un trajet SV à 45° atteint la paroi interne après 28,284 mm, soit 8,730 µs.
Au-delà de l'angle critique SV→P (~33,18°), la branche P réfléchie est
évanescente : elle ne doit pas apparaître comme un rayon L propagatif.
À 20°, des branches L et T réfléchies transportent de l'énergie.
Les résultats reproductibles sont dans `PIPE_PATHS_BENCHMARK.json`.

**État : module de recherche non raccordé à l'interface opérateur.** La jonction,
les directions avec skew, la diffusion sur indication et le retour cohérent à
l'ouverture de sonde restent à intégrer. Ne pas présenter ces trajets seuls
comme un examen acoustique complet du nozzle.

The meridional pipe module connects elastic reflection coefficients to segments
between the inner and outer main-pipe walls. It branches into propagating modes,
accounts for discarded energy and retains coefficient phases. It excludes the
branch junction and skew paths. Evanescent modes are not propagated as rays.
No coherent received RF or flaw response is computed yet. The operator UI still
uses the existing scalar model; this research module does not replace it.

## Signal large bande direct / Direct broadband signal

`broadband_surface.py` intègre le propagateur scalaire exp(ikr)/r sur une
ouverture effective de 8 × 9 mm dans le solide et une surface rectangulaire.
Pour chaque fréquence, la réponse monostatique est
H(f) = ik/(4π) Σ surface [2 <μ G> ouverture <G> ouverture] ΔS,
avec G = directivité × exp(ikr)/r et μ le cosinus d'incidence positif.
L'excitation a un spectre gaussien (largeur à mi-hauteur en amplitude égale à
la fraction de bande déclarée multipliée par la fréquence centrale).
Le signal RF réel est synthétisé par transformée de Fourier en conservant
les phases. La fenêtre temporelle et la fréquence de Nyquist sont contrôlées.
Les unités d'amplitude restent relatives ; aucune pression ou tension absolue
n'est revendiquée. Le choix du signal d'excitation est déclaré, pas mesuré.

Ce calcul est accessible **sous la vue opérateur** dans l'accordéon
« Recherche acoustique — signal RF calculé ». Ses paramètres sont indépendants
du dossier opérateur. Les interactions de ce panneau utilisent un fragment
Streamlit afin de ne pas relancer la vue de palpage lors de chaque calcul.
Il ne remplace pas le moteur du scan : réflexions et conversions du module
élastique ne sont pas encore combinées à cette réponse scalaire.

The independent research panel below the operator view computes a direct
broadband scalar finite-surface response with aperture integration and coherent
Fourier synthesis. Its declared Gaussian excitation is not a measured probe
waveform. Relative amplitudes are uncalibrated. No wall reflections, wedge,
elastic flaw scattering or automatic operator-dossier connection are included.
The elastic ray module and this scalar response remain separate models.

## Tube élastique en 3D / Three-dimensional elastic pipe rays

`cylindrical_elastic_3d.py` calcule les intersections exactes des rayons avec les
parois cylindriques et leur applique les coefficients élastiques locaux plans.
Une polarisation T est décomposée en SV/SH dans chaque plan d'incidence ; les
composantes réfléchies sont recombinées dans le repère global. Phases complexes
et fractions d'énergie sont conservées. Les modes évanescents ne sont pas
transformés en rayons propagatifs. Les limites axiales sont des sorties du
domaine, sans réflexion d'extrémité modélisée.

Tests : accord avec les trajets méridiens, invariance par rotation du cylindre,
longitudinalité/transversalité des polarisations, bilan d'énergie avec skew,
réflexion normale et passage critique. `benchmark_cylinder_3d.py` reproduit les
huit cas déclarés dans `CYLINDER_3D_BENCHMARK.json`.

Ce module **n'alimente pas encore le signal de palpage**. L'hypothèse locale
plane est une approximation de haute fréquence. Divergence du faisceau,
caustiques, jonction du piquage, diffusion par indication et intégration à la
réception restent à traiter. Les fractions d'énergie aux interfaces ne sont
pas des amplitudes RF reçues.

The 3D module combines exact cylinder intersections with local planar elastic
reflection, local SV/SH decomposition, global polarization recombination and
complex phases. Tests cover meridional agreement, rotational covariance,
polarization, skew energy conservation and critical-angle behavior. Axial
boundaries are domain exits, not modeled end reflections. This high-frequency
ray module is not yet connected to operator RF and excludes beam spreading,
caustics, the branch junction, elastic flaw scattering and receiver integration.
Interface energy fractions are not received RF amplitudes.

Math support: [Propagation and differential calculus](../SUPPORT_MATHEMATIQUE_PROPAGATION_FR_EN.md).

## Chemins entre deux points / Two-point reflected paths

`reflected_paths.py` cherche un point de réflexion sur un cylindre reliant une
source et une cible, pour des modes prescrits sur les deux segments. La fonction
stationnaire est le temps $L_1/c_1+L_2/c_2$. Son gradient et sa Hessienne sont
analytiques ; un Newton amorti cherche ses points stationnaires. Chaque solution
est ensuite contrôlée : sens d'incidence, loi de Snell tangentielle, absence de
passage dans l'alésage et unicité géométrique. La recherche par plusieurs graines
ne constitue pas une preuve d'exhaustivité de tous les chemins possibles.

Le calcul réciproque échange source/cible et modes et vérifie le même point de
réflexion et le même temps. Les coefficients fournis sont ceux de l'interface
plane locale, en bases P/SV. Il ne s'agit pas de coefficients complets de sonde,
ni d'une réponse de diffusion de l'indication.

Le benchmark déclaré `REFLECTED_PATHS_BENCHMARK.json` prend un tube de rayon
externe 200 mm, épaisseur 20 mm, source à Az −50° / Z −98 mm et cible à
profondeur 10 mm / Z −90 mm. Avec cT=3240 et cL=5920 m/s :

| Paire de propagation | Temps cumulé |
| --- | ---: |
| Direct T, centre géométrique aller/retour | 7,9051 µs |
| Réflexion interne TT à l'aller et TT au retour | 19,1656 µs |
| Réflexion interne TP à l'aller et PT au retour | 16,2286 µs |

Ces temps ne sont **pas des prédictions d'échos reçus**. La paire réciproque ne
prescrit pas comment la surface finie de l'indication produit l'onde de retour.
Les chemins réfléchis partent à environ 30° et 33° de l'axe nominal à 45° de la
sonde dans cet exemple. Le rayonnement de l'ouverture et la diffusion peuvent
donc fortement limiter leur contribution. Il faut les calculer avant d'afficher
une amplitude. Les fractions d'énergie d'interface de ces deux chemins portent
sur des incidences différentes et ne doivent pas être sommées en un bilan unique.

Tests supplémentaires : solution image exacte du cas méridien TT, dérivées
analytiques confrontées aux différences finies, réciprocité des temps et de la
conversion de flux, invariance par rotation et rejet des chemins occultés.
Ce module n'est pas encore raccordé à l'A-scan opérateur.

`reflected_paths.py` solves a one-reflection two-point Fermat problem with
analytic travel-time derivatives and a damped Newton search. Admissibility,
Snell, bore occlusion and reciprocal mode-swapped paths are checked. Deterministic
multiple seeds do not prove exhaustive path discovery. Coefficients use local
planar P/SV bases. Example reciprocal propagation delays are 19.1656 us for TT/TT
and 16.2286 us for TP/PT, compared with 7.9051 us for the direct T centre path.
These are kinematic propagation times, **not received echo predictions**. Flaw
scattering, source radiation, polarization coupling and receiver integration
remain required. Separate paths have different interface incidences; their
conditional energy fractions must not be summed as one energy balance.

## Amplitudes et réponses de référence / Amplitudes and reference responses

Le périmètre physique prioritaire est **réflexion, conversions L/T et diffraction**,
sans ajouter de fond diffus de grains. Voir
[Examen des fonctions Springer](../FONCTIONS_REFERENCE_SPRINGER_FR_EN.md).

### SDH élastique idéal

`cavity_cylinder.py` résout les deux potentiels P/SV autour d'une cavité
cylindrique circulaire infinie à traction nulle, par développement en Bessel
et Hankel. Les coefficients sont calculés par un système de traction 2×2 pour
chaque harmonique. La solution fournit les amplitudes angulaires P et SV
(unité sqrt(mm) pour le champ cylindrique en 1/sqrt(r_mm)), ainsi que A/L
sans dimension pour le retour dans le même mode. Les modes convertis hors axe
font partie de cette solution. Le canal croisé à 180° s'annule par symétrie.

La référence Ø3 mm à 4 MHz est reproductible par
`python acoustics/benchmark_cavity_reference.py`. Le fichier JSON et la figure
HTML sont des sorties précalculées de ce script. Les contrôles portent sur la
traction libre par dérivation cartésienne du champ, l'unitarité de flux de la
matrice cylindrique, les symétries, l'échelle et la convergence de la série.
Une variation minuscule du nombre de termes ne mesure pas l'erreur du modèle
ni l'erreur globale d'arrondi.

Ce modèle de référence n'est pas le SDH fini du bloc avec toutes ses conditions
d'examen, ni la réponse d'un manque de fusion. Il n'est pas appliqué à l'A-scan
opérateur. Dépendances de recherche : `pip install -r acoustics/requirements.txt`.
L'application Streamlit utilise les sorties précalculées et ne requiert pas
SciPy pour les afficher.

### Contrôle de chaîne de réception, cas limité

`elastic_green.py` calcule le tenseur de Green élastique en espace infini, avec
termes proches et radiatifs, en m/N. Les termes à une réflexion interne utilisent
une approximation géométrique de haute fréquence, avec Hessienne stationnaire,
coefficients d'interface locaux et polarisations. Ils sont testés par réciprocité
tensorielle, limite de miroir plan, limite statique de Kelvin et champ lointain.
Les caustiques, les réflexions multiples et la jonction ne sont pas incluses.

`born_density_port.py` est un **contrôle séparé**, pour une inclusion ponctuelle
de faible contraste de masse volumique, à coefficients de Lamé inchangés.
Ce n'est ni un modèle de fissure/manque de fusion ni un fond diffus. L'ouverture
est une source mécanique effective dans le solide ; aucune tension instrumentale
ni propagation dans un sabot n'est calculée.

Pour le même port mécanique en émission/réception, la réciprocité donne :

$$U_{recu}(f)/F(f)=\omega^2\Delta\rho\,V\,\mathbf b(f)^T\mathbf b(f).$$

Il n'y a **pas de conjugaison complexe** : les phases des deux propagations
s'additionnent. Remplacer ce produit par un carré de module détruirait les temps
de vol dans le spectre. Les contributions directes, réfléchies et converties
produisent des termes croisés cohérents.

Les restrictions |Δrho/rho|≤0,05 et kT*a≤0,35 sont contrôlées. La taille finie de
l'inclusion n'est pas corrigée au-delà de cette approximation ponctuelle.
`benchmark_born_port.py` déclare une source totale de 1 N sur une petite ouverture
0,4×0,4 mm à 5 mm sous la surface, une inclusion de rayon 0,02 mm et un contraste
de 1 %. Ce n'est pas la sonde MWB de l'application. Le résultat est un déplacement
mécanique modèle extrêmement petit ; aucune détectabilité sur appareil n'est
revendiquée. Le changement de quadrature 5×5 → 7×7 donne environ 0,17 % sur le
transfert complexe à 4 MHz, pas une précision physique globale de 0,17 %.

### English

The primary effects are reflection, L/T conversion and diffraction, without a
random grain background. The elastic cylindrical reference solves coupled P/SV
traction-free conditions using Bessel/Hankel partial waves. It provides angular
mode amplitudes and same-mode A/L. Converted backscatter vanishes at 180° by
symmetry; off-axis conversion remains. It is not a finite SDH with a probe or a
missing-fusion crack. The app displays reproducible precomputed reference plots;
operator RF remains separate.

The Green-tensor/weak-density Born port is a separate mathematical reception-chain
control. It includes exact unbounded propagation and asymptotic single reflected
ray terms. Reciprocal source/reception produces the bilinear product b^T b, not
b^H b. The model enforces weak contrast and point-inclusion limits, uses a declared
effective body-force source, and claims no electrical calibration or instrument
detectability. Its aperture-convergence figure is not a physical error bound.
The included Springer archives are not redistributed. New code implements the
stated mathematical models with explicit conventions.

## Fissure plane finie élastique / Finite elastic planar crack

`elastic_crack.py` calcule une approximation de Kirchhoff réciproque pour une
fissure rectangulaire **ouverte, à faces libres**. L'ouverture locale provient du
problème élastique de surface libre P/SV/SH : les champs évanescents convertis
sont conservés à la surface. L'intégrale sur la surface finie conserve la phase
et produit les lobes et zéros de diffraction. Ce calcul ne constitue pas une
solution exacte de fissure finie et ne comprend pas une correction GTD uniforme
aux bords, le contact d'une fissure fermée ou la diffraction en zone d'ombre.

La convention exp(i k·x − i ωt) est conservée. À incidence normale, l'amplitude
pulse-écho, projetée sur l’axe fixe de réception déclaré, vaut −i k S/(2π), en unités de
longueur. Inverser la normale géométrique ne change pas la réponse. Les amplitudes
bistatiques respectent la réciprocité avec leur pondération par c² et leurs bases
de polarisation déclarées.

`crack_port.py` intègre cette ouverture et la traction du champ réciproque sur
la surface par quadrature de Gauss. Il fournit un déplacement reçu par force
appliquée, en m/N, et un signal RF pour une excitation analytique de 1 N.
Les contributions directes P/T et, en option, une réflexion cylindrique interne
avec conversions sont sommées **avant** le produit bilinéaire, sans conjugaison.
Les termes croisés sont conservés. Les sources sont des forces effectives dans
le solide : le sabot, le couplage et la réponse électrique ne sont pas modélisés.
Le champ incident et sa traction utilisent une approximation radiative haute
fréquence ; `minimum_leg_wavelengths` permet d'inspecter ce domaine, sans garantir
à lui seul la précision. Les caustiques, réflexions multiples et jonction du
piquage restent hors périmètre. Ces fonctions ne sont pas raccordées à l'A-scan
opérateur et ne réutilisent pas son étalonnage scalaire.

Vérifications ajoutées : référence normale analytique P/SV/SH, réciprocité
bistatique, invariance de normale, champ converti évanescent, zéros de diffraction,
convergence de quadrature et somme cohérente des contributions réfléchies.
Commande : `python -m unittest discover -s acoustics -v` (43 tests).
Ces contrôles analytiques et numériques ne constituent pas une validation par
mesures indépendantes.

### English

The new finite open rectangular crack model uses a reciprocal elastic Kirchhoff
approximation, including local P/SV/SH free-surface conversion and evanescent
surface fields. Finite-surface phase integration produces diffraction lobes and
zeros; it is not an exact finite-crack or uniform edge-GTD solution. The mechanical
force-port module integrates reciprocal traction and approximate crack opening,
retaining coherent direct/reflected/converted cross terms. Its output is m/N or
RF displacement for a declared unit analytic force excitation. Radiative incident
fields, asymptotic single inner-wall reflection, effective internal sources and
lossless homogeneous elasticity bound its scope. Wedge/contact/electronics,
multiple reflections, caustics and the nozzle junction are excluded. It remains
separate from operator RF and scalar calibration. Seven added tests bring the
acoustic suite to 43 passing checks; independent measurement validation is pending.

## Lien JSON en lecture seule / Read-only JSON bridge

Dans l'application : **Recherche acoustique → Indication du dossier — élastique**.
Charger le dernier JSON exporté (les modifications dans l'iframe opérateur ne sont
pas synchronisées automatiquement vers ce calcul serveur). Sans fichier, le
module utilise la configuration au chargement de la page, dont l'empreinte est
affichée. Choisir l'indication, la pose, la masse volumique et la vitesse L ;
les valeurs absentes 7850 kg/m³ et 5920 m/s sont des hypothèses affichées, pas des
propriétés certifiées. La vitesse T et la fréquence proviennent du dossier.

Le calcul utilise une force effective ponctuelle à 0,1 mm sous le diamètre
extérieur, avec une polarisation construite à partir de l'orientation déclarée.
Ce n'est pas l'ouverture 8×9 mm ni une injection physique au travers du sabot.
Les modes P/T incidents et leurs champs de surface convertis sont intégrés dans
l'approximation radiative/Kirchhoff ; les rebonds ne sont pas activés dans cette
interface. Les facettes hors de la paroi ou les trajets directs traversant
l'alésage sont refusés. La jonction nozzle reste hors modèle acoustique.

Une variante change un seul paramètre (dimension ou angle de normale/rotation),
à pose, matériau, excitation, quadrature et axe temporel communs. Les amplitudes
mécaniques sont en mètres pour une excitation analytique de 1 N ; aucune courbe
n'est renormalisée. Export JSON : RF, enveloppe, spectre, hypothèses, paramètres
et statut explicite d'étalonnage non appliqué. Un profil scalaire antérieur n'est
pas transféré. Ces données de recherche ne remplacent pas les captures opérateur.

UI route: Acoustic research → Dossier indication — elastic. Load the latest
exported dossier; live iframe edits are not automatically synchronized. The bridge
preserves the input, uses declared material assumptions and an internal point
force rather than a physical MWB aperture/wedge. It provides common-clock,
common-scale signed RF and envelope comparisons with downloadable provenance.
Scalar calibration is not applied; operator captures and runtime remain separate.

## Hypothèse opaque et diffraction de bord / Opaque-crack hypothesis and edge diffraction

Pour le cas demandé, l'indication est représentée comme une fissure ouverte à
faces libres : transmission directe à travers l'ouverture négligeable. L'énergie
réfléchie et l'énergie contournant ses bords restent détectables. Cela ne signifie
pas que tous les manques de fusion réels sont ouverts ; un contact partiel ou une
interface faiblement liée demanderait une autre loi.

`scattering_domains.py` associe les approches aux hypothèses physiques et expose
λL, λT, L/λ, W/λ, kL et kW. Ces rapports utilisent les dimensions complètes indiquées
et la fréquence centrale, pas un rayon implicite. La bande fréquentielle compte
également. La petitesse seule ne transforme pas une fissure opaque en inclusion
Born : le contrôle Born actuel exige aussi un faible contraste de densité, à
modules de Lamé inchangés. Pour la fissure, Born est explicitement exclu ;
Kirchhoff et diffraction de bord sont les familles compatibles, avec des domaines
à vérifier. Un grand kL ne garantit pas la précision près d'un bord ou d'une
transition.

`gtd_halfplane.py` implémente la référence canonique de Sommerfeld : demi-plan
infini à faces libres, bord droit, onde SH (déplacement parallèle au bord,
invariance suivant le bord). L'élasticité anti-plane se réduit à Helmholtz
scalaire avec condition de Neumann. Angles source φ0 et observation φ dans le
plan perpendiculaire au bord ; faces à φ=0 et 2π ; r en mètres, k=ω/cT.
Convention harmonique exp(−iωt), onde incidente exp(−ikr cos(φ−φ0)).

La solution uniforme exacte de cette géométrie est

u = exp[−ikr cos(φ−φ0)] F(x−) + exp[−ikr cos(φ+φ0)] F(x+),

x± = sqrt(2kr) cos[(φ±φ0)/2],
F(x) = erfc[−exp(−iπ/4)x]/2.

Le champ géométrique remplace F par H(x), avec H(0)=1/2. Le résidu exact moins
le champ géométrique est la contribution uniforme diffractée. Hors des
transitions, son premier terme asymptotique est

u_diff ≈ D exp(ikr)/sqrt(r),
D = −exp(iπ/4) {sec[(φ−φ0)/2]+sec[(φ+φ0)/2]} / {2 sqrt(2πk)}.

D est en sqrt(m), pas en mètres comme l'amplitude de diffusion 3D d'une fissure.
Le calcul contrôle kr≥50 et |x±|≥3 avant usage du terme non uniforme. Ces seuils
sont un filtre de domaine, pas une borne globale d'erreur. Aucune amplitude n'est
écrêtée pour cacher les pôles de la GTD. La solution uniforme reste finie aux
transitions et au voisinage des frontières géométriques.

Contrôles : résidu Helmholtz par différences finies cartésiennes, traction nulle
sur les deux faces, réciprocité et échelle du coefficient, convergence du résidu
uniforme vers la GTD quand kr augmente. À kr=10000, les cinq directions testées
présentent moins de 0,5 % d'écart relatif entre GTD et résidu uniforme ; il s'agit
de ce contrôle canonique, pas d'une précision du nozzle. Le générateur
`benchmark_gtd_halfplane.py` fournit le JSON et la figure interactive pré-calculée
**Recherche acoustique → Ombre et GTD — SH**. SciPy sert à la référence uniforme
lors de la génération ; l'application affiche l'artefact sans dépendance SciPy.

### Condition de raccordement au signal de fissure finie

La référence SH n'est pas un coefficient GTD couplé P/SV de fissure 3D finie.
Sa dimension et sa géométrie interdisent de l'ajouter directement au transfert
mécanique m/N du dossier. La surface finie Kirchhoff contient déjà une diffraction
par troncature ; une correction de bord doit retirer sa contribution asymptotique
recouvrante avant ajout de la GTD, traiter les transitions et conserver la phase.
Le signal opérateur n'annonce donc pas encore ce raccordement. Aucun coefficient
heuristique « GTD-like » des anciens démonstrateurs n'a été réutilisé comme
solution élastique vérifiée. L'archive Springer fournie contient `A_crack.m`
(Kirchhoff) mais aucun coefficient GTD identifié lors de l'inspection de ses
sources MATLAB ; cette archive ne justifie pas à elle seule une loi de bord P/SV.

### English

The requested opaque open-crack assumption has negligible direct transmission,
while reflection and edge diffraction still permit detection. Model routing
reports L/T wavelengths and finite-size ratios; weak-density Born is excluded
for that crack, regardless of size. The new SH half-plane GTD reference is checked
against the exact uniform Sommerfeld solution, Helmholtz and free-face boundary
conditions. It visualizes shadow transitions without hiding nonuniform GTD poles.
It is an infinite-edge, anti-plane reference, not a coupled P/SV finite-crack
correction. Its sqrt(m) coefficient must not be added directly to a 3D mechanical
m/N port. Finite-crack coupling requires compatible polarization/normalization,
subtraction of overlapping Kirchhoff edge asymptotics and uniform transitions.
Operator GTD coupling remains pending; no earlier heuristic GTD-like weights are
claimed as verified elastic coefficients.

## Coût numérique / Computational cost

`spectrum()` dans `crack_port.py` calcule par lots le même produit bilinéaire
complexe que `transfer()`, sans supprimer de mode, sans changer la surface ou
son échantillonnage et sans interpolation entre poses. Le stockage temporaire des
phases est limité par la taille des lots. Des contrôles comparent le transfert
complexe fréquentiel pour des sources multiples et des trajets réfléchis.

Commande reproductible : `python acoustics/benchmark_crack_performance.py`.
Sur une exécution locale : 512 facettes, 257 fréquences, source effective
ponctuelle, intégrale spectrale préparée 0,879 s → 0,0321 s (environ ×27), écart
relatif L2 des spectres 1,5e−15. Les durées dépendent de la machine ; le benchmark
n'impose pas de seuil de vitesse. Cette mesure exclut préparation géométrique,
synthèse RF, interface, ouverture physique finie et moteur complet réfléchi/
converti. Elle ne constitue donc pas une cadence de palpage RV démontrée.

Batch evaluation preserves the complex surface integral and its quadrature.
The reported speedup applies only to a prepared effective-point-force spectrum;
full probe/path/VR runtime must be measured separately.


## Fissure P/SV spectrale convergée / Converged spectral P/SV crack

`spectral_crack_2d.py` résout une fissure finie à faces libres dans un milieu
isotrope 2D. La base sqrt(1−(x/a)²) U_n(x/a) impose le comportement aux pointes.
Le symbole spectral traction/ouverture est séparé en une partie statique intégrée
exactement et une correction dynamique dont la quadrature résout les seuils P/SV.
Réflexion, conversion et interaction avec les pointes appartiennent à cette même
solution : aucune seconde contribution Kirchhoff ou GTD n’est ajoutée.

Les tests contrôlent la convergence en ordre et en troncature spectrale, le résidu
de traction reconstruit sur les faces, le bilan énergétique par théorème optique,
la réciprocité et les changements d’échelle. À 4 MHz, fissure de 6 mm et matériaux
exemples déclarés dans les tests, les ordres 36 et 44 diffèrent d’environ 5,4e−8
sur les quatre coefficients complexes testés (troncature 50). Ce résultat est un
contrôle numérique de ce cas, pas une précision garantie du nozzle.

La géométrie est invariante dans la troisième direction. La largeur et la longueur
de la fissure rectangulaire 3D du dossier ne peuvent donc pas être remplacées
silencieusement par cette longueur 2D. Ce solveur dépend de SciPy, reste séparé
du moteur opérateur et ne constitue pas un raccordement 3D terminé. Le noyau
historique `finite_crack_2d.py` reste conservé pour reproduire ses références ;
sa convergence insuffisante ne devient pas validée par ces nouveaux résultats.

La réponse mécanique de recherche `crack_port.py` porte maintenant l’identifiant
V2 : son signe utilise le saut physique de déplacement. Un contrôle indépendant
par limite de réflexion sur un plan libre et fonction de Green image vérifie la
phase. Les résultats V1 doivent être recalculés ; le panneau de recherche refuse
de présenter un ancien résultat comme V2. Les captures RF opérateur archivées
et leur modèle scalaire ne sont pas modifiés.

The spectral solver enforces crack-tip behaviour and checks convergence,
free-face traction, reciprocity, scaling and the elastic optical theorem.
It is a finite **2D** P/SV crack, not the finite rectangular 3D nozzle flaw.
The research mechanical force port now uses the physical displacement-jump sign
(model V2), checked independently against a free-plane image Green function.
Existing operator archives are unchanged. Independent experimental validation
and full 3D operator coupling remain pending.


## Opérateur de fissure plane 3D / 3D planar crack operator

`crack_traction_3d.py` fournit le symbole de Fourier qui relie le saut physique
de déplacement à la traction, avec les branches sortantes P/SV/SH. Il conserve
les composantes tangentielles couplées pour une direction quelconque dans le plan.
Un calcul indépendant résout les six amplitudes d’ondes des deux demi-espaces
par continuité de traction et saut de déplacement prescrit. Les tests comparent
ces deux constructions dans les domaines propagatifs et évanescents, puis
vérifient incidence normale, réduction 2D, rotation, réciprocité et limite statique.

Ce symbole est une brique de l’équation intégrale de fissure finie, **pas sa
solution**, ni un signal de sonde complet. Aucun A-scan opérateur n’est remplacé.

The 3D traction/jump Fourier symbol is checked against an independent six-wave
boundary system, including evanescent waves, and against 2D and static limits.
A converged finite-surface integral-equation solve and probe coupling remain
necessary before this operator can supply the nozzle A-scan.


## Fissure rectangulaire finie 3D / Finite rectangular 3D crack

`finite_crack_3d.py` résout maintenant l’équation intégrale de la fissure ouverte
rectangulaire dans un solide isotrope homogène **sans frontières extérieures**.
Il utilise les trois composantes du saut physique de déplacement ; les ondes
P/SV/SH et leur conversion ne sont pas ajoutées par des poids empiriques.
Le comportement aux quatre bords est approché par une base produit
sqrt(1−(x/a)²) U_m(x/a) sqrt(1−(y/b)²) U_n(y/b). Le comportement aux coins
reste à contrôler par raffinement ; cette base n’en impose pas une solution exacte.
La réflexion et la diffraction de la fissure sont contenues dans cette résolution.
Aucun second terme Kirchhoff, Born ou GTD n’y est additionné.

La matrice est l’intégrale de Φ_m(−q) T(q) Φ_n(q)/(2π)² dans le plan spectral.
Les seuils P/S sont résolus par changement de variable. Des termes statiques
séparables |qx| et |qy| sont intégrés exactement ; la correction restante conserve
le symbole 3D complet. Les parités de réflexion séparent huit systèmes linéaires
sans modifier l’équation. `retain_matrix=False` conserve seulement leurs facteurs
pour réutiliser la même fissure à plusieurs poses. Une modification de dimensions
ou de fréquence demande une nouvelle préparation. Une rotation de la fissure se
traite dans son repère local avec positions **et** polarisations transformées.

`green_traction.py` fournit le gradient analytique de la fonction de Green 3D
complète, champs proches inclus. Il est contrôlé par différences finies sur le
Green indépendant, de la limite statique à 5 MHz. `finite_crack_force_port.py`
projette la traction d’une source ou ouverture de forces internes sur la base de
fissure, résout le saut, puis calcule le déplacement reçu par réciprocité sans
conjugaison. La réponse est en **m/N**, pour une excitation mécanique déclarée.
La phase reçue est également contrôlée contre la limite de rayonnement lointain,
avec réduction de l’erreur lorsque la distance augmente.

Les contrôles portent sur : équation de traction projetée, traction reconstruite
sur des points intérieurs, énergie rayonnée L/T calculée indépendamment sur la
sphère, réciprocité mécanique, covariance par rotation, support fini, changement
d’échelle, raffinement de base, quadrature et troncature spectrale. Une faible
résiduelle sur quelques points n’est pas une borne d’erreur globale.

### Cas étudié à 4–5 MHz

Commande reproductible :
`OPENBLAS_NUM_THREADS=1 python -m acoustics.benchmark_finite_crack_3d --application`.
`FINITE_CRACK_3D_BENCHMARK.json` conserve les résultats complexes, poses locales,
contrôles et durées pour une fissure **6 × 3 mm**, avec propriétés exemples
ρ=7850 kg/m³, cL=5920 m/s, cT=3240 m/s. La direction incidente est déclarée dans
le JSON ; il ne s’agit pas de l’ensemble des angles d’examen du nozzle.

À 4 MHz, les ordres (32,24) → (36,28), troncature 60, changent les vecteurs
rétrodiffusés L et T d’environ 9,4e−6 et 9,2e−6 en norme complexe relative.
À 5 MHz, ordres (44,32), les troncatures 55 → 75 changent la réception mécanique
des deux poses testées d’environ 2,9e−4 et 1,4e−4. Le faible lobe L testé change
en revanche encore d’environ 1,7 % : une précision universelle n’est pas revendiquée.
La traction résiduelle maximale sur les quatre points intérieurs testés est
respectivement d’environ 0,11 % à 4 MHz et 0,094 % à 5 MHz aux raffinements retenus.
Ces valeurs sont des diagnostics de ces cas, pas une validation expérimentale.

La préparation mesurée est de l’ordre de dizaines de secondes par fréquence ;
les facteurs occupent environ 20 à 40 Mo pour les raffinements retenus. Après
préparation, le port ponctuel testé prend environ 10–25 ms **par fréquence**.
Cela exclut préparation de toute la bande, ouverture de sonde réelle, synthèse RF,
interface et murs du tube : aucune cadence RV complète n’est ainsi démontrée.

### Périmètre du raccordement restant / Remaining operator coupling

Ce nouveau port ne remplace pas encore le signal de palpage opérateur. Il reste
à préparer et vérifier la bande fréquentielle, traiter la sonde/sabot et ses
références d’étalonnage compatibles, puis le couplage aux frontières du nozzle.
La réflexion de la fissure ne doit pas être confondue avec les rebonds sur les
parois : ces derniers ne sont pas inclus dans le solveur homogène présent.
Les composites anisotropes et atténuants demandent également un autre opérateur
matériau ; baisser la fréquence du modèle isotrope ne les représente pas.

The finite rectangular 3D crack equation and its exact homogeneous Green
mechanical force port are implemented and tested, including coherent elastic
conversion and finite-edge radiation. A separate far-field energy integral,
pointwise face traction and received-phase limit check the normalization.
The 4–5 MHz benchmark documents both convergence and remaining tail sensitivity
near a weak L backscatter lobe. It is not a calibrated nozzle/probe simulation:
full-band RF preparation, wedge/contact, compatible calibration, wall/junction
coupling and live operator integration remain pending. Existing recorded operator
RF and the public preparation package are unchanged.


## RF large bande du port 3D / Broadband 3D force-port RF

`crack_broadband_3d.py` raccorde les opérateurs fréquentiels de fissure finie à la
synthèse du RF reçu. `PreparedBand` exige une géométrie et un matériau identiques
sur toute la bande ; chaque fréquence peut avoir son propre ordre de convergence.
Les facteurs sont réutilisés pour les poses et rotations. Toutes les coordonnées,
polarisations et données d’excitation sont copiées au début d’une évaluation :
un mouvement concurrent ne peut pas mélanger plusieurs poses dans un même RF.
La longueur ou la largeur de la fissure demande une nouvelle préparation.

La densité d’excitation reçoit une quadrature trapézoïdale, normalisée pour un
maximum analytique déclaré de 1 N à t=0. Le signal est la somme cohérente
H(f) exp(−i 2πft), en mètres ; l’enveloppe est le module du signal analytique.
Aucun gain d’affichage ou étalonnage scalaire n’est injecté. Les tests contrôlent
le temps de vol et la phase d’un retard connu, le niveau physique, un RF issu de
la fissure 3D, mouvement/rotation/restauration, sérialisation JSON, pose immuable
pendant un mouvement concurrent et raffinement de fréquence. Sur le cas réduit
1 × 0,75 mm, bande 0,5–1,5 MHz, passer de 17 à 33 fréquences change le RF d’environ
0,1 % en norme relative ; ce n’est pas une borne pour le nozzle à 4 MHz.

Commande du cas 4 MHz :
`OPENBLAS_NUM_THREADS=1 python -m acoustics.benchmark_crack_broadband_3d --jobs 2`.
La référence utilise une fissure 6 × 3 mm, 33 fréquences de 3 à 5 MHz, une densité
d’excitation gaussienne de largeur FWHM 1 MHz centrée à 4 MHz et une force interne
à 8 mm du plan. Cette excitation est **déclarée, pas mesurée sur une sonde MWB**.
Elle compare trois positions et trois rotations isolées de la fissure avec le
même niveau et la même horloge. Les transferts complexes par fréquence, contrôles
numériques et RF sont conservés dans `FINITE_CRACK_3D_BROADBAND_BENCHMARK.json`.
Le raffinement de fréquence sur ce cas 4 MHz reste à vérifier. Le traceur
`plot_crack_broadband_3d.py` ne calcule aucun écho : il lit cet artefact et affiche
RF et enveloppe à échelle commune dans `FINITE_CRACK_3D_BROADBAND_RF.png`.

Ces nouveaux RF restent des références mécaniques hors application. Leur calcul
n’est pas le test complet de livraison : le palpage, le sabot, les parois, les
références d’étalonnage compatibles et la reprise des captures opérateur doivent
être vérifiés ensemble dans l’interface avant d’annoncer l’application terminée.

The full finite-crack frequency responses now feed coherent received RF synthesis.
A frozen pose snapshot prevents mixed-position spectra during concurrent motion.
The 4 MHz offline benchmark documents a declared internal-force pulse and finite
6 × 3 mm crack, three source poses and three separate flaw rotations. It is not
a measured probe waveform, calibrated nozzle A-scan or completed live operator
integration. Frequency refinement of this application-scale example is pending.


La référence large bande 4 MHz conserve six RF réellement calculés, et non des
courbes dessinées selon la pose. Le résultat de référence atteint environ 51,8 pm
pour la force analytique déclarée de 1 N, près de 5,03 µs ; ce niveau mécanique
ne représente pas une tension de sonde. Les contrôles par fréquence sont conservés.
La préparation complète de cette exécution a pris environ 334 s sur deux processus.
Ce temps hors ligne n’est pas une cadence interactive. Chaque fréquence terminée
est sauvegardée atomiquement dans un cache temporaire identifié par l’empreinte
des sources pertinentes ; une reprise ne doit pas refaire les fréquences déjà
terminées. La taille des lots s’adapte à la base sans changer sa quadrature.


## Sabot et contact courbe / Wedge and curved contact

`wedge_paths.py` réutilise la relation de Snell présente dans
`LSB941_US_DEMO_PART1_ACTIVE_SCAN_B006.py`, fonction
`rexolite_incident_angle_deg`. Le code racines déclare cL=2362,2 m/s pour son
hypothèse Rexolite et cT acier=3230 m/s ; ces valeurs ne sont pas remplacées
silencieusement par les 3240 m/s des exemples nozzle. La nouvelle fonction exige
les vitesses et rejette un rayon propagatif impossible au lieu de saturer son angle.
Les commentaires du code racines laissent la forme exacte du sabot et la référence
du transducteur à définir : leur présence dans la scène ne fournit pas ces données.

Le point d’entrée est résolu entre une source dans le sabot et la cible dans
l’acier. Le cas plan résout la lenteur tangentielle ; le cas cylindrique utilise
le gradient et le Hessien analytiques du temps de Fermat déjà employés pour les
réflexions. Le contrôle porte sur visibilité, sens de propagation, minimum de temps
et résidu de Snell. Les canaux de transmission P/SV et les fractions d’énergie
proviennent du solveur élastique d’interface existant, si le matériau complet du
sabot est fourni explicitement. Aucun cT ni masse volumique de Rexolite n’est déduit
de son seul nom.

Le Green transmis haute fréquence conserve phase complexe, polarisations et
étalement géométrique via le Hessien bidimensionnel du temps. En matériaux
identiques, sur contact plan et courbe, il retrouve le Green radiatif longitudinal
direct. Il rejette les Hessiennes non positives ; caustiques, film de couplant,
réverbérations du sabot et jonction du nozzle restent exclus de cette brique.
Ce Green de rayon n’est pas le Green exact de deux solides. Son raccordement
au calcul RF de fissure finie est décrit ci-dessous ; le palpage opérateur reste séparé.

Commande : `python -m acoustics.benchmark_wedge_paths` ; résultats dans
`WEDGE_PATHS_BENCHMARK.json`. Les données élastiques de sabot complètes de ce
benchmark sont un exemple déclaré (ρ=1050 kg/m³, cL=2362,2 m/s, cT=1100 m/s),
**pas des caractéristiques certifiées de Rexolite ou d’une sonde MWB**.

La comparaison plan/cylindre utilise un exemple centré sur une réfraction T de
45°, hauteur source 8 mm, cible à 10 mm de profondeur, décalage source latéral
4 mm. Les écarts d’angle réfracté sont d’environ 0,21° pour R=200 mm et 0,49°
pour R=80 mm. Les écarts de temps aller sont d’environ 2,65 et 6,50 ns. Ils sont
faibles géométriquement mais conservés dans le calcul : en aller-retour à 5 MHz,
cela représente environ 9,5° et 23,4° de phase. Ce sont les résultats de cet exemple,
pas une borne pour toutes les empreintes de sabot ou toutes les orientations.

The blade-root Snell relation is reused with explicit velocities. Two-point
refraction now handles planar or cylindrical contact and local elastic P/SV
transmission. The stationary-phase Green spreading recovers direct longitudinal
radiation when both materials are identical. These verified ray/interface pieces
feed the finite-crack research port described below; live operator coupling remains pending. Actual
wedge geometry/material data, coupling and received-field normalization must stay
explicit through that integration.


## Sabot → fissure finie → réception / Wedge-coupled finite-crack RF

`wedge_crack_port.py` raccorde le champ transmis précédent à l’équation intégrale
3D de fissure. Il calcule la géométrie des rayons sur tous les points de quadrature
avant la série fréquentielle. La normale locale de la pièce au point d’entrée
commande Snell et la transmission ; elle n’est pas remplacée par la normale du
plan PA. La normale du plan de fissure sert séparément à calculer sa traction.
Les sources dans le sabot représentent leurs composantes longitudinales de forces
mécaniques internes, avec poids cohérents et retards d’émission explicites.

La traction incidente utilise le terme radiatif dominant iω t/ω, avec phases,
polarisations et étalement géométrique des trajets. Les dérivées des amplitudes et
polarisations du champ transmis sont négligées : c’est une approximation haute
fréquence, contrairement au Green homogène exact du port sans sabot. Le diagnostic
`minimum_leg_wavelengths` permet d’inspecter ce domaine sans constituer une borne
globale d’erreur.

La charge est −∫φ t_inc dS, puis le saut est résolu par la matrice de fissure finie.
La réception utilise le produit réciproque bilinéaire avec la traction du champ
récepteur, sans conjugaison. Entrée et sortie du sabot sont ainsi incluses dans
le transfert : il ne s’agit pas d’un décalage temporel ou d’un gain scalaire ajouté
à un ancien RF. P/P, P/T, T/P et T/T désignent les modes sur les deux trajets dans
l’acier. Leurs amplitudes complexes sont sommées avant le calcul de l’enveloppe.
En monostatique réciproque, P/T et T/P sont identiques et leurs phases sont conservées.

Les tests contrôlent la réciprocité bistatique, la somme cohérente des modes, la
phase d’un retard d’émission aller-retour connu, la convergence de quadrature et
la limite homogène longitudinale comparée à une intégration radiative indépendante.
`crack_operator_cache.py` conserve les facteurs fréquentiels compacts dans un cache
atomique identifié par matériau, dimensions, fréquence, paramètres numériques et
empreinte des sources de l’opérateur. Une pose ou un contact différent ne change
pas la matrice homogène de fissure ; une nouvelle illumination reste nécessaire.
Les tests relisent les facteurs à l’identique et vérifient la reprise d’un cache
incomplet. Les fichiers de cache temporaires ne sont pas publiés dans le dépôt.

### Référence calculée / Computed reference

Commande :
`OPENBLAS_NUM_THREADS=1 python -m acoustics.benchmark_wedge_crack_port --jobs 2`.
Artefact : `WEDGE_FINITE_CRACK_GATED_RF_BENCHMARK.json` ; figure lue par
`plot_wedge_crack_port.py` dans `WEDGE_FINITE_CRACK_GATED_RF.png`.

Le cas utilise une fissure 6 × 3 mm centrée à 10 mm sous un cylindre R=200 mm,
une visée centrale T à 45°, une source mécanique dans le sabot à 8 mm du contact,
33 fréquences entre 3 et 5 MHz et une excitation déclarée centrée à 4 MHz, FWHM
1 MHz. Les données de sabot (ρ=1050 kg/m³, cL=2362,2 m/s, cT=1100 m/s) sont des
**exemples explicites, pas des propriétés certifiées d’une sonde MWB/Rexolite**.
La géométrie exacte d’un sabot commercial et le transducteur piézoélectrique ne
sont pas déduits de ces nombres.

L’affinement de la projection du champ incident (48 × 36 → 64 × 48 points) change
le transfert mécanique de référence à 4 MHz d’environ 4,94e−12 en valeur relative.
Ce contrôle porte sur cette projection, pas sur l’erreur totale du modèle.
Les maxima de référence sont proches de 12,48 µs pour P/P, 14,58 µs pour les
contributions mixtes, et 16,68 µs pour T/T. Déplacer la source de −0,5 ou +0,5 mm
suivant Z déplace le maximum T/T vers 16,89 ou 16,45 µs. Les niveaux restent des
déplacements mécaniques pour la force analytique déclarée de 1 N, sans étalonnage
électrique ni conversion en %FSH.

La figure montre une **porte absolue 11–18,5 µs**, choisie avec les temps de rayons ;
ce n’est pas une trace brute complète depuis zéro. Le raffinement fréquentiel de
ce nouveau cas reste à vérifier. L’exécution a demandé environ 373 s hors ligne ;
l’évaluation des 33 transferts, géométrie et matrices déjà préparées, a demandé
environ 0,4–0,5 s par pose dans cette mesure, hors préparation géométrique et interface.
Ce chiffre ne démontre donc pas une cadence de palpage interactive.

### Limites conservées / Retained limits

Le contact local est parfaitement lié entre deux solides. Film de couplant,
atténuation, frontières finies du sabot, électronique et étalonnage de la sonde
ne sont pas modélisés. La fissure utilise encore son opérateur homogène : son
propre champ réfléchi par l’interface et revenant sur elle n’est pas réinjecté.
Les rebonds sur les parois du tube et la jonction du nozzle restent absents.
Aucun de ces effets n’est représenté par un coefficient heuristique caché.
Ces RF restent calculés hors du palpage opérateur, dont les captures existantes
et le moteur scalaire ne sont pas modifiés par ce raccordement de recherche.

The wedge-transmitted field now drives the full finite-crack equation and its
reciprocal received mechanical port. Local entry-surface normals determine
refraction, separately from crack normals and the PA plane. Both steel modes
and their coherent cross terms are retained. The field traction is radiative,
the contact is locally bonded, and the crack operator still excludes interface
self-interaction and wall returns. The new 4 MHz result is an absolute gated
research RF, not a calibrated instrument trace or completed live operator.


## Une réflexion intérieure par trajet / One inner reflection per crack leg

`reflected_green.py` transporte les champs P et transversaux SV/SH réfléchis
avec leur amplitude, phase et polarisation globale. `wedge_reflected_paths.py`
calcule conjointement les deux points stationnaires (entrée et réflexion) avec
un gradient et une Hessienne analytiques à quatre coordonnées. L’étalement
provient de cette Hessienne couplée, pas de gains ajoutés à un écho.

`reverse_reflected_transmitted_green` recalcule indépendamment les coefficients
de réflexion puis de transmission acier→sabot dans le sens inverse. La
réciprocité vérifiée porte sur la transposée complexe du tenseur, **sans conjugaison**,
et sur les temps de vol. Les bases SV voyageuses, la composante SH et la phase
SV supercritique sont conservées. Les contrôles incluent la solution miroir
plane et le cas homogène, séparément des contrôles de réciprocité.

`wedge_wall_crack_port.py` projette ces tractions sur la fissure finie et calcule
les contributions DD, DR, RD et RR. D signifie un trajet direct entre sabot et
indication ; R signifie une réflexion sur la paroi intérieure sur ce trajet.
DR et RD s’ajoutent avec leurs phases, avant synthèse du RF total. Les labels de
ces familles ne sont pas les labels des modes P/P, P/T, T/P et T/T.

Référence reproductible :
`python -m acoustics.benchmark_wedge_wall_crack_port`.
`WEDGE_WALL_CRACK_BENCHMARK.json` conserve les RF, les quatre familles et les
contrôles numériques. Ce cas utilise une **fissure 1 × 0,75 mm**, un tube R=200 mm
et une paroi de 20 mm, un sabot d’exemple et 129 fréquences entre 3 et 5 MHz.
À 4 MHz, l’affinement simultané de la base et de la queue d’intégration modifie
le transfert d’environ 7,76e−5 en relatif ; l’affinement de projection de surface
le modifie de 1,70e−12. Le maximum d’écart de réciprocité indépendant des quatre
branches centrales est 1,22e−13. Ces valeurs concernent ces contrôles sur ce cas,
pas l’erreur totale ni une validation expérimentale.

**Périmètre :** une réflexion par branche aller ou retour sur le cylindre
principal idéal. Pas d’écho de fond en l’absence d’indication, pas de série de
rebonds, ni interaction répétée fissure–paroi, jonction du piquage, onde de
surface, champ uniforme près d’une caustique, couplant ou étalonnage instrument.
La recherche par graines n’est pas une preuve d’exhaustivité des trajets.
Cette extension est sélectionnable au poste opérateur par « Inclure les trajets
réfléchis sur la paroi intérieure (validation) ». Le total et les familles DD,
DR, RD, RR sont enregistrés avec leur RF et relus sans recalcul. Le JSON chargé
ouvre directement la relecture lorsqu’il contient des points.

`benchmark_wall_fullsize.py` vérifie le cas 6 × 3 mm à 4 MHz et affine la
projection 48 × 36 → 64 × 48 : variation relative 7,52e−12 du transfert total,
avec un DD inchangé. Résultat dans `WEDGE_WALL_FULLSIZE_CHECK.json`. Ce contrôle
ne constitue pas un contrôle large bande sur cette grande indication.

Le contrôle dans le navigateur utilise une indication 1 × 0,75 mm, 129 fréquences,
quatre captures, des événements souris, FR/EN et une réouverture JSON native.
Le dernier essai mesurait environ 9,9 s du geste à l’affichage après préparation
des opérateurs, et 4,5 minutes lors de leur première préparation hors ligne.
Ce mode ne démontre pas une cadence continue de palpage ou de RV. La préparation
sur une grande indication peut prendre plusieurs dizaines de minutes. La réserve
d’espace disque est protégée : un opérateur calculé reste utilisable même si sa
mise en cache est impossible. Il pourra alors devoir être recalculé.

La recherche vectorisée conserve toutes les graines, contrôles et équations du
calcul scalaire ; les branches incomplètement convergées reviennent au calcul
scalaire. Aucun RF interpolé ni coefficient de gain ajouté ne remplace le champ.

The reflected extension solves entry and inner-wall reflection together and
uses their coupled four-coordinate Fermat Hessian for spreading and phase.
SV and SH polarizations are transported globally. Reverse transport independently
recalculates steel-to-wedge coefficients: reciprocity compares the transpose,
not the complex conjugate, of the forward Green dyad. Plane image limits,
analytic derivatives, supercritical phase and finite-crack coherent DD/DR/RD/RR
composition are also checked. The stored benchmark is a 1 × 0.75 mm crack at
4 MHz centre frequency. This remains a one-bounce-per-crack-leg ray background
approximation, excludes the bare wall echo and crack–wall self-interaction,
and is available as a slow optional validation mode in the live operator.
The full-size 6 × 3 mm check is at 4 MHz only. The live broadband browser check
uses a 1 × 0.75 mm flaw and preserves all four recorded path-family waveforms
through native JSON restore. Warm motion-to-display latency remains around
9.9 s; this is not continuous or VR-rate scanning.


Le rapport HTML des points RF 3D utilise les courbes sauvegardées et leur
contexte acoustique propre, dont les vitesses et la masse volumique réellement
utilisées. Il ne substitue pas les événements du moteur scalaire. Le B-scan 3D
relit les enveloppes sauvegardées, à échelle mécanique fixe et par ordre des
points ; les fenêtres/familles absentes sont grises. La sélection d’une colonne
relit le point correspondant. Le chargement JSON natif ouvre directement cette
relecture. Les comparaisons automatiques de variantes encore scalaires sont
désactivées dans le mode 3D.

The 3D HTML report draws saved RF and its own recorded material/geometry/context,
without substituting scalar echoes or recomputing acoustics. The 3D review B-scan
uses saved envelopes at fixed mechanical scale, in record order, with grey for
unavailable windows/families. Scalar variant comparison is disabled in 3D mode.
