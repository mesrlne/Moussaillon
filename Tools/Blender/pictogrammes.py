"""
Pictogrammes peints pour les panneaux (PNG transparents : rouge = à faire, vert = terminé) :
  Sauter  : bonhomme qui saute en l'air
  Voile   : mât avec sa voile
  Canon   : canon sur son affût avec des boulets

Dessin vectoriel en "champs de distance" (numpy), anti-aliasé, avec un léger
effet de peinture usée. Utilise le Python de Blender (numpy + écriture PNG).

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/pictogrammes.py -- DOSSIER_SORTIE
"""
import math
import os
import sys

import bpy
import numpy as np

TAILLE = 512
COULEURS = {
    "Rouge": (0.58, 0.11, 0.08),
    "Vert": (0.17, 0.42, 0.14),   # épreuve terminée
}

# Grille de coordonnées dans [0, 1] (y vers le haut)
_ys, _xs = np.mgrid[0:TAILLE, 0:TAILLE]
X = (_xs + 0.5) / TAILLE
Y = (_ys + 0.5) / TAILLE


# --- formes de base : distance signée (négatif = dedans) -------------------
def cercle(cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r


def trait(a, b, r):
    """Segment épais à bouts ronds."""
    ax, ay = a
    bx, by = b
    px, py = X - ax, Y - ay
    dx, dy = bx - ax, by - ay
    h = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(px - dx * h, py - dy * h) - r


def trait_conique(a, b, r0, r1, n=10):
    d = None
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
        p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
        di = trait(p0, p1, r0 + (r1 - r0) * (t0 + t1) / 2)
        d = di if d is None else np.minimum(d, di)
    return d


def polygone(pts):
    pts = np.asarray(pts, dtype=float)
    d = np.full(X.shape, np.inf)
    dedans = np.zeros(X.shape, dtype=bool)
    for i in range(len(pts)):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
        px, py = X - ax, Y - ay
        dx, dy = bx - ax, by - ay
        h = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.minimum(d, np.hypot(px - dx * h, py - dy * h))
        croise = ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay + 1e-12) + ax)
        dedans ^= croise
    return np.where(dedans, -d, d)


def union(*ds):
    return np.minimum.reduce(ds)


def moins(d, trou, marge=0.0):
    """Retire 'trou' (agrandi de 'marge') de 'd'."""
    return np.maximum(d, -(trou - marge))


# --- les trois dessins -----------------------------------------------------
def sauter():
    """Bonhomme qui saute sur place : bras en V, genoux repliés, pieds décollés du sol."""
    tete = cercle(0.5, 0.815, 0.072)
    corps = trait((0.5, 0.7), (0.5, 0.5), 0.05)
    bras = None
    jambes = None
    for s in (1, -1):
        b = union(trait((0.5, 0.675), (0.5 + 0.1 * s, 0.765), 0.034),
                  trait((0.5 + 0.1 * s, 0.765), (0.5 + 0.16 * s, 0.885), 0.032))
        j = union(trait((0.5, 0.5), (0.5 + 0.11 * s, 0.425), 0.04),
                  trait((0.5 + 0.11 * s, 0.425), (0.5 + 0.08 * s, 0.31), 0.036))
        bras = b if bras is None else union(bras, b)
        jambes = j if jambes is None else union(jambes, j)
    bonhomme = union(tete, corps, bras, jambes)
    # petits traits sous les pieds : il décolle
    elan = union(trait((0.41, 0.19), (0.41, 0.25), 0.015), trait((0.5, 0.17), (0.5, 0.25), 0.015),
                 trait((0.59, 0.19), (0.59, 0.25), 0.015))
    sol = trait((0.3, 0.1), (0.7, 0.1), 0.02)
    return union(bonhomme, elan, sol)


def voile():
    mat = trait((0.5, 0.1), (0.5, 0.9), 0.03)
    vergue_haut = trait((0.24, 0.78), (0.76, 0.78), 0.022)
    vergue_bas = trait((0.27, 0.35), (0.73, 0.35), 0.02)
    # voile gonflée par le vent
    pts = []
    n = 16
    for i in range(n + 1):                      # côté gauche, de haut en bas
        t = i / n
        pts.append((0.27 - 0.06 * math.sin(math.pi * t), 0.755 - 0.37 * t))
    for i in range(1, n):                       # bas, de gauche à droite (bombé)
        t = i / n
        pts.append((0.27 + 0.46 * t, 0.385 - 0.045 * math.sin(math.pi * t)))
    for i in range(n + 1):                      # côté droit, de bas en haut
        t = i / n
        pts.append((0.73 + 0.06 * math.sin(math.pi * t), 0.385 + 0.37 * t))
    toile = polygone(pts)
    toile = moins(toile, union(mat, vergue_haut, vergue_bas), 0.022)
    fanion = polygone([(0.515, 0.965), (0.69, 0.93), (0.6, 0.915), (0.67, 0.895), (0.515, 0.885)])
    vagues = None
    for k in range(2):
        x0 = 0.14 + k * 0.40
        n = 14
        for j in range(n):
            t0, t1 = j / n, (j + 1) / n
            seg = trait((x0 + 0.32 * t0, 0.1 + 0.03 * math.sin(2 * math.pi * t0)),
                        (x0 + 0.32 * t1, 0.1 + 0.03 * math.sin(2 * math.pi * t1)), 0.017)
            vagues = seg if vagues is None else np.minimum(vagues, seg)
    vagues = moins(vagues, mat, 0.03)
    return union(mat, vergue_haut, vergue_bas, toile, fanion, vagues)


