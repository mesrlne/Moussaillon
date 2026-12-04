"""
Badges des succès en pixel art (32 x 32, fond transparent) :
une icône dorée posée sur un bouclier en bois cerclé de fer.

Python pur (pas de dépendance). Lancer depuis la racine du projet :
  python3 Tools/badges.py [DOSSIER_SORTIE] [--apercu]
  --apercu écrit aussi une version agrandie x10 (pour juger le rendu).
"""
import os
import struct
import sys
import zlib

T = 32

# --- palette ---------------------------------------------------------------
VIDE = None
CONTOUR = (24, 22, 28)
FER = (74, 78, 88)
FER_CLAIR = (112, 117, 128)
FER_SOMBRE = (48, 50, 58)
RIVET = (150, 155, 165)
RIVET_OMBRE = (34, 35, 40)
BOIS = [(92, 62, 38), (80, 53, 32)]          # planches alternées
BOIS_CLAIR = (112, 78, 49)
JOINT = (44, 29, 18)
OR_SOMBRE = (122, 74, 16)
OR = (204, 146, 30)
OR_CLAIR = (242, 196, 64)
OR_ECLAT = (255, 244, 170)
OR_CONTOUR = (50, 28, 6)


# --- bouclier ---------------------------------------------------------------
def dans_bouclier(x, y):
    """Forme du bouclier (centre de pixel) : haut droit, flancs droits puis pointe en bas."""
    px, py = x + 0.5, y + 0.5
    if py < 2 or py > 30.6:
        return False
    if py < 18:
        g, d = 3.0 + (py - 2) * 0.06, 29.0 - (py - 2) * 0.06
    else:
        t = (py - 18) / 12.6
        g = 3.96 + (16.0 - 3.96) * t ** 1.15
        d = 28.04 - (28.04 - 16.0) * t ** 1.15
    return g <= px <= d


def voisins(masque, x, y):
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nx, ny = x + dx, y + dy
        yield dx, dy, (0 <= nx < T and 0 <= ny < T and masque[ny][nx])


def distance_bord(masque):
    """Nombre de pas (4-voisins) jusqu'à l'extérieur du masque."""
    INF = 99
    d = [[0 if not masque[y][x] else INF for x in range(T)] for y in range(T)]
    change = True
    while change:
        change = False
        for y in range(T):
            for x in range(T):
                if d[y][x] == 0:
                    continue
                m = min((d[y + dy][x + dx] if 0 <= x + dx < T and 0 <= y + dy < T else 0)
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) + 1
                if m < d[y][x]:
                    d[y][x] = m
                    change = True
    return d


def bouclier():
    masque = [[dans_bouclier(x, y) for x in range(T)] for y in range(T)]
    d = distance_bord(masque)
    img = [[VIDE] * T for _ in range(T)]
    for y in range(T):
        for x in range(T):
            if not masque[y][x]:
                continue
            k = d[y][x]
            if k == 1:
                img[y][x] = CONTOUR
            elif k <= 3:
                # cerclage de fer : clair en haut à gauche, sombre en bas à droite
                ext = {(dx, dy) for dx, dy, dedans in voisins(masque, x, y) if not dedans}
                c = FER
                if k == 2 and (y < 5 or x < 10):
                    c = FER_CLAIR
                if k == 3 or (y > 20 and x > 15):
                    c = FER_SOMBRE if k == 3 else FER
                img[y][x] = c
            elif k == 4:
                img[y][x] = JOINT                       # ombre du cerclage sur le bois
            else:
                # planches verticales de 4 px
                p = (x - 5) // 4
                col = (x - 5) % 4
                if col == 3:
                    img[y][x] = JOINT
                elif col == 0:
                    img[y][x] = BOIS_CLAIR
                else:
                    img[y][x] = BOIS[p % 2]
    # rivets sur le cerclage
    for (x, y) in ((5, 3), (15, 3), (26, 3), (4, 16), (27, 16), (15, 28)):
        img[y][x] = RIVET
        if y + 1 < T and img[y + 1][x] is not VIDE:
            img[y + 1][x] = RIVET_OMBRE
    return img


