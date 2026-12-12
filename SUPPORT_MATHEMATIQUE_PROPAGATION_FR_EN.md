# Propagation et calcul différentiel / Propagation and differential calculus

## Français

Ce support relie les équations aux modules du twin. Il distingue les équations
physiques, leurs approximations et les calculs effectivement raccordés au signal.
Il ne décrit pas le moteur scalaire direct comme un solveur élastique complet.

### 1. Du déplacement à la contrainte

Le déplacement d'un point matériel est un champ vectoriel $\mathbf u(\mathbf x,t)$.
Sa dérivée temporelle est la vitesse de la matière ; elle ne doit pas être
confondue avec la vitesse de propagation de l'onde.

$$\boldsymbol\varepsilon=\frac12\left(\nabla\mathbf u+(\nabla\mathbf u)^T\right),
\qquad \boldsymbol\sigma=\lambda\,\mathrm{tr}(\boldsymbol\varepsilon)\mathbf I+2\mu\boldsymbol\varepsilon.$$

Les dérivées spatiales décrivent les déformations locales. Cette loi suppose un
solide linéaire isotrope, de petites déformations et des constantes homogènes.
Les paramètres sont la masse volumique $\rho$ et les coefficients de Lamé
$\lambda,\mu$. La lettre $\lambda$ désigne ici un coefficient élastique ; la
longueur d'onde sera notée $\Lambda$ pour éviter la confusion.

Le **tenseur d'élasticité** a une fonction constitutive :
$\sigma_{ij}=C_{ijkl}\varepsilon_{kl}$. Il décrit comment les propriétés
mécaniques d'un matériau transforment une déformation en contraintes. Dans un
matériau anisotrope, la réponse dépend également de la direction et de la
polarisation. Dans le modèle isotrope présent,
$\mu=\rho c_T^2$ et $\lambda=\rho(c_L^2-2c_T^2)$.

Le **sabot et la pièce possèdent chacun leur tenseur d'élasticité et leur masse
volumique**. Leurs tenseurs ne sont pas additionnés : les champs sont reliés par
les conditions aux limites de leur interface et sa normale locale. Les propriétés
des deux milieux et l'incidence déterminent transmission, réflexion et conversion.
Le contact actuel est idéal entre deux solides ; un film de couplant demanderait
une couche et des conditions de transmission supplémentaires.

Le **tenseur de Green** joue un autre rôle : il propage la réponse à une force
entre une source et un récepteur, pour le milieu et les conditions aux limites
retenus. En fréquence, $u_i(\mathbf x,\omega)=G_{ij}(\mathbf x,\mathbf y,\omega)
F_j(\omega)$ pour une force ponctuelle. La pièce n'est donc pas réduite à un
tenseur : sa géométrie, ses surfaces, les indications et les propriétés du matériau
participent ensemble à la réponse acoustique. Les retours de toutes les parois du
nozzle ne sont pas encore inclus dans le modèle couplé actuellement disponible.

### 2. Conservation de la quantité de mouvement : équation de Navier

Sans force volumique :

$$\rho\,\frac{\partial^2\mathbf u}{\partial t^2}
=(\lambda+\mu)\nabla(\nabla\cdot\mathbf u)+\mu\nabla^2\mathbf u.$$

C'est un système d'équations aux dérivées partielles. Dans un milieu homogène,
la séparation en potentiels longitudinal et transversal fait apparaître :

$$c_L=\sqrt{\frac{\lambda+2\mu}{\rho}},\qquad c_T=\sqrt{\frac\mu\rho},
\qquad \Lambda=\frac c f.$$

À 4 MHz et $c_T=3240$ m/s, $\Lambda_T=0{,}81$ mm. L'onde L déplace la matière
parallèlement à sa direction de propagation ; les ondes T la déplacent
perpendiculairement. Deux polarisations transversales sont possibles.

### 3. Onde harmonique, phase et équation de Helmholtz

Avec la convention $\exp(i\mathbf k\cdot\mathbf x-i\omega t)$, une dérivée
temporelle devient une multiplication par $-i\omega$. Un déplacement complexe
représente amplitude et phase ; le déplacement physique est sa partie réelle.
Pour une composante scalaire homogène :

$$\nabla^2U+k^2U=0,\qquad k=\frac{\omega}{c}.$$

La fonction de Green sortante en espace libre est
$G(\mathbf x,\mathbf y)=\exp(ikr)/(4\pi r)$, avec
$(\nabla^2+k^2)G=-\delta$ et $r=|\mathbf x-\mathbf y|$.
Green désigne ici une solution fondamentale de l'opérateur, pas une équation
acoustique supplémentaire. En élasticité, la solution fondamentale est tensorielle.

