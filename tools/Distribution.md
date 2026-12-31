# Valcorne — Distribution 3D

Ouvrir `assets/blender/distribution.blend`. Chaque collection contient une instance du même squelette et deux maillages pondérés (volumes et traits). L’armature Valcorne et les quatre actions sont partagées. Modifier les clés d’une action agit donc sur tous les interprètes. Pour une exception, dupliquer l’action avant de l’éditer.

## Lecture dans Blender

La barre d’espace lance la lecture à 24 images par seconde. Les repères délimitent les pistes de l’éditeur NLA. Chaque dernière image répète la première pour fermer le cycle.

| Action | Images | Durée |
| --- | --- | --- |
| Idle · repos | 1 à 49 | 2 s |
| Walk · marche | 50 à 74 | 1 s |
| Run · course | 75 à 91 | 2/3 s |
| Talk · discussion | 92 à 140 | 2 s |

Les cycles se jouent sur place. Root reste au sol. Le bassin, la colonne, la poitrine, le cou, la tête, la mâchoire, les deux chaînes de bras et de jambes et le support Carry forment avec Root les 20 os. Carry stabilise la tasse, le carnet et la caisse avec les mains concernées. Les doigts et les yeux sont fixes. La mâchoire simule la parole sans synchronisation sonore. Les bas de manteau suivent les cuisses sans simulation de tissu.

Pour voir les os, activer les superpositions et sélectionner le Rig du personnage dans l’arborescence. Pour les couleurs du mode solide, choisir Attribut. F12 rend l’ensemble en studio.

## Godot

Ouvrir `scenes/galerie_personnages.tscn` et lancer la scène avec F6. Flèches gauche et droite pour les cinq groupes, touches 1 à 4 pour les actions, espace pour la pause, glisser pour tourner, R pour recentrer. La campagne et ses sprites restent indépendants de cet atelier. Chaque GLB de `assets/models/characters` est autonome. Les fichiers .import utilisent `tools/import_personnage.gd` pour activer les couleurs par sommet et les boucles. Conserver ces fichiers lors des réimports.

| Fichier GLB | Personnage |
| --- | --- |
| archiviste | Joueur en veste bleue, registre et lunettes |
| correcteur | M. Vermeer, correcteur_vermeer |
| gardien | Le Veilleur |
| general | Général Hector Vane, general_vane |
| ministre | Armand Delcour, ministre_delcour |
| directeur | Directeur du protocole |
| vigile | Sébastien Kael |
| boulanger | Henri, patron du café |
| claire_moreau | Rédactrice en chef |
| medecin | Médecin |
| epicier | Épicier |
| voyageuse | Voyageuse en manteau turquoise |
| leo_marchand | Guichetier de la gare |
| etudiant | Étudiant |
| base | Mannequin |

La première variante turquoise du mannequin est devenue la voyageuse. Le joueur reprend la fiche individuelle de l’Archiviste. Les quatre rôles sans entrée dans npcs.json restent disponibles dans la galerie.

## Régénération

Les paramètres et les costumes sont dans `tools/distribution/casting.py` et `models.py`. Les poids et les actions sont dans `rig.py`. Le modèle du boulanger et le générateur du mannequin servent de bibliothèque. Le mode final remplace la distribution, les planches et les GLB. Enregistrer les retouches manuelles dans une copie avant régénération.

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 -P tools/build_distribution.py -- final
godot --headless --import
godot --headless --script tools/verify_distribution.gd --quit-after 120
```

Le contrôle attend 15 modèles, quatre boucles par modèle, 20 os de repos identiques et 25 poses échantillonnées par boucle. Les angles extrêmes et les vêtements superposés méritent un contrôle visuel après chaque changement de proportions.

