# État vérifié — twin manuel nozzle / Verified manual nozzle status

## Français

Le parcours numérique a été vérifié localement le 13 décembre 2026 : calcul des
références SDH, activation du profil, déplacement de sonde avec RF recalculé,
enregistrement du brut et de sa correction, sauvegarde JSON, reprise native,
relecture corrigée, changement FR/EN et rapport HTML contenant le profil.

Pour le reprendre : lancer Streamlit (`streamlit run app.py`), puis choisir
**Ouvrir le cas de test — RF et profil SDH**. Il contient une capture avec son
profil numérique actif. À l'étape 8, les choix Brut/Gain enregistré relisent les
valeurs sauvegardées sans nouveau calcul. À l'étape 7, le serveur recalcule le
RF à chaque pose validée. Les variations d'indication gardent le même profil
si la sonde, les matériaux et la source restent compatibles.

### Étalonnage numérique appliqué

- Références TT directes : cavités cylindriques élastiques Ø3 mm aux profondeurs
  5, 10 et 15 mm du bloc d'exercice déclaré 120×40×25 mm ; intégration axiale
  sur 10 mm. Même propagateur haute fréquence sous sabot et même force totale
  mécanique de 1 N que le scan. Ce n'est pas une fonction électrique mesurée.
- Loi de gain interpolée en dB selon les temps des pics des références. Cible
  mécanique choisie dans l'interface (100 pm par défaut) ; transfert signé
  documenté. Le transfert nul par défaut est une hypothèse numérique de même
  matériau/contact idéal, pas une mesure de transfert.
- Le gain opérateur existant (0–60 dB) agit sur le signal après correction,
  sans recalcul acoustique ni modification du brut. La fenêtre temporelle
  d’affichage suit les bornes de la porte et reste stable pendant le geste.
- Aucune extrapolation : les échantillons hors domaine des références sont
  absents du tracé corrigé. Le RF brut, son temps physique et sa phase sont
  conservés. Les valeurs après gain sont des pm équivalents, pas des %FSH.
- La lecture de distance est une distance **T équivalente** déduite des
  références, pas une distance géométrique unique pour les parcours mixtes L/T.
  La vitesse physique du matériau dans le solveur n'est pas modifiée.
- La sonde, les matériaux, la normalisation mécanique, la configuration source
  et la révision du moteur doivent correspondre. Un profil incompatible n'est
  pas appliqué. Chaque capture garde le profil et les corrections effectivement
  utilisés. La relecture ne réapplique pas le profil courant aux anciens points.
- Les profils scalaires antérieurs ne corrigent pas le RF élastique.

### Périmètre physique et limites

Modèle de recherche isotrope avec source mécanique interne (ponctuelle ou
ouverture cohérente rectangulaire), transmission locale idéalement soudée,
fissure rectangulaire finie 3D. Une réflexion intérieure par trajet peut être
activée. Ni écho de fond seul, jonction complète du piquage, profil géométrique
de soudure, bruit de grains, anisotropie, ni transducteur piézoélectrique complet.

La référence SDH utilise le noyau exact du cylindre infini avec approximation
de faisceau uniforme sur sa section et intégration des variations axiales.
Les corrections de diffusion par obliquité locale et les extrémités du trou
sont omises. Leur précision physique n'est pas établie par la seule convergence
numérique ; H1 atteint environ 20° d'obliquité locale dans le cas ponctuel.

Le V1 historique reste un atelier distinct : cette livraison ne revendique pas
sa qualification acoustique 3D ni une conformité normative de l'examen.
Il n'y a pas de validation expérimentale indépendante du nozzle complet.
L'exemple d'immersion P de Schmerr a été reproduit séparément ; ce n'est pas
une mesure de validation du nozzle sous sabot.

Les opérateurs préparés réduisent les temps de calcul, mais le premier calcul
peut prendre plusieurs minutes et les grandes indications/réflexions beaucoup
plus longtemps. La fluidité continue de type RV n'est pas démontrée.

### Contrôles

- 148 tests acoustiques ont passé le 13 décembre 2026.
- `node tools/check_elastic_calibration.js` : immutabilité du brut, cibles,
  interpolation, transfert, refus d'extrapolation et gardes de provenance.
- `python -m tools.check_elastic_calibration_browser` : parcours complet décrit
  ci-dessus, avec données calculées et serveur local.
- `python test_front_language.py` : régression FR/EN de l'interface existante.

Ces contrôles vérifient le fonctionnement numérique. Ils ne constituent pas une
qualification industrielle, une validation de couverture ou une décision
normative d'acceptation. Le cas livré est un **cas numérique de recherche à
manipuler**, pas un examen industriel qualifié.

## English

The numerical workflow was checked locally on 13 December 2026: compute SDH
references, enable the profile, move the probe and recompute RF, record raw RF
and its correction, save and natively restore JSON, replay the corrected record,
switch FR/EN and export an HTML report containing the saved profile.

Use **Open test case — RF and SDH profile**. Step 8 replays saved Raw/Saved gain
values without acoustic recalculation. Step 7 requires the running server for
new physical poses. Calibration uses matching direct TT elastic cylindrical
references and the crack engine's normalized 1 N wedge Green source. Gain is
interpolated in dB against reference clock times, without extrapolation.
Raw mechanical waveforms and phase remain unchanged. After-gain values are
mechanical-equivalent pm, not screen-height percentages or measured voltage.
The zero/velocity fit is a TT-equivalent distance readout, not a change to the
physical material model or a unique mixed-mode geometric path.

The factorized SDH model assumes section-uniform illumination. Hole ends and
local axial-obliquity scattering corrections are omitted. Numerical convergence
does not establish their physical accuracy. Full nozzle-junction/backwall/weld
response, grain noise, anisotropy, couplant and piezoelectric transducer response
are outside scope. Historical V1 training is a separate workbench and no 3D V1
or standards qualification is claimed. No independent complete-nozzle experiment
has been performed. This is a working numerical research case, not an
industrially qualified inspection or validated continuous VR interaction.