### 4. Interface : continuité, réflexion et conversions

À une surface libre, $\boldsymbol\sigma\mathbf n=0$. À une interface parfaitement
soudée, déplacement et traction sont continus. Ces conditions couplent L et SV.
SH est défini perpendiculairement au plan local d'incidence et se découple dans
le cas d'une interface plane isotrope.

La conservation du nombre d'onde tangentiel donne la loi de Snell :

$$\frac{\sin\theta_i}{c_i}=\frac{\sin\theta_j}{c_j}.$$

Pour une onde T incidente susceptible de produire une onde L :

$$\theta_{\mathrm{critique}}=\arcsin(c_T/c_L).$$

Exemple déclaré, non certificat matière : $c_L=5920$, $c_T=3240$ m/s,
$\theta_{\mathrm{critique}}\simeq33{,}18^\circ$. À 45° sur une surface libre
plane, la composante L convertie est évanescente : elle influence les conditions
aux limites, mais ne constitue pas un rayon L propagatif transportant de
l'énergie normale moyenne. L'absence de rayon L ne signifie pas l'absence de
champ L près de l'interface.

Les coefficients d'amplitude complexes doivent être associés à leurs bases de
polarisation. Une inversion du signe d'une base modifie le signe du coefficient,
sans changer le déplacement physique. Le carré d'un coefficient de déplacement
n'est pas, à lui seul, une fraction d'énergie en conversion de mode.

Le flux normal moyen est obtenu à partir de la contrainte et de la vitesse :

$$\langle S_n\rangle=-\tfrac12\operatorname{Re}
\left[(\boldsymbol\sigma\mathbf n)\cdot\mathbf v^*\right].$$

Le modèle d'interface utilise ce flux pour vérifier le bilan sans pertes.

### 5. Géométrie cylindrique et approximation de rayon

Pour le tube d'axe Z, une intersection satisfait
$(x_0+s d_x)^2+(y_0+s d_y)^2=R^2$. C'est une équation quadratique en $s$.
La plus proche racine positive admissible détermine l'impact. La normale locale
est radiale ; son signe dépend de la paroi interne ou externe.

Le trajet est exact pour cette géométrie cylindrique. Employer à chaque impact
les coefficients d'une interface plane constitue néanmoins une **approximation
locale de haute fréquence**. Le calcul du faisceau et de sa divergence, des
caustiques et de la réception ne découle pas de la seule intersection des rayons.
Le temps d'un trajet multimode est $\tau=\sum_j\ell_j/c_j$.

En 3D, une onde T incidente est projetée sur SV et SH au plan local d'incidence,
puis recombinée dans le repère global après réflexion. Ce changement de base
est nécessaire : la polarisation ne se réduit pas à une étiquette T fixe.

### 6. Intégrales de surface et discrétisation

Une représentation scalaire peut s'écrire, avec une convention cohérente de
normale :

$$U(\mathbf x)=\int_S\left[G\,\partial_nU-U\,\partial_nG\right]dS.$$

Dans le noyau direct actuel, une approximation d'optique physique de Kirchhoff
fournit les contributions de la surface éclairée. Les sommes numériques
approchent les intégrales sur l'ouverture et l'indication :

$$\int_S F\,dS\simeq\sum_j F_j\Delta S_j.$$

Les facteurs de phase et de directivité doivent être conservés. Une surface
plane, une inclusion, un bord ou une pointe n'ont pas automatiquement la même
loi de diffusion. Nommer Born ou GTD ne suffit pas à les avoir implémentés.

### 7. Spectre, RF et enveloppe

Le transfert complexe est multiplié par le spectre d'excitation déclaré :

$$s_a(t)=\int_0^\infty H(f)E(f)\exp(-i2\pi ft)\,df.$$

Le RF signé est $\operatorname{Re}(s_a)$ ; son redressement est
$|\operatorname{Re}(s_a)|$ ; l'enveloppe analytique est $|s_a|$.
Ces trois vues ne sont pas trois mesures différentes. La somme cohérente
précède le calcul d'enveloppe. Les amplitudes actuelles restent relatives au
modèle et à son excitation ; elles ne sont pas des tensions instrumentales.

### 8. TFM et voxels

Pour chaque point et chaque couple émetteur/récepteur, la TFM évalue les signaux
FMC aux temps des trajets supposés, puis les somme de manière cohérente.
Un trajet LL n'est pas interchangeable avec LT, TL ou TT. Les retards alignent
les contributions ; un éventuel traitement de phase doit rester explicite.

