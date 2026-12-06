import json
import math
import os
import random
import sys
from array import array
from datetime import datetime

import pygame

# --- Réglages généraux ---
LARGEUR, HAUTEUR = 800, 600
FPS = 60
VITESSE_RAQUETTE = 9
VITESSE_BASE = 5
VITESSE_MAX = 11
ZONE_MORTE = 0.2
VIES_MAX = 5
ATTENTE_DEPART = 150  # frames avant que la balle parte (carton de chapitre affiché au début)
MAX_BALLES = 6
PROBA_BONUS = 0.2
PSEUDO_MAX = 12
FONDU_FRAMES = 40  # durée du fondu noir entre deux niveaux

NOIR = (0, 0, 0)
BLANC = (255, 255, 255)
GRIS = (170, 170, 170)
GRIS_BRIQUE = (120, 120, 120)
ROUGE = (240, 80, 80)
VERT = (100, 230, 120)
JAUNE = (255, 196, 30)
CREME = (238, 232, 214)
PALETTE = [(230, 70, 70), (230, 160, 60), (230, 220, 70), (80, 200, 100), (70, 150, 230)]
COULEUR_BOMBE = (255, 110, 30)
COULEURS_VIE = {4: (60, 120, 230), 3: (160, 60, 220), 2: (240, 150, 60), 1: (250, 240, 120)}

# Bonus : lettre et couleur. Durée en frames pour les effets temporaires.
BONUS = {
    "large": ("L", (80, 220, 80)),
    "grosse": ("G", (255, 140, 0)),
    "vie": ("V", (255, 90, 160)),
    "multi": ("M", (80, 160, 255)),
    "lent": ("S", (180, 110, 255)),
}
DUREE_EFFET = {"large": 600, "grosse": 600, "lent": 480}
NOMS_EFFETS = {"large": "Raquette +", "grosse": "Balle +", "lent": "Ralenti"}

# Niveaux : chiffre = nombre de coups, X = indestructible, espace = vide
NIVEAUX = [
    [  # Niveau 1 : le mur
        "1111111111",
        "1111111111",
        "2222222222",
        "2222222222",
        "3333333333",
    ],
    [  # Niveau 2 : la pyramide
        "    11    ",
        "   2222   ",
        "  133331  ",
        " 22XXXX22 ",
        "1111111111",
    ],
    [  # Niveau 3 : le cadre
        "3333333333",
        "3XXXXXXXX3",
        "3X222222X3",
        "3X1    1X3",
        "3X1    1X3",
        "3XXXXXXXX3",
    ],
    [  # Niveau 4 : le damier
        "1X1X1X1X1X",
        "X2X2X2X2X2",
        "1X1X1X1X1X",
        "X3X3X3X3X3",
        "1X1X1X1X1X",
    ],
    [  # Niveau 5 : le fort
        "4444444444",
        "4X33333X34",
        "4X2    2X4",
        "4X1    1X4",
        "XXXXXXXXXX",
    ],
    [  # Niveau 6 : les bombes (B explose et détruit ses voisines)
        "2222222222",
        "2B3B3B3B2 ",
        "XXXXXXXXXX",
        "3B3B3B3B3B",
        "1111111111",
    ],
    [  # Niveau 7 : le labyrinthe
        "4444444444",
        "4X      X4",
        "2X2X2X2X2X",
        "B3B3B3B3B3",
        "XXXXXXXXXX",
        "3B3B3B3B3B",
    ],
    [  # Niveau 8 : le final
        "BBBBBBBBBB",
        "4X4X4X4X4X",
        "3B3B3B3B3B",
        "XX33333XXX",
        "2222222222",
        "B1B1B1B1B1",
    ],
]
NOMS_NIVEAUX = ["Le mur", "La pyramide", "Le cadre", "Le damier", "Le fort",
                "Les bombes", "Le labyrinthe", "Le final"]

# Fichiers : à côté du .exe (ou du script)
DOSSIER = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
FICHIER_HISTORIQUE = os.path.join(DOSSIER, "historique.json")
FICHIER_PARAMETRES = os.path.join(DOSSIER, "parametres.json")


