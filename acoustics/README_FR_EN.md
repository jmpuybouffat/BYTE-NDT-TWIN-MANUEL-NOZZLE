# Interface élastique plane / Plane elastic interface

## Français

Cette brique résout les conditions aux limites des ondes longitudinales P (L),
transversales SV et SH dans des solides isotropes, homogènes, sans pertes.
Elle traite une surface libre ou une interface parfaitement soudée entre deux
solides. Elle n'est pas encore raccordée au calcul du nozzle dans Streamlit.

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
It is not yet connected to the Streamlit nozzle solver. Inputs use SI units,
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
