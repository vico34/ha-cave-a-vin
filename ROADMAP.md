# Feuille de route — Cave à vin

Ces pistes ne sont pas encore implémentées.

## Priorité 1 — Fiabiliser l’inventaire

- Modifier et archiver les fiches ; fusionner les doublons ; corriger une entrée ou une sortie par un mouvement inverse traçable.
- Ajouter recherche, filtres, tri, favoris, et opérations par lots avec aperçu avant confirmation.
- Importer et exporter en CSV ; proposer une sauvegarde JSON versionnée et une restauration vérifiée avec aperçu des conflits.
- Tester les mises à jour, la restauration, les accès simultanés et le parcours mobile.

## Priorité 2 — Mieux gérer la cave physique

- Gérer plusieurs caves, armoires, clayettes et casiers ; visualiser les places libres ; déplacer des bouteilles sans modifier le stock global.
- Autoriser le suivi par lot ou par bouteille selon le besoin ; garder l’identité d’une bouteille lors d’un transfert.
- Afficher les graphiques de température et d’humidité et proposer des alertes configurables : dépassement prolongé, capteur indisponible, porte ouverte. Ajouter une minuterie pour l’éclairage et une extinction automatique facultative.
- Exposer à Home Assistant des capteurs de stock et des actions d’inventaire pour les tableaux de bord et les automatisations.

## Priorité 3 — Référencement et dégustation

- Scanner les codes-barres avec la caméra ; reconnaître facultativement les étiquettes et faire confirmer domaine, cuvée et millésime avant enregistrement.
- Enrichir le catalogue local : photos, cépages, appellation, format, prix, source et provenance des données. Séparer le code produit du millésime.
- Ajouter fenêtre de garde, notes de dégustation, liste d’envies, rappels et statistiques de consommation.
- Proposer des imports depuis des exports de logiciels de cave, sans dépendre de leurs comptes ni d’API non documentées.

## Ensuite

- Profils lecture/gestion, audit des changements, interface accessible et traductions supplémentaires.
- QR codes ou NFC pour retrouver un casier ou une bouteille, sans déduire automatiquement un mouvement du scan.
