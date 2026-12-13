# Vérification du poste opérateur — 13 décembre 2026

Cas de test public, source mécanique sous sabot, RF élastique 3D direct.
La coupe dépliable sous l’A-scan utilise les paramètres du RF accepté pour la pose courante.
Les trajets centraux géométriques ne remplacent ni le champ calculé ni le RF de fissure finie.

Vérifié localement dans Streamlit :
- Douze comparaisons indépendantes Python/JavaScript : entrée sur cylindre, incidence,
  réfraction et temps ; variations axiale, azimutale et d’orientation.
- Trois mouvements réellement recalculés au navigateur : Z, azimut, orientation.
  Correspondance pose/RF/coupe ; effacement de la coupe en attente ; enregistrement bloqué.
- Déplacer ne crée pas de point ; clic Enregistrer crée exactement un point avec le RF courant.
- Relecture de chaque point, FR/EN avec conservation des enregistrements, aucune erreur navigateur.
- Calcul des trois références SDH, application du profil, gain sans modification du brut,
  sauvegarde/reprise JSON, relecture corrigée et rapport HTML avec profil enregistré.
- Garde de transaction : réponse obsolète rejetée ; priorité à la nouvelle pose.

Limites : coupe de projection avec écart hors plan affiché, trajets directs seulement,
source centrale représentative si ouverture répartie. L’aide révèle la position de la cible.
Le B-scan reste une succession de points enregistrés avec leur carte de positions ;
ce contrôle ne démontre ni couverture complète du profil de soudure, ni quatre examens
0°/45°/60°/70°, ni calibration électrique ou qualification expérimentale industrielle.

Outils reproductibles : tools/check_elastic_section.py,
tools/check_live_section_browser.py, tools/check_elastic_calibration_browser.py,
engine/test_elastic_transaction.js, tools/check_elastic_calibration.js.
Le bilan public doit être distingué du résultat local dans le JSON d’exécution.
