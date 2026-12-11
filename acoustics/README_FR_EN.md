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