# --- icônes dorées ----------------------------------------------------------
# '#' = or ; l'ombrage, les reflets et le contour sont calculés automatiquement.
ICONES = {
    "PremierDeLaClasse": [    # livre ouvert (quiz sans erreur)
        ".####......####.",
        "#######..#######",
        "#.....####.....#",
        "#.####.##.####.#",
        "#......##......#",
        "#.####.##.####.#",
        "#......##......#",
        "#.####.##.####.#",
        "#......##......#",
        "#######..#######",
        ".#####....#####.",
    ],
    "Athlete": [              # haltère (épreuve sportive) — le biceps ne se lisait pas en 32 px
        "..###......###..",
        ".####......####.",
        ".####......####.",
        "#####......#####",
        "################",
        "################",
        "#####......#####",
        ".####......####.",
        ".####......####.",
        "..###......###..",
    ],
    "OeilDeLynx": [           # œil grand ouvert (parchemin trouvé du premier coup)
        "......####......",
        "...##########...",
        ".####......####.",
        "###...####...###",
        "##...######...##",
        "##...######...##",
        "###...####...###",
        ".####......####.",
        "...##########...",
        "......####......",
    ],
    "VraiPirate": [           # tête de mort et os croisés (difficulté Pirate)
        ".....######.....",
        "...##########...",
        "..############..",
        "..############..",
        "..##...##...##..",
        "..##...##...##..",
        "..############..",
        "...####..####...",
        "....########....",
        "....#.#..#.#....",
        "##............##",
        ".###........###.",
        "...###....###...",
        ".....######.....",
        "...###....###...",
        ".###........###.",
        "##............##",
    ],
    "RapideCommeLeVent": [    # éclair, plus droit pour tenir au centre du bouclier (moins de 10 min)
        ".....#####",
        "....#####.",
        "....####..",
        "...####...",
        "..####....",
        ".#########",
        "#########.",
        "....####..",
        "...####...",
        "...###....",
        "..###.....",
        "..##......",
        ".##.......",
        ".#........",
    ],
    "Moussaillon": [          # ancre (finir le jeu)
        "......####......",
        ".....##..##.....",
        ".....##..##.....",
        "......####......",
        ".......##.......",
        "...##########...",
        "...##########...",
        ".......##.......",
        ".......##.......",
        ".......##.......",
        ".......##.......",
        ".#.....##.....#.",
        "###....##....###",
        ".##....##....##.",
        "..###..##..###..",
        "...##########...",
        ".....######.....",
    ],
}


# petits décalages à la main (x vers la droite, y vers le bas)
DECALAGES = {}


def poser_icone(img, motif, decalage=(0, 0)):
    h, w = len(motif), len(motif[0])
    assert all(len(l) == w for l in motif), "lignes de largeurs différentes"
    # recadre sur les pixels dorés pour centrer le dessin lui-même, pas sa grille
    lignes = [i for i, l in enumerate(motif) if "#" in l]
    cols = [j for j in range(w) if any(l[j] == "#" for l in motif)]
    motif = [l[cols[0]:cols[-1] + 1] for l in motif[lignes[0]:lignes[-1] + 1]]
    h, w = len(motif), len(motif[0])
    ox = (T - w + 1) // 2 + decalage[0]
    oy = 5 + (22 - h) // 2 + decalage[1]
    plein = lambda x, y: 0 <= y < h and 0 <= x < w and motif[y][x] == "#"
    # contour sombre autour de l'or (lisibilité sur le bois)
    for y in range(-1, h + 1):
        for x in range(-1, w + 1):
            if plein(x, y):
                continue
            if any(plein(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                img[oy + y][ox + x] = OR_CONTOUR
    for y in range(h):
        for x in range(w):
            if not plein(x, y):
                continue
            haut, gauche = plein(x, y - 1), plein(x - 1, y)
            bas, droite = plein(x, y + 1), plein(x + 1, y)
            if not bas or not droite:
                c = OR_SOMBRE
            elif not haut or not gauche:
                c = OR_CLAIR
            else:
                c = OR
            if not haut and not gauche:
                c = OR_ECLAT
            img[oy + y][ox + x] = c


# --- PNG ---------------------------------------------------------------------
def ecrire_png(chemin, img, echelle=1):
    lignes = b""
    for y in range(T * echelle):
        ligne = bytearray([0])
        for x in range(T * echelle):
            c = img[y // echelle][x // echelle]
            ligne += bytes((*c, 255)) if c else bytes((0, 0, 0, 0))
        lignes += bytes(ligne)

    def bloc(type_, data):
        return struct.pack(">I", len(data)) + type_ + data + struct.pack(">I", zlib.crc32(type_ + data))

    n = T * echelle
    png = b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 6, 0, 0, 0))
    png += bloc(b"IDAT", zlib.compress(lignes, 9)) + bloc(b"IEND", b"")
    with open(chemin, "wb") as f:
        f.write(png)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dossier = args[0] if args else os.path.join(os.path.dirname(__file__), "..", "Assets", "_Project", "Art",
                                                "Textures", "Badges")
    os.makedirs(dossier, exist_ok=True)
    for nom, motif in ICONES.items():
        img = bouclier()
        poser_icone(img, motif, DECALAGES.get(nom, (0, 0)))
        chemin = os.path.join(dossier, f"Badge_{nom}.png")
        ecrire_png(chemin, img)
        print("badge:", chemin)
        if "--apercu" in sys.argv:
            ecrire_png(os.path.join(dossier, f"Badge_{nom}_x10.png"), img, 10)


main()
