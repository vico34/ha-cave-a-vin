# Cave à vin — Home Assistant

Intégration personnalisée, en français, pour une cave. Aucun compte externe requis. Inventaire et historique réservés aux administrateurs Home Assistant.

## Installation depuis le Marketplace ou HACS

Tant que le dépôt n’est pas dans le catalogue par défaut, ajoutez-le comme **dépôt personnalisé** : `https://github.com/vico34/ha-cave-a-vin`, catégorie **Intégration**. Recherchez ensuite **Cave à vin**, téléchargez l’intégration et redémarrez Home Assistant. Configurez-la dans **Paramètres → Appareils et services → Ajouter une intégration**.

## Installation manuelle

1. Sur une instance de test, copier le dossier `custom_components/cave_vin_locale/` de l’archive dans le dossier de configuration de Home Assistant (`/config/custom_components/cave_vin_locale/` sur HA OS).
2. Redémarrer Home Assistant.
3. Ouvrir **Paramètres → Appareils et services → Ajouter une intégration → Cave à vin**.
4. Choisir éventuellement un capteur de température, un capteur d’humidité et une entité `light` ou `switch` existante. Reconfigurer l’intégration pour changer les entités plus tard.
5. Ouvrir **Cave à vin** dans la barre latérale avec un compte administrateur.

L’intégration ne pilote pas de thermostat ou d’humidificateur. Les capteurs sont affichés en direct depuis Home Assistant et l’éclairage est commandé manuellement. Un lecteur code-barres de type clavier peut remplir le champ ; la lecture caméra n’est pas incluse.

## Inventaire et catalogue

Créer une référence par cuvée et millésime, avec domaine, appellation, emplacement et code-barres facultatifs. Ensuite enregistrer ses entrées et ses sorties depuis le stock ; elles sont horodatées et peuvent recevoir une note. Une sortie supérieure au stock est refusée. Une référence à zéro reste consultable.

La recherche **Open Food Facts** est facultative et ne se fait qu’en appuyant sur le bouton. Seul le code-barres est transmis. Le catalogue peut suggérer un nom et une marque (à vérifier dans le champ domaine) ; il ne détermine pas le millésime. Un même code-barres peut correspondre à plusieurs millésimes. Une référence introuvable se saisit manuellement. Pas d’import ou de copie de catalogue Vivino.

Les données sont stockées localement par Home Assistant (`.storage/cave_vin_locale.<id de configuration>`). Conserver une sauvegarde Home Assistant ; ne pas modifier ce fichier à la main. Cette version ne propose pas encore l’édition des fiches ou l’export CSV.

Les évolutions envisagées sont listées dans la [feuille de route](ROADMAP.md).

## Vérification

```sh
uv run --no-project --python 3.14 --with pytest-homeassistant-custom-component --with home-assistant-frontend python -m pytest --asyncio-mode=auto -q
node --check custom_components/cave_vin_locale/frontend/panel.js
```
