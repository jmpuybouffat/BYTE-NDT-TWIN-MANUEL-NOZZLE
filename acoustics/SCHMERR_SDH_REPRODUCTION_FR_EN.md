# Reproduction SDH de Schmerr / Schmerr SDH reproduction

Les fonctions Python de `schmerr_sdh.py` reproduisent les équations des scripts
MATLAB fournis par l'utilisateur : `SDH_PE_MM`, `I_MGbeam`, `MGbeam`,
`gauss_c15`, `exp_systf`, `FourierT`, `IFourierT`, `Wiener_filter`, `A_SDH`.
La séparation cylindrique P/SV utilise notre solution indépendante
`cavity_cylinder.py`. Elle concorde avec les formules de `A_SDH_Psep.m` et
`A_SDH_Ssep.m` à mieux que 4.3e-8 en erreur complexe relative aux points de
contrôle acier Ø3 mm à 4/5 MHz. MATLAB n'a pas été exécuté dans cet environnement.

## Exécution

```sh
OPENBLAS_NUM_THREADS=1 python -m unittest acoustics.test_schmerr_sdh
OPENBLAS_NUM_THREADS=1 python -m acoustics.benchmark_schmerr_sdh \
  --data-dir /chemin/vers/les/fichiers/mat \
  --output-dir /chemin/vers/les/resultats
```

Entrées requises : `SDH_ref.mat` (`t_ref`, `ref`) et `SDH_flaw_1.mat`
(`texp`, `vexp`). Les données expérimentales originales ne sont pas incluses
ici. Le programme conserve leurs empreintes SHA256 dans son rapport JSON et
produit un graphique PNG/PDF. Les temps sont en µs, fréquences en MHz,
longueurs en mm, tensions en V. Le matériau `Solid` utilise kg/m³ et m/s ;
les densités sont converties explicitement pour les équations source.

## Résultat de la reproduction

Cas fourni : trou Ø1 mm, onde P, incidence normale eau/solide, sonde plane
Ø12.7 mm, trajet eau 50.8 mm, trajet solide 25.4 mm, solide
2750 kg/m³, VL=6416 m/s et VT=3163 m/s.

- Faisceau à 15 gaussiennes, intégrale du **carré complexe**, pas du module carré.
- Variation relative de l'intégrale 500→1000 points : environ 4.61e-6.
- Pic mesuré : 0.022452 V ; prédiction élastique : 0.0238366 V, soit +0.520 dB.
- Erreur relative sur le module de l'amplitude déconvoluée : environ 9.92 %
  dans la bande où le noyau dépasse 20 % de son maximum. Ce seuil est un choix
  de diagnostic, pas un critère normatif ni une validation industrielle.
- Le décalage `c_shift(vt,700)` du script donne un signal décalé des données
  fournies. Le rapport conserve ce résultat littéral. Le meilleur décalage
  diagnostique supplémentaire est de 295 échantillons ; il n'est pas appliqué
  silencieusement et ne valide pas les temps de vol. Retirer le décalage
  circulaire de 700 rapproche les fenêtres mais n'établit pas à lui seul un
  repérage temporel physique.
- Après réalignement diagnostique seulement, corrélation 0.989 et erreur
  relative de forme/amplitude 0.170. Aucune normalisation libre d'amplitude.

Les sept tests vérifient la convention FFT, le champ gaussien par une formule
indépendante simplifiée à incidence normale, la réduction de l'intégrale de
Struve, l'intégrale complexe et son raffinement, la régularisation, le contrôle
de grille et la limite homogène de l'extension solide/solide.

`bonded_beam` utilise séparément les coefficients complexes P→P et P→SV du
solveur d'interface élastique, avec vitesse et angle propres à la branche.
C'est un champ paraxial à contact idéalement soudé, pas un modèle de couplant.
Il est vérifié dans la limite de milieux identiques et pour une branche SV
propagative avec conversion P évanescente. Le trajet complet sous sabot,
les références de gain appliquées au moteur de scan et le nozzle ne sont pas
validés par ces tests et ne sont pas raccordés par ce module.

# English

Python reproduction of the supplied immersion SDH measurement example, using
15 Wen–Breazeale Gaussian terms (1990, Computational Acoustics vol.2,
pp.181–196), the complex squared beam integral, measured system-function
extraction and Wiener deconvolution. Original MATLAB scripts were not executed.
The independent cylindrical solution agrees with the supplied P/SV separation
formulas at the checked 4/5 MHz steel cases (relative complex difference <4.3e-8).

The supplied Ø1 mm P-wave immersion example predicts a 0.0238366 V peak versus
0.022452 V measured (+0.520 dB). Deconvolved scattering-magnitude discrepancy
is about 9.92% where the measurement kernel exceeds 20% of its peak. This is a
diagnostic band, not a normative acceptance criterion. Literal 700-sample
circular shift from the source script does not align the supplied records.
Any best-shift correlations are labelled diagnostic, not flight-time validation.

The additional `bonded_beam` applies local elastic solid/solid P→P or P→SV
coefficients to a paraxial Gaussian branch. Ideal bonded contact is assumed;
there is no couplant model. Homogeneous and critical-angle checks do not
validate the complete wedge-coupled nozzle or connect operator calibration.
