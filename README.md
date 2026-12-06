# Casse-briques

Jeu de casse-briques en Python avec Pygame. Projet d'école, entièrement gratuit.

## Télécharger et lancer

Télécharge `CasseBriques.exe` et double-clique dessus (Windows, aucune installation de Python requise).

## Lancer depuis le code

```bash
pip install pygame
python casse_briques.py
```

## Commandes

| Action | Clavier / souris | Manette (PS4) |
|---|---|---|
| Déplacer la raquette | Souris, ou flèches / Q-D | Stick gauche ou croix |
| Valider | Entrée | Croix (X) |
| Retour | Échap | Rond |
| Pause | P | Options |
| Couper le son | M | |

## Fonctionnalités

- 8 niveaux : mur, pyramide, cadre, damier, fort, bombes, labyrinthe, final
- Briques bombes : explosent et détruisent leurs voisines
- Briques à plusieurs coups et briques indestructibles
- Bonus : raquette plus large, balle plus grosse, vie, multi-balles, ralentissement
- Balle qui accélère à chaque rebond
- Particules et tremblement d'écran
- Musique de fond et sons générés par le code (aucun fichier audio externe)
- Réglage du volume de la musique et des effets
- Choix du niveau, historique des parties avec pseudo, meilleur score

Les fichiers `historique.json` et `parametres.json` sont créés à côté du jeu.
