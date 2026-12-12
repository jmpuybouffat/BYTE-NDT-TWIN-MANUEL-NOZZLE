# Référence SDH sous sabot / Wedge-coupled SDH reference

`wedge_sdh_port.py` raccorde le noyau cylindrique élastique à la fonction de
Green transmise déjà utilisée par le moteur de fissure. Il fournit une
compliance mécanique par force totale de 1 N, en m/N, sans fonction électrique
inventée et sans correction scalaire réutilisée.

La référence est monostatique dans une seule famille directe : PP ou TT.
L'amplitude cylindrique exacte A/L est multipliée par l'intégrale axiale du
produit complexe des champs d'émission et de réception. Pour la base de
polarisation choisie, le facteur réciproque est -4πρc². La phase de propagation
est celle des trajets réfractés, calculés pour chaque point et chaque source.
La fréquence zéro est exclue ; les réponses large bande utilisent le synthétiseur
RF commun. Les trajets P et T ne sont pas assimilés à un simple retard ajouté.

## Hypothèses et limites

- Champ approximativement uniforme sur la section du trou, intégration des
  variations le long de l'axe : approximation factorisée du modèle SDH.
- Noyau de cylindre infini ; l'intervalle d'intégration du faisceau est fini.
  Les extrémités physiques et leurs échos ne sont pas calculés.
- Rayon central perpendiculaire à l'axe du SDH ; l'obliquité des rayons locaux
  est rapportée mais sa correction dans le noyau de diffusion n'est pas incluse.
- Propagation de haute fréquence, interface localement parfaitement soudée,
  sans couplant, retours de paroi, ni champ d'interaction trou-interface.
- La convergence de la quadrature ne valide pas ces approximations.
- Ce module n'active pas un profil dans l'application, ne calcule pas le V1 et
  ne constitue pas un étalonnage instrument qualifié.

## Exemple calculé

```sh
OPENBLAS_NUM_THREADS=1 python -m unittest acoustics.test_wedge_sdh_port
OPENBLAS_NUM_THREADS=1 python -m acoustics.benchmark_wedge_sdh_port \
  --output /chemin/WEDGE_SDH_REFERENCES.json
```

Exercice déclaré : acier 7850/5920/3240 SI, sabot 1050/2362.2/1100 SI,
source mécanique interne longitudinale à hauteur 8 mm, incidence choisie pour
45° T, fréquence centrale 4 MHz (3–5 MHz), trous Ø3 mm, intégration sur 10 mm.

| Trou | Profondeur mm | Parcours central acier mm | Pic mécanique pm / 1 N | Temps du pic µs |
|---|---:|---:|---:|---:|
| H1 | 5 | 7.071 | 22.831 | 11.357 |
| H2 | 10 | 14.142 | 12.671 | 15.748 |
| H3 | 15 | 21.213 | 6.951 | 20.075 |

Le raffinement axial 64→128 points change le spectre d'environ 3–6e-14 pour
ces cas. Le temps géométrique central rejoint le calcul analytique de Snell à
moins de 4e-15 µs. Le temps du pic contient la phase de diffusion ; il ne doit
pas être automatiquement identifié au trajet vers le centre du trou.
L'obliquité axiale locale maximale est respectivement 20.0°, 13.5°, 10.1°.
La précision physique de l'approximation factorisée reste donc à établir,
notamment sur H1 : un faible résidu numérique ne suffit pas à la démontrer.

Le rapport contient les trois RF et une loi de gain **candidate**, avec cible
mécanique 1 pm, normalisation, contextes et références de code. Il ne contient
aucune activation d'étalonnage dans le moteur opérateur. Les amplitudes ne sont
pas des pourcentages de hauteur d'écran.

# English

The module couples the exact infinite-cylinder same-mode backscatter kernel
to the same transmitted high-frequency wedge Green function used by the crack
engine. It returns mechanical compliance in m/N with normalized 1 N internal
longitudinal force excitation. Coherent axial integration is retained; no
invented electrical system function or scalar calibration is substituted.

Only one direct monostatic PP or TT family is computed. Factorization assumes
beam uniformity across the hole section. Finite-end scattering, local axial
obliquity corrections, cross-mode bistatic response, couplant and wall returns
are absent. Reported quadrature convergence is not physical validation.
The candidate gain law and three broadband references are not connected to
operator calibration or V1. Local axial obliquity reaches 20 degrees in H1,
so model validity requires further assessment despite numerical convergence.
