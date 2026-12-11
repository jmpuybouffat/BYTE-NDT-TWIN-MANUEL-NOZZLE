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
| Indication finie MF1 | Réponse directe scalaire existante | Loi élastique finie adaptée à la surface, polarisations, diffraction et domaine de validité |
| A-scan complet réfléchi/converti | Non raccordé | Réponse de l'indication → retour → ouverture de réception → synthèse cohérente |
| RV | Interface JS et guide d'essais fournis | Recalage, transport, matériel et latence à tester avec Fabien |

## Prochaine condition de passage / Next completion gate

Définir et vérifier la réponse élastique d'une indication plane finie, en
commençant par des cas analytiques comparables : incidence normale, limites
angulaires, dimensions, symétrie et phase. Préciser si l'on utilise une
approximation de Kirchhoff, une solution canonique de diffraction ou un
assemblage avec domaines de validité et recouvrements contrôlés. Les effets
ne doivent pas être ajoutés deux fois.

Ensuite, effectuer la somme cohérente des contributions aller/retour avec les
polarisations et les facteurs de réception. Un trajet ayant un temps de vol
ne doit pas être converti en écho d'amplitude arbitraire. Les résultats doivent
être conservés dans le même parcours de palpage, de variantes et de rapport.

Define and check a finite-plane elastic indication response against tractable
analytical cases: normal incidence, angular limits, dimensions, symmetry and
phase. State whether Kirchhoff, a canonical diffraction solution or a controlled
combination is used. Avoid double counting. Then combine outgoing/return paths,
polarizations and receiver factors coherently. A path time alone is not an echo
amplitude. Preserve the existing operator/replay/variation/report workflow.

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
