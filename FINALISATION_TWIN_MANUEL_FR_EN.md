# Finalisation du twin manuel nozzle / Manual nozzle twin completion

## Objectif conservé / Retained objective

Application de formation et d'étude d'un examen manuel d'un nozzle défini,
avec **réflexion, conversions L/T et diffraction**, palpage et A-scan synchronisés,
variations à pose fixe, relecture et rapport FR/EN, raccordement RV documenté.
Le développement analytique ne dépend pas de la disponibilité immédiate de moyens
expérimentaux. Les vérifications mathématiques et les essais physiques ont des
statuts distincts.

Training and numerical-study app for a defined manual nozzle examination,
including reflection, L/T conversion and diffraction, synchronized scanning,
fixed-pose variations, replay, bilingual reporting and documented VR integration.
Analytical development can proceed before experimental resources are available.
Mathematical verification and physical validation remain distinct.

| Élément / Item | État vérifié / Checked state | Condition restante / Remaining condition |
| --- | --- | --- |
| Geste, RF direct scalaire, points, JSON, FR/EN, rapport | Fonctionnel ; essais navigateur et dossier à six points relu | Conserver ce parcours lors de l'ajout du moteur élastique |
| Variations longueur et trois angles | Même pose/gain/porte, comparaison et restauration vérifiées | Appliquer les mêmes essais à la future réponse élastique de l'indication |
| Interfaces élastiques planes | Coefficients et flux P/SV/SH vérifiés | Transport et projection cohérents sur tous les trajets utiles |
| Tube cylindrique 3D et trajets entre deux points | Intersections, Snell, occultation, temps réciproques vérifiés | Jonction du piquage et périmètre du sabot à traiter |
| Référence SDH élastique | Solution cylindrique P/SV idéale, traction, énergie et convergence vérifiées | Couplage faisceau et géométrie SDH finie avant usage comme signal d'examen |
| Green et chaîne de réception | Contrôle indépendant sur une petite inclusion de densité faible | Ce cas ne remplace pas le manque de fusion/fissure |
| Indication finie MF1 | Kirchhoff élastique réciproque pour fissure ouverte ; lien en lecture seule avec le JSON, RF mécanique et variantes à pose fixe | Sonde/sabot réels, étalonnage compatible, correction uniforme de bord et raccordement au poste opérateur |
| Diffraction GTD | Référence SH 2D vérifiée contre Sommerfeld uniforme ; zones d’ombre visualisées | Coefficients de bord couplés P/SV et correction de recouvrement Kirchhoff pour fissure finie 3D |
| Hypothèse d’indication | Fissure ouverte à faces libres, transmission directe négligeable ; Born exclu de ce cas | Contraste faible Born conservé pour une autre famille d’inclusions |
| A-scan complet réfléchi/converti | Non raccordé | Réponse de l'indication → retour → ouverture de réception → synthèse cohérente |
| RV | Interface JS et guide d'essais fournis | Recalage, transport, matériel et latence à tester avec Fabien |

## Prochaine condition de passage / Next completion gate

La réponse de fissure ouverte finie est disponible sous une approximation de
Kirchhoff élastique réciproque. Les contrôles incluent référence normale,
polarisation, réciprocité, phase, zéros de diffraction et convergence de surface.
Le nouveau lien JSON reprend dimensions, position et trois angles de l'indication,
avec une force mécanique effective explicitement déclarée. Il fournit RF signé,
enveloppe et comparaison sur un même axe temporel, sans renormalisation par courbe.
Il ne modifie pas les captures et n'applique pas l'ancien étalonnage scalaire.

La prochaine condition est le raccordement sonde/indication/réception et la
construction de références compatibles pour V1, CAD/TCG et transfert, avant le
palpage élastique en direct. Le profil doit identifier le moteur, la sonde, les
matériaux et les hypothèses. Un changement de moteur ne doit pas rendre valide
un ancien profil par simple conservation de ses valeurs. Réflexions multiples,
jonction du nozzle et diffraction uniforme de bord restent à traiter selon un
périmètre publié. Ne pas ajouter deux fois les mêmes contributions.

The reciprocal elastic open-crack Kirchhoff approximation is now linked read-only
to dossier geometry and indication dimensions/angles. Signed mechanical RF,
envelope and fixed-pose comparisons retain one common clock and absolute scale.
This effective-force research calculation does not modify recorded captures or
apply scalar calibration. Next: connect the actual source/reception model and
matching V1/DAC/TCG/transfer references before live elastic scanning. Profile
provenance must include model, probe, materials and assumptions; preserving old
numeric settings is not sufficient compatibility. Multiple reflections, nozzle
junction and uniform edge diffraction require further bounded work.

## Présentation / Presentation status

La version opérateur actuelle démontre le trajet direct scalaire. Les références
élastiques sont disponibles dans la partie Recherche acoustique. La présence de
ces références n'autorise pas à annoncer que le signal du nozzle comprend déjà
les trois effets. L'objectif de finalisation reste le raccordement élastique
ci-dessus ; aucune réduction tacite à une démonstration scalaire n'est retenue.

Current operator RF demonstrates scalar direct propagation. Elastic reference
cases are available in Acoustic Research. Their presence does not mean all
three effects are already included in nozzle RF. Completion still requires
the elastic integration above; the objective has not been silently reduced to
scalar demonstration.
