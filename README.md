# Valcorne — Le Congrès Perpétuel

> *« L'histoire est une boucle. Allez-vous avoir le courage d'aller dans l'inconnu ? »*

RPG d'enquête systémique à boucle temporelle développé sous **Godot 4**.

## Fonctionnalités
- **7 quartiers jouables** reliés par le Métro (`Esplanade Centrale`, `Palais Législatif`, `Archives Nationales`, `Tour de Presse`, `État-Major`, `Gare Centrale`, `Salle des Horloges`).
- **84 énigmes interconnectées & 84 indices** sans aucun clic gratuit :
  - **74 mini-jeux interactifs** répartis sur 7 mécaniques (`keypad`, `deduction`, `compare`, `tape`, `crossword`, `sequence`, `tuner`).
  - **5 Duels Rhétoriques** (dont le Duel Inversé du Veilleur).
  - **5 Synthèses** dans le Carnet de Persistance.
- **Horloge souple (08h00 → 00h00)** avec créneaux horaires actifs, teinte lumineuse dynamique, 10 événements majeurs et reset automatique à minuit.
- **Mémoire Résiduelle (0 à 5)** par PNJ, **Contre-mesures adaptatives des Correcteurs**, journal moral et **Double Bilan** final.
- **Audio complet** : 4 boucles musicales contextuelles (matin, soir, duel, Salle des Horloges) + 9 bruitages WAV (générateur reproductible dans `tools/generate_audio.py`).
- **Menu Pause, Paramètres, Crédits, 3 emplacements de sauvegarde** et préconfigurations d'export (`macOS`, `Windows`, `Web`).
- **Galerie 3D** des 15 personnages riggés/animés (`scenes/galerie_personnages.tscn`, lancer avec `F6`).

## Commandes
- `ZQSD` / `Flèches` : Déplacer l'Archiviste
- `E` / `Espace` : Interagir / Parler
- `Tab` : Carnet de Persistance & Graphe des 84 Énigmes
- `M` : Plan du Métro
- `Échap` : Menu Pause / Fermer la fenêtre active

## Lancer le projet
1. Ouvrir `project.godot` dans **Godot 4**.
2. Appuyer sur `F5` pour lancer `scenes/main.tscn` (ou `F6` sur `scenes/galerie_personnages.tscn` pour la galerie 3D).
3. Pour régénérer les pistes audio WAV : `python3 tools/generate_audio.py`.
