# Valcorne · Personnage modulaire

Ouvrir assets/blender/personnage_modulaire.blend dans Blender. La vue de face est le modèle éditable. Le profil et le dos sont deux instances qui suivent les mêmes réglages.

## Changer le personnage

Dans l’arborescence, sélectionner « Base | RÉGLAGES ». Dans Propriétés de l’objet, dérouler Propriétés personnalisées. F12 lance le rendu de la planche.

- **coiffure** — 0 coupe courte, 1 cheveux en bataille, 2 chignon et tresse, 3 cheveux plaqués.
- **tenue** — 0 chemise avec ceinture, 1 costume et cravate, 2 manteau et écharpe.
- **lunettes**, **moustache**, **rides** et **tempes** activent des détails indépendants.
- **taille**, **corpulence**, **tete**, **largeur_visage** et **nez** ajustent les proportions.
- **sourire** varie de −1 à 1. **sourcils** règle leur inclinaison.

Pour voir les trois personnages, désactiver la collection « Angles • profil et dos » et activer « Exemples • à la place des angles » dans la vue et au rendu (icônes écran et appareil photo). Chaque exemple a ses propres réglages. Les couleurs se règlent dans les matériaux. Les variations de teinte par facette sont des matériaux distincts.

## Reproduire les planches

Le fichier Blender fonctionne seul. Pour régénérer les trois profils, modifier les couleurs et les options dans tools/personnages.json. Les couleurs sont des triplets hexadécimaux RVB. Garder les trois entrées dans le même ordre pour le cadrage. Le générateur utilise assets/blender/boulanger_studio.blend comme bibliothèque de géométrie et de lumière. Lancer depuis la racine du projet sur Mac.

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P tools/build_personnage_modulaire.py -- final
```

La commande remplace le fichier modulaire et les deux PNG. Enregistrer toute modification manuelle dans une copie avant de relancer. Le résultat est une étude statique. Vérifier les raccords du col, de la coiffure et des lunettes après un changement important des proportions. Les réglages Blender et les contours Freestyle sont propres à la scène de présentation.