def canon():
    ang = math.radians(20)
    culasse = (0.2, 0.45)
    bouche = (culasse[0] + 0.64 * math.cos(ang), culasse[1] + 0.64 * math.sin(ang))
    fut = trait_conique(culasse, bouche, 0.088, 0.062)
    perp = (-math.sin(ang), math.cos(ang))
    bague = trait((bouche[0] - 0.02 * math.cos(ang) + perp[0] * 0.08, bouche[1] - 0.02 * math.sin(ang) + perp[1] * 0.08),
                  (bouche[0] - 0.02 * math.cos(ang) - perp[0] * 0.08, bouche[1] - 0.02 * math.sin(ang) - perp[1] * 0.08),
                  0.022)
    bague2 = trait((0.44 + perp[0] * 0.1, 0.537 + perp[1] * 0.1), (0.44 - perp[0] * 0.1, 0.537 - perp[1] * 0.1), 0.02)
    bouton = cercle(0.135, 0.425, 0.04)
    tube = union(fut, bague, bague2, bouton)
    trou_bouche = cercle(bouche[0] + 0.004, bouche[1], 0.028)
    tube = moins(tube, trou_bouche)

    roue_c = (0.42, 0.3)
    roue = moins(cercle(*roue_c, 0.155), cercle(*roue_c, 0.115))
    rayons = None
    for k in range(6):
        a = math.pi * k / 3 + 0.3
        r = trait(roue_c, (roue_c[0] + 0.12 * math.cos(a), roue_c[1] + 0.12 * math.sin(a)), 0.016)
        rayons = r if rayons is None else np.minimum(rayons, r)
    roue = union(roue, rayons, cercle(*roue_c, 0.035))
    affut = polygone([(0.16, 0.2), (0.7, 0.2), (0.63, 0.35), (0.23, 0.43)])
    affut = moins(affut, cercle(*roue_c, 0.155), 0.018)
    dessous = union(roue, affut)
    dessous = moins(dessous, tube, 0.02)

    boulets = union(cercle(0.79, 0.19, 0.052), cercle(0.895, 0.19, 0.052), cercle(0.842, 0.282, 0.052))
    return union(tube, dessous, boulets)


# --- rendu -----------------------------------------------------------------
def bruit(echelle, graine):
    """Bruit lisse (valeurs interpolées) en [0, 1]."""
    rng = np.random.default_rng(graine)
    n = int(TAILLE / echelle) + 2
    g = rng.random((n, n))
    fy, fx = Y * TAILLE / echelle, X * TAILLE / echelle
    i0, j0 = fy.astype(int), fx.astype(int)
    ty, tx = fy - i0, fx - j0
    ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    a, b = g[i0, j0], g[i0, j0 + 1]
    c, d = g[i0 + 1, j0], g[i0 + 1, j0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def rendre(d, couleur, chemin, graine):
    # bords légèrement irréguliers + petites zones écaillées (peinture usée)
    d = d + (bruit(6, graine) - 0.5) * 0.006
    ecailles = bruit(10, graine + 1) * 0.6 + bruit(3, graine + 2) * 0.4
    alpha = np.clip(0.5 - d * TAILLE, 0, 1)
    alpha *= np.clip((ecailles - 0.2) * 6, 0, 1) * 0.15 + 0.85 * np.clip((ecailles - 0.13) * 12, 0, 1)
    alpha *= 0.92
    img = np.zeros((TAILLE, TAILLE, 4), dtype=np.float32)
    img[..., 0], img[..., 1], img[..., 2] = couleur
    img[..., 3] = alpha
    im = bpy.data.images.new(os.path.basename(chemin), TAILLE, TAILLE, alpha=True)
    im.pixels = img.ravel()
    im.filepath_raw = chemin
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)
    print("image:", chemin)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    dossier = args[0] if args else os.path.join(os.path.dirname(__file__), "..", "..", "Assets", "_Project",
                                                "Art", "Textures", "Panneaux")
    os.makedirs(dossier, exist_ok=True)
    for k, (nom, fn) in enumerate((("Sauter", sauter), ("Voile", voile), ("Canon", canon))):
        d = fn()
        for nom_c, coul in COULEURS.items():
            rendre(d, coul, os.path.join(dossier, f"Picto_{nom}_{nom_c}.png"), graine=10 * k)


main()