def lire_json(chemin, defaut):
    try:
        with open(chemin, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defaut


def ecrire_json(chemin, donnees):
    try:
        with open(chemin, "w", encoding="utf-8") as f:
            json.dump(donnees, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


parametres = {"musique": 5, "effets": 7, "pseudo": "Joueur", "niveau_max": 1}
parametres.update(lire_json(FICHIER_PARAMETRES, {}))
historique = lire_json(FICHIER_HISTORIQUE, [])

# --- Initialisation ---
pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
ecran = pygame.display.set_mode((LARGEUR, HAUTEUR))
pygame.display.set_caption("Casse-briques")
horloge = pygame.time.Clock()
police = pygame.font.SysFont("arial", 30, bold=True)
police_petite = pygame.font.SysFont("arial", 22, bold=True)
police_titre = pygame.font.SysFont("impact", 78)
manette = pygame.joystick.Joystick(0) if pygame.joystick.get_count() > 0 else None


def creer_fond():
    """Fond style Rockstar : dégradé sombre, bande jaune en diagonale, lignes de balayage."""
    surf = pygame.Surface((LARGEUR, HAUTEUR))
    haut, bas = (10, 10, 14), (40, 30, 14)
    for y in range(HAUTEUR):
        t = y / HAUTEUR
        pygame.draw.line(surf, tuple(int(haut[i] + (bas[i] - haut[i]) * t) for i in range(3)), (0, y), (LARGEUR, y))
    bande = pygame.Surface((LARGEUR, HAUTEUR), pygame.SRCALPHA)
    pygame.draw.polygon(bande, (*JAUNE, 45), [(0, 430), (LARGEUR, 300), (LARGEUR, 350), (0, 480)])
    surf.blit(bande, (0, 0))
    for y in range(0, HAUTEUR, 4):
        pygame.draw.line(surf, (0, 0, 0), (0, y), (LARGEUR, y))
    return surf


fond_cache = creer_fond()


def dessiner_fond():
    """Fond animé : une bande jaune défile en diagonale au-dessus du fond fixe."""
    ecran.blit(fond_cache, (0, 0))
    decalage = (pygame.time.get_ticks() // 12) % LARGEUR
    bande = pygame.Surface((LARGEUR, HAUTEUR), pygame.SRCALPHA)
    for x in (decalage - LARGEUR, decalage):
        pygame.draw.polygon(bande, (*JAUNE, 30), [(x, 380), (x + 260, 380), (x + 60, 520), (x - 200, 520)])
    ecran.blit(bande, (0, 0))


def dessiner_biseau(rect, couleur):
    """Brique avec reflet clair en haut et ombre en bas."""
    pygame.draw.rect(ecran, couleur, rect)
    clair = tuple(min(255, c + 70) for c in couleur)
    sombre = tuple(max(0, c - 70) for c in couleur)
    pygame.draw.line(ecran, clair, rect.topleft, rect.topright, 3)
    pygame.draw.line(ecran, sombre, rect.bottomleft, rect.bottomright, 3)


def creer_son(frequence, duree, volume=0.2):
    """Bip (onde carrée qui s'atténue) généré sans fichier externe."""
    taux = 44100
    n = int(taux * duree)
    donnees = array("h")
    for i in range(n):
        signe = 1 if math.sin(2 * math.pi * frequence * i / taux) >= 0 else -1
        valeur = int(volume * 32767 * (1 - i / n) * signe)
        donnees.append(valeur)
        donnees.append(valeur)
    return pygame.mixer.Sound(buffer=donnees.tobytes())


def creer_musique():
    """Courte boucle de fond (La mineur) générée par le code."""
    taux = 44100
    melodie = [220, 262, 330, 262, 294, 349, 294, 262]
    donnees = array("h")
    for frequence in melodie:
        n = int(taux * 0.25)
        for i in range(n):
            valeur = int(0.12 * 32767 * (1 - i / n) * math.sin(2 * math.pi * frequence * i / taux))
            donnees.append(valeur)
            donnees.append(valeur)
    return pygame.mixer.Sound(buffer=donnees.tobytes())


son_rebond = creer_son(440, 0.05)
son_brique = creer_son(880, 0.08)
son_perte = creer_son(150, 0.4)
son_bonus = creer_son(1200, 0.15)
son_musique = creer_musique()
EFFETS_SONORES = [son_rebond, son_brique, son_perte, son_bonus]
muet = False


def appliquer_volumes():
    son_musique.set_volume(0 if muet else parametres["musique"] / 10)
    for son in EFFETS_SONORES:
        son.set_volume(0 if muet else parametres["effets"] / 10)


appliquer_volumes()
son_musique.play(-1)

# --- État du jeu ---
etat = "titre"  # titre, niveaux, options, historique, pseudo, jeu, pause, perdu, gagne, niveau_fini
choix = 0
niveau = 1
niveau_choisi = 1
niveau_depart = 1
score = 0
vies = 3
vitesse = VITESSE_BASE
briques = []
balles = []
bonus = []
particules = []
effets = {}
attente = 0
secousse = 0
fondu = 0
feux = 0
pseudo_saisie = parametres["pseudo"]
bloque_axe = {0: False, 1: False}
raquette = pygame.Rect(LARGEUR // 2 - 60, HAUTEUR - 40, 120, 14)
derniere_souris = pygame.mouse.get_pos()


class Balle:
    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy

    def rayon(self):
        return 10 if "grosse" in effets else 6

    def rect(self):
        r = self.rayon()
        return pygame.Rect(int(self.x - r), int(self.y - r), 2 * r, 2 * r)


def balle_neuve(x, y):
    angle = math.radians(random.uniform(-35, 35))
    return Balle(x, y, vitesse * math.sin(angle), -vitesse * math.cos(angle))


def remettre_balle():
    """Une nouvelle balle posée sur la raquette, qui attend avant de partir."""
    global balles, attente, effets, bonus
    balles = [balle_neuve(raquette.centerx, raquette.top - 8)]
    attente = ATTENTE_DEPART
    effets = {}
    bonus = []


def charger_niveau():
    global briques, raquette, bonus, particules, vitesse
    briques = []
    for ligne_idx, ligne in enumerate(NIVEAUX[niveau - 1]):
        for col, c in enumerate(ligne.ljust(10)):
            if c == " ":
                continue
            rect = pygame.Rect(40 + col * 74, 60 + ligne_idx * 28, 70, 22)
            if c == "X":
                briques.append({"rect": rect, "vie": 0, "solide": True, "couleur": GRIS_BRIQUE})
            elif c == "B":
                briques.append({"rect": rect, "vie": 1, "solide": False, "couleur": COULEUR_BOMBE, "bombe": True})
            else:
                vie = int(c)
                couleur = COULEURS_VIE[vie] if vie > 1 else PALETTE[ligne_idx % len(PALETTE)]
                briques.append({"rect": rect, "vie": vie, "solide": False, "couleur": couleur})
    raquette = pygame.Rect(LARGEUR // 2 - 60, HAUTEUR - 40, 120, 14)
    particules = []
    vitesse = VITESSE_BASE + 0.8 * (niveau - 1)
    remettre_balle()


def nouvelle_partie(n):
    global niveau, niveau_depart, score, vies, etat
    niveau = n
    niveau_depart = n
    score = 0
    vies = 3
    charger_niveau()
    etat = "jeu"


def enregistrer_partie(resultat):
    historique.append({
        "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "pseudo": parametres["pseudo"],
        "niveau": niveau,
        "score": score,
        "resultat": resultat,
    })
    ecrire_json(FICHIER_HISTORIQUE, historique)


def creer_particules(x, y, couleur):
    for _ in range(14):
        angle = random.uniform(0, 2 * math.pi)
        v = random.uniform(1, 4)
        particules.append([x, y, math.cos(angle) * v, math.sin(angle) * v, 30, couleur])


def mettre_a_jour_particules():
    for p in particules:
        p[0] += p[2]
        p[1] += p[3]
        p[3] += 0.1
        p[4] -= 1
    particules[:] = [p for p in particules if p[4] > 0]


def lacher_bonus(x, y):
    if random.random() < PROBA_BONUS:
        bonus.append({"x": x, "y": y, "type": random.choice(list(BONUS))})


def appliquer_bonus(type_):
    global vies, balles
    son_bonus.play()
    if type_ == "vie":
        vies = min(vies + 1, VIES_MAX)
    elif type_ == "multi":
        nouvelles = []
        for b in balles:
            for angle in (-0.5, 0.5):
                c, s = math.cos(angle), math.sin(angle)
                nouvelles.append(Balle(b.x, b.y, b.vx * c - b.vy * s, b.vx * s + b.vy * c))
        balles = (balles + nouvelles)[:MAX_BALLES]
    else:
        effets[type_] = DUREE_EFFET[type_]


def mettre_a_jour_bonus():
    for b in bonus[:]:
        b["y"] += 3
        rect = pygame.Rect(b["x"] - 12, b["y"] - 12, 24, 24)
        if rect.colliderect(raquette):
            appliquer_bonus(b["type"])
            bonus.remove(b)
        elif b["y"] > HAUTEUR:
            bonus.remove(b)


def mettre_a_jour_effets():
    for nom in list(effets):
        effets[nom] -= 1
        if effets[nom] <= 0:
            del effets[nom]
    largeur = 180 if "large" in effets else 120
    if raquette.width != largeur:
        cx = raquette.centerx
        raquette.width = largeur
        raquette.centerx = cx


def toucher_brique(brique):
    global score
    if brique not in briques:  # déjà détruite par une explosion
        return
    if brique["solide"]:
        son_rebond.play()
        return
    brique["vie"] -= 1
    if brique["vie"] > 0:
        brique["couleur"] = COULEURS_VIE[brique["vie"]]
        score += 5
        son_brique.play()
        return
    briques.remove(brique)
    score += 10
    son_brique.play()
    centre = brique["rect"].center
    creer_particules(centre[0], centre[1], brique["couleur"])
    lacher_bonus(centre[0], centre[1])
    if brique.get("bombe"):  # explosion : détruit les briques proches (réaction en chaîne possible)
        zone = brique["rect"].inflate(160, 60)
        for voisine in list(briques):
            if voisine in briques and not voisine["solide"] and zone.colliderect(voisine["rect"]):
                toucher_brique(voisine)


def mettre_a_jour_balles():
    global balles, vies, secousse, attente, vitesse
    if attente > 0:
        attente -= 1
        for b in balles:
            b.x, b.y = raquette.centerx, raquette.top - 8
        return None

    facteur = 0.6 if "lent" in effets else 1.0
    for b in balles:
        b.x += b.vx * facteur
        b.y += b.vy * facteur
        r = b.rayon()
        if b.x - r <= 0:
            b.x, b.vx = r, abs(b.vx)
            son_rebond.play()
        elif b.x + r >= LARGEUR:
            b.x, b.vx = LARGEUR - r, -abs(b.vx)
            son_rebond.play()
        if b.y - r <= 0:
            b.y, b.vy = r, abs(b.vy)
            son_rebond.play()

        rb = b.rect()
        if b.vy > 0 and rb.colliderect(raquette):
            # Plus la balle tape près du bord, plus elle part sur le côté
            decalage = max(-0.9, min(0.9, (b.x - raquette.centerx) / (raquette.width / 2)))
            b.vx = decalage * vitesse
            b.vy = -math.sqrt(max(vitesse * vitesse - b.vx ** 2, 1))
            b.y = raquette.top - r - 1
            vitesse = min(vitesse * 1.02, VITESSE_MAX)  # la balle accélère
            son_rebond.play()
            continue

        for brique in briques[:]:
            R = brique["rect"]
            if not rb.colliderect(R):
                continue
            chevauche_x = min(rb.right, R.right) - max(rb.left, R.left)
            chevauche_y = min(rb.bottom, R.bottom) - max(rb.top, R.top)
            if chevauche_x < chevauche_y:
                b.vx = -b.vx
                b.x += chevauche_x if b.x > R.centerx else -chevauche_x
            else:
                b.vy = -b.vy
                b.y += chevauche_y if b.y > R.centery else -chevauche_y
            toucher_brique(brique)
            break

    balles = [b for b in balles if b.y - b.rayon() <= HAUTEUR]
    if not balles:
        vies -= 1
        son_perte.play()
        secousse = 20
        if vies <= 0:
            return "perdu"
        remettre_balle()
    return None


def verifier_fin_niveau():
    global etat
    if any(not b["solide"] for b in briques):
        return
    parametres["niveau_max"] = max(parametres["niveau_max"], min(niveau + 1, len(NIVEAUX)))
    ecrire_json(FICHIER_PARAMETRES, parametres)
    if niveau < len(NIVEAUX):
        etat = "niveau_fini"
    else:
        etat = "gagne"
        enregistrer_partie("Gagné")


def direction_commandes():
    """Entre -1 (gauche) et 1 (droite) selon le clavier et la manette."""
    direction = 0.0
    touches = pygame.key.get_pressed()
    if touches[pygame.K_LEFT] or touches[pygame.K_a]:
        direction -= 1
    if touches[pygame.K_RIGHT] or touches[pygame.K_d]:
        direction += 1
    if manette:
        axe = manette.get_axis(0)
        if abs(axe) > ZONE_MORTE:
            direction += axe
        if manette.get_numhats() > 0:
            direction += manette.get_hat(0)[0]
    return max(-1.0, min(1.0, direction))


def deplacer_raquette():
    global derniere_souris
    souris = pygame.mouse.get_pos()
    if souris != derniere_souris:  # la souris prime seulement si elle a bougé
        raquette.centerx = souris[0]
        derniere_souris = souris
    else:
        raquette.x += int(direction_commandes() * VITESSE_RAQUETTE)
    raquette.clamp_ip(ecran.get_rect())


def mettre_a_jour_jeu():
    global etat, secousse
    deplacer_raquette()
    mettre_a_jour_effets()
    mettre_a_jour_bonus()
    resultat = mettre_a_jour_balles()
    mettre_a_jour_particules()
    if secousse > 0:
        secousse -= 1
    if resultat == "perdu":
        etat = "perdu"
        enregistrer_partie("Perdu")
    else:
        verifier_fin_niveau()


# --- Affichage ---
def texte_centre(texte, y, font=police, couleur=BLANC):
    if font is police_titre:  # titres : majuscules et ombre portée
        texte = texte.upper()
        ombre = font.render(texte, True, NOIR)
        ecran.blit(ombre, ombre.get_rect(center=(LARGEUR // 2 + 4, y + 4)))
    surface = font.render(texte, True, couleur)
    ecran.blit(surface, surface.get_rect(center=(LARGEUR // 2, y)))


def dessiner_menu(items, y_depart, espace):
    for i, texte in enumerate(items):
        y = y_depart + i * espace
        if i == choix:  # barre jaune inclinée derrière l'option choisie
            cx = LARGEUR // 2
            pygame.draw.polygon(ecran, JAUNE, [(cx - 185, y - 20), (cx + 175, y - 20), (cx + 165, y + 20), (cx - 195, y + 20)])
            texte_centre(texte.upper(), y, police, NOIR)
        else:
            texte_centre(texte.upper(), y, police, CREME)


def dessiner_jeu():
    dessiner_fond()
    for brique in briques:
        dessiner_biseau(brique["rect"], brique["couleur"])
    pygame.draw.rect(ecran, BLANC, raquette)
    for b in balles:
        pygame.draw.circle(ecran, BLANC, (int(b.x), int(b.y)), b.rayon())
    for b in bonus:
        lettre, couleur = BONUS[b["type"]]
        rect = pygame.Rect(b["x"] - 12, b["y"] - 12, 24, 24)
        pygame.draw.rect(ecran, couleur, rect, border_radius=5)
        texte_centre(lettre, int(b["y"]), police_petite, NOIR)
    for p in particules:
        pygame.draw.rect(ecran, p[5], (int(p[0]), int(p[1]), 4, 4))
    if attente > ATTENTE_DEPART // 2 and etat == "jeu":  # carton de chapitre au départ
        texte_centre(f"Chapitre {niveau} : {NOMS_NIVEAUX[niveau - 1]}", 300, police, JAUNE)
    ecran.blit(police.render(f"Score : {score}", True, BLANC), (10, 10))
    texte_centre(f"Niveau {niveau}", 22, police_petite, GRIS)
    vies_texte = police.render(f"Vies : {vies}", True, BLANC)
    ecran.blit(vies_texte, vies_texte.get_rect(topright=(LARGEUR - 10, 10)))
    for i, (nom, restant) in enumerate(effets.items()):
        texte = f"{NOMS_EFFETS[nom]} {restant // FPS + 1}s"
        ecran.blit(police_petite.render(texte, True, JAUNE), (10, HAUTEUR - 25 - i * 22))


def dessiner_voile():
    voile = pygame.Surface((LARGEUR, HAUTEUR), pygame.SRCALPHA)
    voile.fill((0, 0, 0, 200))
    ecran.blit(voile, (0, 0))


def dessiner_dernieres_parties(y, nombre):
    texte_centre("Dernières parties", y, police, BLANC)
    for i, partie in enumerate(reversed(historique[-nombre:])):
        ligne = (f"{partie['date']}  {partie.get('pseudo', '?')}  N{partie.get('niveau', '?')}  "
                 f"{partie['score']} pts  {partie['resultat']}")
        texte_centre(ligne, y + 35 + i * 26, police_petite, GRIS)


def dessiner_fin(titre, couleur, aide):
    dessiner_jeu()
    dessiner_voile()
    cx = LARGEUR // 2  # bandeau incliné derrière le titre
    pygame.draw.polygon(ecran, couleur, [(cx - 260, 62), (cx + 240, 62), (cx + 220, 150), (cx - 280, 150)])
    texte_centre(titre, 110, police_titre, NOIR)
    texte_centre(f"Score : {score}", 190)
    meilleur = max((p["score"] for p in historique), default=0)
    texte_centre(f"Meilleur score : {meilleur}", 225, police_petite, GRIS)
    dessiner_dernieres_parties(270, 5)
    texte_centre(aide, HAUTEUR - 40, police_petite, BLANC)


def dessiner_titre():
    dessiner_fond()
    texte_centre("CASSE-BRIQUES", 120, police_titre, JAUNE)
    meilleur = max((p["score"] for p in historique), default=0)
    texte_centre(f"Meilleur score : {meilleur}", 180, police_petite, GRIS)
    dessiner_menu(["Jouer", "Choisir le niveau", "Historique", "Options", "Quitter"], 260, 50)
    texte_centre("Flèches / stick : choisir    Entrée / X : valider", HAUTEUR - 30, police_petite, GRIS)


def dessiner_niveaux():
    dessiner_fond()
    texte_centre("Choisir le niveau", 120, police_titre, JAUNE)
    items = [f"Niveau {i}" for i in range(1, parametres["niveau_max"] + 1)] + ["Retour"]
    dessiner_menu(items, 220, 50)


def dessiner_options():
    dessiner_fond()
    texte_centre("Options", 120, police_titre, JAUNE)
    dessiner_menu([
        f"Musique : {parametres['musique']}   (gauche / droite)",
        f"Effets : {parametres['effets']}   (gauche / droite)",
        "Retour",
    ], 250, 60)
    texte_centre("M : couper / rétablir le son", HAUTEUR - 30, police_petite, GRIS)


def dessiner_historique():
    dessiner_fond()
    texte_centre("Historique", 80, police_titre, JAUNE)
    if not historique:
        texte_centre("Aucune partie jouée pour le moment", 250)
    else:
        dessiner_dernieres_parties(140, 10)
    texte_centre("Échap / Entrée : retour", HAUTEUR - 30, police_petite, GRIS)


def dessiner_pseudo():
    dessiner_fond()
    texte_centre("Entrez votre pseudo", 180, police_titre, JAUNE)
    texte_centre(pseudo_saisie + "_", 280, police, BLANC)
    texte_centre(f"Niveau {niveau_choisi}", 330, police_petite, GRIS)
    texte_centre("Entrée : jouer    Échap : retour", HAUTEUR - 30, police_petite, GRIS)


# --- Actions (clavier, souris non utilisée pour les menus, manette) ---
def action_axe(axe, valeur):
    if abs(valeur) < 0.5:
        bloque_axe[axe] = False
        return None
    if bloque_axe[axe]:
        return None
    bloque_axe[axe] = True
    if axe == 1:
        return "haut" if valeur < 0 else "bas"
    return "gauche" if valeur < 0 else "droite"


def actions(ev):
    """Traduit un événement en action abstraite."""
    resultat = []
    if ev.type == pygame.KEYDOWN:
        k = ev.key
        if k == pygame.K_UP:
            resultat.append("haut")
        elif k == pygame.K_DOWN:
            resultat.append("bas")
        elif k == pygame.K_LEFT:
            resultat.append("gauche")
        elif k == pygame.K_RIGHT:
            resultat.append("droite")
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER) or (k == pygame.K_SPACE and etat != "pseudo"):
            resultat.append("valider")
        elif k == pygame.K_ESCAPE:
            resultat.append("retour")
        elif k == pygame.K_p:
            resultat.append("pause")
        elif k == pygame.K_m:
            resultat.append("mute")
    elif ev.type == pygame.JOYBUTTONDOWN:
        # PS4 : 0 = croix (X), 1 = rond, 6 = Options
        mapping = {0: "valider", 1: "retour", 6: "pause"}
        if ev.button in mapping:
            resultat.append(mapping[ev.button])
    elif ev.type == pygame.JOYHATMOTION:
        x, y = ev.value
        if y > 0:
            resultat.append("haut")
        elif y < 0:
            resultat.append("bas")
        if x < 0:
            resultat.append("gauche")
        elif x > 0:
            resultat.append("droite")
    elif ev.type == pygame.JOYAXISMOTION and ev.axis in (0, 1):
        action = action_axe(ev.axis, ev.value)
        if action:
            resultat.append(action)
    return resultat


def aller(nouvel_etat):
    global etat, choix
    etat = nouvel_etat
    choix = 0


def nombre_items():
    if etat == "titre":
        return 5
    if etat == "niveaux":
        return parametres["niveau_max"] + 1
    if etat == "options":
        return 3
    return 1


def changer_volume(cle, delta):
    parametres[cle] = max(0, min(10, parametres[cle] + delta))
    appliquer_volumes()
    ecrire_json(FICHIER_PARAMETRES, parametres)


def quitter():
    pygame.quit()
    sys.exit()


def traiter(action):
    global etat, choix, niveau_choisi, muet, pseudo_saisie, fondu
    if action == "mute" and etat != "pseudo":
        muet = not muet
        appliquer_volumes()
        return

    if etat in ("titre", "niveaux", "options"):
        if action == "haut":
            choix = (choix - 1) % nombre_items()
        elif action == "bas":
            choix = (choix + 1) % nombre_items()
        elif etat == "options" and action in ("gauche", "droite"):
            delta = 1 if action == "droite" else -1
            if choix == 0:
                changer_volume("musique", delta)
            elif choix == 1:
                changer_volume("effets", delta)
        elif action == "retour":
            aller("titre")
        elif action == "valider":
            if etat == "titre":
                if choix == 0:
                    niveau_choisi = 1
                    aller("pseudo")
                elif choix == 1:
                    aller("niveaux")
                elif choix == 2:
                    aller("historique")
                elif choix == 3:
                    aller("options")
                else:
                    quitter()
            elif etat == "niveaux":
                if choix < parametres["niveau_max"]:
                    niveau_choisi = choix + 1
                    aller("pseudo")
                else:
                    aller("titre")
            elif etat == "options" and choix == 2:
                aller("titre")
    elif etat == "historique":
        if action in ("retour", "valider"):
            aller("titre")
    elif etat == "pseudo":
        if action == "valider":
            pseudo_saisie = pseudo_saisie.strip() or "Joueur"
            parametres["pseudo"] = pseudo_saisie
            ecrire_json(FICHIER_PARAMETRES, parametres)
            nouvelle_partie(niveau_choisi)
        elif action == "retour":
            aller("titre")
    elif etat == "jeu":
        if action == "pause":
            etat = "pause"
        elif action == "retour":
            aller("titre")
    elif etat == "pause":
        if action in ("pause", "valider"):
            etat = "jeu"
        elif action == "retour":
            aller("titre")
    elif etat in ("perdu", "gagne"):
        if action == "valider":
            nouvelle_partie(niveau_depart)
        elif action == "retour":
            aller("titre")
    elif etat == "niveau_fini":
        if action == "valider":
            etat = "fondu"
            fondu = 0
        elif action == "retour":
            aller("titre")


# --- Boucle principale ---
while True:
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            quitter()
        if ev.type == pygame.KEYDOWN and etat == "pseudo":
            if ev.key == pygame.K_BACKSPACE:
                pseudo_saisie = pseudo_saisie[:-1]
            elif ev.unicode and ev.unicode.isprintable() and len(pseudo_saisie) < PSEUDO_MAX:
                pseudo_saisie += ev.unicode
        for action in actions(ev):
            traiter(action)

    if etat == "jeu":
        mettre_a_jour_jeu()

    if etat == "titre":
        dessiner_titre()
    elif etat == "niveaux":
        dessiner_niveaux()
    elif etat == "options":
        dessiner_options()
    elif etat == "historique":
        dessiner_historique()
    elif etat == "pseudo":
        dessiner_pseudo()
    elif etat == "jeu":
        dessiner_jeu()
        if secousse > 0:  # tremblement d'écran après la perte d'une vie
            image = ecran.copy()
            ecran.fill(NOIR)
            ecran.blit(image, (random.randint(-6, 6), random.randint(-6, 6)))
    elif etat == "pause":
        dessiner_jeu()
        dessiner_voile()
        texte_centre("PAUSE", 260, police_titre, JAUNE)
        texte_centre("P / Options / Entrée : reprendre    Échap : menu", 330, police_petite, BLANC)
    elif etat == "perdu":
        dessiner_fin("PERDU", ROUGE, "Entrée / X : rejouer     Échap : menu")
    elif etat == "gagne":
        feux += 1  # feu d'artifice pendant l'écran de victoire
        if feux % 12 == 0:
            creer_particules(random.randint(100, 700), random.randint(80, 300), random.choice(PALETTE))
        mettre_a_jour_particules()
        dessiner_fin("GAGNÉ !", VERT, "Entrée / X : rejouer     Échap : menu")
    elif etat == "fondu":
        fondu += 1
        if fondu == FONDU_FRAMES // 2:
            niveau += 1
            charger_niveau()
        if fondu >= FONDU_FRAMES:
            etat = "jeu"
        dessiner_jeu()
        ecart = abs(fondu - FONDU_FRAMES / 2) / (FONDU_FRAMES / 2)  # 1 aux bords, 0 au milieu
        voile = pygame.Surface((LARGEUR, HAUTEUR))
        voile.fill(NOIR)
        voile.set_alpha(int(255 * (1 - ecart)))
        ecran.blit(voile, (0, 0))
    elif etat == "niveau_fini":
        dessiner_jeu()
        dessiner_voile()
        texte_centre(f"{NOMS_NIVEAUX[niveau - 1].upper()} TERMINÉ", 220, police_titre, VERT)
        texte_centre(f"Score : {score}", 300)
        texte_centre("Entrée / X : niveau suivant     Échap : menu", HAUTEUR - 40, police_petite, BLANC)

    pygame.display.flip()
    horloge.tick(FPS)
