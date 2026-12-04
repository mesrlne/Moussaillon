"""
Carte au trésor centrée sur le village (même style que carte_tresor.py, sans croix).

Source : references/village_vue_dessus.webp (vue du dessus du port).
Maisons, pontons et bateaux sont placés à la main (coordonnées de la capture)
et dessinés vus du dessus.

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/carte_village.py -- [FICHIER_SORTIE.png] [--sans-croix]
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import carte_tresor as ct  # noqa: E402
from carte_tresor import seg, poly, cercle, ligne  # noqa: E402

# --- relevés sur la capture (2000 x 1197) -----------------------------------
SENTIERS = [
    [(1170, 778), (1250, 778), (1310, 770), (1360, 745), (1450, 705), (1560, 682), (1700, 652), (1850, 618),
     (1995, 590)],
    [(1342, 758), (1328, 830), (1312, 910), (1292, 1000), (1262, 1100), (1240, 1192)],
]

# maisons : rectangle (x0, y0, x1, y1)
MAISONS = [(1122, 498, 1166, 562), (1120, 598, 1168, 662), (1120, 694, 1170, 760), (1120, 808, 1168, 876),
           (1003, 686, 1072, 742), (1020, 830, 1088, 882), (1386, 358, 1442, 430)]

# pontons et passerelles : (point a, point b, largeur)
PONTONS = [
    ((848, 665), (1108, 665), 20),
    ((856, 610), (856, 712), 18),
    ((852, 803), (1162, 803), 18),
    ((1112, 532), (1112, 884), 22),
    ((1074, 572), (1110, 572), 16),
    ((1002, 490), (1046, 556), 24),
    ((1342, 382), (1392, 382), 30),
]

# bateaux vus du dessus : (centre, longueur, largeur, angle de la proue en degrés (0 = vers la droite), voile)
BATEAUX = [
    ((932, 707), 118, 34, 180, False),
    ((915, 847), 165, 44, 180, True),
    ((428, 1012), 195, 54, 98, True)       # cap vers le bas : il quitte la carte,
]

# tonneaux et caisses sur la place
TONNEAUX = [(1028, 602), (1044, 620), (1014, 640), (1103, 556), (1100, 622), (1060, 600)]
CAISSES = [(1050, 598), (1112, 600)]

# trésors : croix rouges (coordonnées de la capture, placées par le joueur sur l'aperçu)
TRESORS = [(1440, 355), (1155, 537), (853, 633), (1068, 1122)]

VILLAGE = (975, 470, 1215, 905)       # pas de palmiers dans cette zone
CABANE = (1320, 340, 1460, 445)


def contour(d, epaisseur=1.6):
    return np.maximum(d, -(d + epaisseur))


def maison_dessus(encre, gomme, rect):
    x0, y0, x1, y1 = rect
    (ax, ay), (bx, by) = ct.carte_xy(x0, y0), ct.carte_xy(x1, y1)
    coins = [(ax, ay), (bx, ay), (bx, by), (ax, by)]
    boite = (ax - 6, ay - 6, bx + 6, by + 6)
    gomme.tampon(boite, lambda X, Y: poly(X, Y, coins))
    vertical = (by - ay) >= (bx - ax)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    if vertical:
        faitage = ((mx, ay), (mx, by))
        ombre = [(mx, ay), (bx, ay), (bx, by), (mx, by)]
    else:
        faitage = ((ax, my), (bx, my))
        ombre = [(ax, my), (bx, my), (bx, by), (ax, by)]

    def f(X, Y):
        d = contour(poly(X, Y, coins), 2.4)
        d = np.minimum(d, seg(X, Y, faitage[0], faitage[1], 1.4))
        # versant à l'ombre hachuré (lignes de tuiles)
        rayure = np.abs(((Y if vertical else X) % 6.0) - 3.0) - 2.2
        d = np.minimum(d, np.maximum(poly(X, Y, ombre), rayure))
        return d

    encre.tampon(boite, f)


def planches(encre, gomme, a, b, larg):
    (ax, ay), (bx, by) = ct.carte_xy(*a), ct.carte_xy(*b)
    larg *= ct.ECH
    lg = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / lg, (by - ay) / lg
    nx, ny = -uy * larg / 2, ux * larg / 2
    coins = [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]
    xs = [p[0] for p in coins]
    ys = [p[1] for p in coins]
    boite = (min(xs) - 6, min(ys) - 6, max(xs) + 6, max(ys) + 6)
    gomme.tampon(boite, lambda X, Y: poly(X, Y, coins))

    def f(X, Y):
        p = poly(X, Y, coins)
        d = contour(p, 1.8)
        le_long = (X - ax) * ux + (Y - ay) * uy          # coordonnée le long du ponton
        joint = np.abs((le_long % 9.0) - 4.5) - 3.9       # bois plein, joints clairs
        d = np.minimum(d, np.maximum(p, joint))
        return d

    encre.tampon(boite, f)


def bateau_dessus(encre, gomme, centre, longueur, largeur, angle, voile):
    cx, cy = ct.carte_xy(*centre)
    L, l = longueur * ct.ECH / 2, largeur * ct.ECH / 2
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux

    def pt(s, t):          # s le long (proue +1), t en travers
        return (cx + ux * s * L + vx * t * l, cy + uy * s * L + vy * t * l)

    def demi_largeur(s):        # proue effilée (s > 0), poupe arrondie et coupée (s = -0.92)
        if s > 0:
            return math.sqrt(max(0.0, 1 - s ** 2.2))
        return 0.9 + 0.1 * math.sqrt(max(0.0, 1 - (s / 0.92) ** 8))

    abscisses = [-0.92 + 1.92 * i / 12 for i in range(13)]
    coque = [pt(s, demi_largeur(s)) for s in abscisses] + [pt(s, -demi_largeur(s)) for s in reversed(abscisses)]
    interieur = [(cx + (x - cx) * 0.78, cy + (y - cy) * 0.78) for x, y in coque]
    r = max(L, l) + 30
    boite = (cx - r, cy - r, cx + r, cy + r)
    gomme.tampon(boite, lambda X, Y: poly(X, Y, coque) - 2)
    mat = pt(0.05, 0)
    beaupre = (pt(1.0, 0), pt(1.35, 0))

    def f(X, Y):
        d = contour(poly(X, Y, coque), 2.4)
        d = np.minimum(d, contour(poly(X, Y, interieur), 1.2))
        # bordages
        le_long = (X - cx) * ux + (Y - cy) * uy
        en_travers = (X - cx) * vx + (Y - cy) * vy
        planche = np.abs((en_travers % 7.0) - 3.5) - 2.9
        d = np.minimum(d, np.maximum(poly(X, Y, interieur), np.maximum(planche, np.abs(le_long) - L * 0.55)))
        d = np.minimum(d, cercle(X, Y, mat, 4.5))
        d = np.minimum(d, seg(X, Y, beaupre[0], beaupre[1], 1.6))
        if voile:          # vergue et voile gonflée, vues du dessus
            p0, p1 = pt(0.05, -2.1), pt(0.05, 2.1)
            d = np.minimum(d, seg(X, Y, p0, p1, 1.8))
            arc = [pt(0.05 + 0.22 * math.sin(math.pi * k / 10), -2.1 + 4.2 * k / 10) for k in range(11)]
            d = np.minimum(d, ligne(X, Y, arc, 1.4))
        # sillage
        for sgn in (1, -1):
            sil = [pt(-1.0 - 0.25 * k, sgn * (0.5 + 0.35 * k)) for k in range(4)]
            d = np.minimum(d, ligne(X, Y, sil, 1.2, 0.5))
        return d

    encre.tampon(boite, f)


def decor_village(ctx):
    encre, gomme, Xg, Yg = ctx["encre"], ctx["gomme"], ctx["Xg"], ctx["Yg"]
    for a, b, larg in PONTONS:
        planches(encre, gomme, a, b, larg)
    for rect in MAISONS:
        maison_dessus(encre, gomme, rect)
    for b in BATEAUX:
        bateau_dessus(encre, gomme, *b)
    for (x, y) in TONNEAUX:
        mx, my = ct.carte_xy(x, y)
        encre.tampon((mx - 12, my - 12, mx + 12, my + 12),
                     lambda X, Y, mx=mx, my=my: np.minimum(contour(cercle(X, Y, (mx, my), 7), 1.6),
                                                           contour(cercle(X, Y, (mx, my), 3.5), 1.0)))
    for (x, y) in CAISSES:
        mx, my = ct.carte_xy(x, y)
        c = [(mx - 7, my - 7), (mx + 7, my - 7), (mx + 7, my + 7), (mx - 7, my + 7)]
        encre.tampon((mx - 12, my - 12, mx + 12, my + 12),
                     lambda X, Y, c=c, mx=mx, my=my: np.minimum(contour(poly(X, Y, c), 1.6),
                                                                seg(X, Y, (mx - 7, my - 7), (mx + 7, my + 7), 0.9)))
    exclu = np.zeros(Xg.shape, bool)
    for (x0, y0, x1, y1) in (VILLAGE, CABANE):
        (ax, ay), (bx, by) = ct.carte_xy(x0, y0), ct.carte_xy(x1, y1)
        exclu |= (Xg > ax) & (Xg < bx) & (Yg > ay) & (Yg < by)
    return exclu


def analyser_village():
    import bpy
    im = bpy.data.images.load(ct.SOURCE)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(im)
    px = np.stack([ct.flou(px[..., k], 1) for k in range(3)], -1)
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    rg, gb = r - g, g - b

    sol = gb > 0.065                                   # sable, herbe, chemins (pas l'eau, ni le bois)
    rocher = (gb < 0.015) & (rg > -0.1)
    terre = ct.remplir_trous(ct.dilater(ct.eroder(sol, 5), 5))
    terre_ou_rocher = ct.remplir_trous(ct.dilater(ct.eroder(terre | rocher, 3), 3))
    roc = ct.dilater(ct.eroder(rocher & terre_ou_rocher, 3), 3)
    sable = terre & (rg > 0.04)
    return dict(terre=terre_ou_rocher, roc=roc, sable=sable)


VUE_VILLAGE = dict(
    analyser=analyser_village,
    sentiers=SENTIERS,
    style_sentiers=dict(pas=20, demi=4.5, r=2.4),
    decor=decor_village,
    echelle=1.5,
    pas_palmiers=52,
    taille_palmiers=(22, 28),
    marge_cote=24,
    taille_vagues=34,
    vagues=((620, 200), (240, 560), (560, 450), (130, 860), (660, 860), (700, 1100), (200, 1120), (1000, 260)),
    rose=(250, 270, 140),
)


def ajouter_tresors(cfg):
    return dict(cfg, croix=[ct.carte_xy(x, y) for x, y in TRESORS], taille_croix=24)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    fichiers = [a for a in args if not a.startswith("--")]
    sortie = fichiers[0] if fichiers else os.path.join(ct.ICI, "..", "..", "Assets", "_Project", "Art", "Textures", "Carte",
                                               "CarteVillage.png")
    ct.regler_vue(os.path.join(ct.ICI, "references", "village_vue_dessus.webp"), (0, 2000, 0, 1197))
    cfg = VUE_VILLAGE if "--sans-croix" in args else ajouter_tresors(VUE_VILLAGE)
    ct.composer(sortie, cfg)


main()
