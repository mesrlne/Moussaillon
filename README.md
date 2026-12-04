![Moussaillon, l'école des pirates](Docs/banniere.webp)

# Moussaillon, l'école des pirates

Escape game coopératif pour 2 joueurs sur mobile, en vue à la première personne.
Unity 6 (URP), Netcode for GameObjects, Unity Relay, Sessions et Remote Config.

<!-- Vidéo : sur github.com, éditer ce fichier et glisser ici l'extrait (moins de 10 Mo) -->

<!-- Captures : remplacer par les vraies images
<p>
  <img src="Docs/captures/menu.png" width="24%">
  <img src="Docs/captures/ile.png" width="24%">
  <img src="Docs/captures/quiz.png" width="24%">
  <img src="Docs/captures/badges.png" width="24%">
</p>
-->

## Le jeu

Deux moussaillons doivent réussir les épreuves de l'école des pirates pour embarquer sur leur premier navire :

1. **Le quiz** : vrai ou faux sur les pirates, avec des buzzers. Les questions viennent d'un serveur (Remote Config).
2. **L'épreuve sportive** : des défis faits en vrai avec l'**accéléromètre** du téléphone : sauter, secouer, rester immobile.
3. **La carte au trésor** : gameplay asymétrique. Un joueur est à la vigie avec la carte et guide l'autre, qui fouille les cachettes.
4. **La fin** : les deux joueurs embarquent, puis une cinématique montre le bateau qui part au large.

Il y a aussi 3 niveaux de difficulté et 6 badges à collectionner.

## Ce que montre le projet

- **Multijoueur en ligne** : un joueur héberge la partie, l'autre la rejoint avec un code de partie. Unity Relay fait passer la connexion, sans serveur à louer ni port à ouvrir.
- **L'hôte décide de tout** : les clients envoient leurs actions par RPC, l'hôte valide (réponses, objectifs, badges) et renvoie le résultat par RPC ou NetworkVariable.
- **Capteurs** : détection des sauts, des secousses et de l'immobilité à partir de l'accéléromètre.
- **Contenu modifiable à distance** : les questions du quiz sont en JSON dans Unity Remote Config.
- **Personnages et décors générés par code** : les modèles 3D et leurs animations sont créés par des scripts Python pour Blender (`Tools/Blender`).

## Organisation

```
Assets/_Project/
  Scenes/      01_Menu (connexion), 02_Ile (le jeu)
  Scripts/
    Controles/    lecture des entrées (clavier/souris ou tactile)
    Joueur/       déplacement, regard, animation, vigie
    Reseau/       sessions Relay, apparition des joueurs, déconnexions
    Interaction/  objets interactifs (Interactable) et PNJ
    Epreuves/     quiz, sport, carte au trésor, fin, badges
    Capteurs/     détection des gestes avec l'accéléromètre
    Core/         difficulté et liste des badges
    UI/           popups, bandeau, écran des badges, joystick
    Editor/       outils de l'éditeur
  Prefabs/  Art/  Audio/  Settings/
Tools/Blender/   scripts Python qui génèrent les personnages et les décors
Docs/            questions du quiz (JSON envoyé sur Remote Config)
```

## Ouvrir le projet

Ce dépôt ne contient pas les assets payants : l'île et ses décors viennent du pack
_Low Poly Tropical Island_ (JustCreate, Unity Asset Store), dont la licence interdit la redistribution. Sans lui, le projet s'ouvre et le code se lit, mais l'île apparaît vide.

1. Ouvrir avec **Unity 6000.3** depuis Unity Hub.
2. Pour retrouver l'île : acheter le pack, puis l'importer dans `Assets/ThirdParty/TropicalEnvironment`.
3. Lier le projet à un projet Unity Cloud (Relay et Remote Config), puis publier `Docs/quiz_remote_config.json` sous la clé `quiz`.
4. Tester à deux dans l'éditeur : **Window → Multiplayer → Multiplayer Play Mode**.

## Crédits

- Île et décors : _Low Poly Tropical Island_, JustCreate (Unity Asset Store), non inclus
- Tableau : _Blackboard_ par jeremy, CC BY 3.0, via Poly Pizza
- Musique du jeu : _Bosun Bill_ par Kevin MacLeod (incompetech.com), CC BY 4.0
- Musique du menu : _Life as a Pirate_ par Dominik Hauser, non incluse
- Polices : _Pirata One_ et _Baloo 2_, SIL Open Font License
- Personnages, décors, carte, pictogrammes et badges : faits pour le projet

Projet réalisé en Master 1 Informatique (Université Savoie Mont Blanc).