Un voxel est un élément de volume. Il faut préciser sa grandeur : amplitude de
reconstruction, pression, intensité, etc. Une amplitude TFM n'est pas directement
une énergie réfléchie. La présente application manuelle ne constitue pas une
reconstruction TFM.

### 9. Vérification analytique et numérique

Les contrôles accessibles sans équipement lourd comprennent : solutions à
incidence normale, Snell, continuité de traction/déplacement, bilan d'énergie,
réciprocité, symétries, limites critiques, superposition cohérente et convergence
spatiale/fréquentielle. Deux codes indépendants apportent un contrôle utile
seulement si leurs hypothèses et implémentations sont réellement indépendantes.

La convergence confirme la stabilité d'une approximation numérique. Elle ne
supprime pas l'erreur du modèle physique et ne remplace pas une comparaison
expérimentale. Des essais futurs pourront donc confronter des prédictions déjà
vérifiées mathématiquement, au lieu de conditionner chaque étape de développement.

### 10. État de raccordement

- Signal opérateur : intégration directe scalaire large bande, calibrations SDH
  du même modèle, relecture et variantes à pose fixe.
- Interfaces élastiques : coefficients L/SV/SH vérifiés, module indépendant.
- Tube 3D : intersections, polarisations, phases et fractions d'énergie des
  branches ; approximation locale plane, indépendante du signal opérateur.
- À compléter : jonction, interaction élastique avec l'indication, étalement du
  faisceau, retour/réception et raccordement des trajets convertis à l'A-scan.

## English

### Differential calculus and the model

Small-strain isotropic elasticity relates displacement gradients to strain and
stress. Momentum conservation gives Navier's vector PDE shown above. Longitudinal
and transverse potentials yield $c_L=\sqrt{(\lambda+2\mu)/\rho}$ and
$c_T=\sqrt{\mu/\rho}$. Particle velocity is a time derivative of displacement;
it is distinct from wave speed. Wavelength is denoted $\Lambda$ to distinguish
it from the Lamé parameter $\lambda$.

Harmonic time dependence converts time derivatives to $-i\omega$ and leads to
Helmholtz equations in homogeneous regions. The outgoing scalar Green function
is $e^{ikr}/(4\pi r)$; the elastic Green function is a tensor.

The **elasticity tensor** is constitutive: $\sigma_{ij}=C_{ijkl}\varepsilon_{kl}$.
It specifies how material stiffness converts strain into stress; anisotropic
response also depends on direction and polarization. The wedge and specimen each
have their own elasticity tensor and density. Their fields are coupled by interface
conditions and the local surface normal, rather than by adding the tensors.
The current contact is ideal between solids; a couplant film needs another layer.

The **Green tensor** propagates a force response between source and receiver for
the material and boundary conditions retained. Geometry, surfaces and indications
also determine the response: the specimen is not just a material tensor. Complete
nozzle-wall returns are not yet included in the currently coupled model.

### Boundary conditions and modes

Free surfaces have zero traction. Welded interfaces enforce displacement and
traction continuity. Tangential wavenumber conservation gives Snell's law.
P/L and SV are coupled; SH decouples at an isotropic planar interface. Beyond
the SV-to-P critical angle, the converted P field is evanescent and has no
individual mean normal energy flux. It can still affect reflection phase.
Energy fractions require flux and polarization factors, not merely squared
displacement coefficients. The coefficient sign depends on the polarization basis.

The 3D cylindrical ray module finds exact geometric intersections and resolves
transverse displacement into local SV/SH bases. Applying planar reflection
coefficients on curved walls is a local high-frequency approximation. It does
not supply beam spreading, caustic corrections, flaw scattering or receiver
integration. Multimode travel time is the sum of segment lengths divided by
their respective mode speeds.

### Integration, RF, TFM and verification

Surface quadrature retains coherent phase and directivity. The present operator
solver uses scalar Kirchhoff physical optics on finite illuminated surfaces.
This does not implement all Born/GTD or elastic scattering solutions.
Frequency integration of transfer times excitation gives the analytic signal;
its real part is RF, absolute real part is rectified RF, and complex modulus is
the envelope. Sum coherent contributions before envelope detection.

TFM aligns FMC contributions using explicit assumed paths and modes. A voxel
is a volume element whose physical or reconstructed quantity must be specified.
TFM amplitude is not directly reflected energy. The manual app is not a TFM
reconstruction.

Analytical/numerical checks include normal-incidence limits, Snell, boundary
continuity, energy balance, reciprocity, symmetry, critical angles, coherent
superposition and quadrature convergence. These can be developed without
expensive experiments. They establish mathematical consistency under stated
assumptions; future measurements assess agreement with real specimens.

The operator A-scan remains scalar and direct. Elastic interface coefficients
and 3D main-pipe ray branches are separate research modules. Junction physics,
elastic flaw response, beam spreading and converted-path reception remain to
be connected before claiming a complete elastic nozzle model.

## Approfondissement : dérivées d'un temps de vol / Travel-time derivatives

Pour une seule réflexion sur un cylindre, on paramètre le point d'impact par
l'abscisse curviligne $u$ et la coordonnée axiale $z$ :

$$\mathbf q(u,z)=(R\cos(u/R),R\sin(u/R),z),\qquad
\tau(u,z)=\frac{|\mathbf q-\mathbf S|}{c_1}+\frac{|\mathbf q-\mathbf F|}{c_2}.$$

Les vitesses sont ici exprimées en mm/µs pour obtenir un temps en µs. Une
solution de rayon réfléchie est un point stationnaire :

$$\partial_u\tau=0,\qquad\partial_z\tau=0.$$

Si $\mathbf e_1=(\mathbf q-\mathbf S)/L_1$ et
$\mathbf e_2=(\mathbf q-\mathbf F)/L_2$, alors

$$\nabla_{\mathbf q}\tau=\mathbf e_1/c_1+\mathbf e_2/c_2,$$

$$H_{\mathbf q}=\frac{I-\mathbf e_1\mathbf e_1^T}{c_1L_1}
+\frac{I-\mathbf e_2\mathbf e_2^T}{c_2L_2}.$$

Le gradient dans les coordonnées de surface est $J^T\nabla_{\mathbf q}\tau$.
La Hessienne sur la surface comprend aussi le terme de courbure
$\nabla_{\mathbf q}\tau\cdot\partial_{uu}\mathbf q$ ; le négliger reviendrait
à remplacer la géométrie cylindrique par un plan pour la recherche du trajet.
L'annulation du gradient impose la conservation de la lenteur tangentielle,
donc Snell, y compris lorsque $c_1\ne c_2$.

Le code vérifie ensuite que les segments restent dans la matière. Une solution
stationnaire qui traverse l'alésage n'est pas un trajet admissible du solide.
Enfin, un temps de vol admissible n'est pas une amplitude reçue : il reste à
calculer l'émission, l'interaction avec l'indication et la réception.

For one cylindrical reflection, stationary travel time is expressed in arc
length and axial coordinates. The analytic surface gradient enforces Snell;
the surface Hessian includes a curvature term in addition to the Cartesian
Hessian. A damped Newton method locates stationary points. Bore-occluded
solutions are rejected. Admissible travel times alone do not determine received
amplitude; radiation, flaw scattering and reception remain separate calculations.

## Référence élastique du cylindre / Elastic cylindrical reference

Pour une cavité infinie, les potentiels satisfont deux équations de Helmholtz.
Leur développement angulaire en $e^{in\theta}$ transforme les conditions de
traction libre en systèmes 2×2. Avec $x_P=k_Pa$, $x_S=k_Sa$, les colonnes de
traction, divisées par $\mu/a^2$, contiennent :

$$T_n(Z)=\begin{pmatrix}
(2n^2-x_S^2)Z_n(x_P)-2x_PZ_n'(x_P)&2in[x_SZ_n'(x_S)-Z_n(x_S)]\\
2in[x_PZ_n'(x_P)-Z_n(x_P)]&(x_S^2-2n^2)Z_n(x_S)+2x_SZ_n'(x_S)
\end{pmatrix}.$$

On emploie J pour l'onde régulière incidente et H¹ pour les ondes sortantes.
Le contrôle de traction cartésien est indépendant de l'assemblage de cette
matrice. La matrice reliant ondes cylindriques entrantes/sortantes doit conserver
le flux ; cette propriété est vérifiée numériquement. Le diagramme angulaire
illustre le couplage élastique et la diffraction, sans décomposer arbitrairement
la réponse totale en trois amplitudes additionnées.

For an infinite circular cavity, angular harmonics turn coupled elastic free
tractions into 2×2 systems using regular Bessel and outgoing Hankel functions.
Independent Cartesian differentiation checks surface traction; flux conservation
checks the incoming/outgoing cylindrical scattering matrix. Angular amplitudes
show conversion and diffraction within one boundary solution, rather than adding
three arbitrary independent effect amplitudes.
