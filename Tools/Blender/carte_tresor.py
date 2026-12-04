"""
Carte au trésor de l'île, sur parchemin (sans croix : à placer soi-même).

Le contour de l'île, des îlots, des rochers, des chemins et de la mare est extrait
de la vue du dessus (references/ile_vue_dessus.webp), puis redessiné à l'encre :
littoral avec lignes d'eau, rochers hachurés, palmiers, sentiers en pointillés,
village et pontons, rose des vents, navire, vagues, parchemin brûlé et plié.

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/carte_tresor.py -- [FICHIER_SORTIE.png]
"""
import math
import os
import sys

import bpy
import numpy as np

ICI = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(ICI, "references", "ile_vue_dessus.webp")

# Zone de la capture reprise sur la carte (pixels de la capture)
CX0, CX1, CY0, CY1 = 215, 1545, 40, 1120
W = 2048
H = int(round(W * (CY1 - CY0) / (CX1 - CX0)))
ECH = W / (CX1 - CX0)          # pixels carte par pixel capture

# Sentiers relevés sur la capture (pixels de la capture)
SENTIERS = [
    [(538, 424), (565, 419), (605, 405), (655, 395), (705, 384), (742, 371), (762, 358)],
    [(566, 422), (574, 448), (569, 478), (556, 496)],
    [(940, 424), (938, 470), (935, 530), (932, 566)],
    [(944, 452), (990, 470), (1060, 485), (1120, 490), (1163, 486)],
    [(928, 640), (930, 662)],
    [(912, 712), (870, 721), (836, 714), (812, 690), (798, 656), (790, 632)],
]
CLAIRIERE = (930, 603, 16, 36)      # cercle de pierres (centre, demi-axes)

PAPIER = np.array([0.87, 0.76, 0.55])
ENCRE = np.array([0.24, 0.14, 0.07])
ROUGE = np.array([0.62, 0.08, 0.05])
RNG = np.random.default_rng(7)


# --- outils raster ----------------------------------------------------------
def flou(m, r):
    """Flou ~gaussien (3 flous boîte de rayon r)."""
    r = int(r)
    if r < 1:
        return m.astype(np.float32)
    m = m.astype(np.float32)
    for _ in range(3):
        for ax in (0, 1):
            p = np.pad(m, [(r + 1, r), (0, 0)] if ax == 0 else [(0, 0), (r + 1, r)], mode="edge")
            c = np.cumsum(p, axis=ax)
            if ax == 0:
                m = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
            else:
                m = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return m


def dilater(m, n=1):
    for i in range(n):
        g = m.copy()
        g[1:] |= m[:-1]
        g[:-1] |= m[1:]
        g[:, 1:] |= m[:, :-1]
        g[:, :-1] |= m[:, 1:]
        if i % 2:                     # alterne croix / carré -> disque à peu près rond
            g[1:, 1:] |= m[:-1, :-1]
            g[:-1, :-1] |= m[1:, 1:]
            g[1:, :-1] |= m[:-1, 1:]
            g[:-1, 1:] |= m[1:, :-1]
        m = g
    return m


def eroder(m, n=1):
    return ~dilater(~m, n)


def distance(m, nmax):
    """Distance (en pixels, plafonnée) au masque m, pour les pixels hors de m."""
    d = np.full(m.shape, float(nmax), np.float32)
    cur = m.copy()
    d[cur] = 0
    for i in range(1, nmax):
        nxt = dilater(cur, 1) if i % 2 else dilater_carre(cur)
        d[nxt & ~cur] = i
        cur = nxt
    return d


def dilater_carre(m):
    g = dilater(m, 1)
    g[1:, 1:] |= m[:-1, :-1]
    g[:-1, :-1] |= m[1:, 1:]
    g[1:, :-1] |= m[:-1, 1:]
    g[:-1, 1:] |= m[1:, :-1]
    return g


def remplir_trous(m):
    """Remplit tout ce qui n'est pas relié au bord de l'image."""
    dehors = np.zeros_like(m)
    dehors[0, :] = dehors[-1, :] = True
    dehors[:, 0] = dehors[:, -1] = True
    dehors &= ~m
    libre = ~m
    for i in range(5000):
        n = dilater(dehors, 1) & libre
        if i % 25 == 0 and (n == dehors).all():
            break
        dehors = n
    return ~dehors


def vers_carte(m):
    """Rééchantillonne un champ de la capture vers la carte (bilinéaire)."""
    ys = CY0 + (np.arange(H) + 0.5) / ECH - 0.5
    xs = CX0 + (np.arange(W) + 0.5) / ECH - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, m.shape[0] - 2)
    x0 = np.clip(np.floor(xs).astype(int), 0, m.shape[1] - 2)
    ty = np.clip(ys - y0, 0, 1)[:, None]
    tx = np.clip(xs - x0, 0, 1)[None, :]
    m = m.astype(np.float32)
    a, b = m[y0][:, x0], m[y0][:, x0 + 1]
    c, d = m[y0 + 1][:, x0], m[y0 + 1][:, x0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def carte_xy(x, y):
    """Coordonnées capture -> carte."""
    return (x - CX0) * ECH, (y - CY0) * ECH


def bruit(echelle, graine, forme=None):
    rng = np.random.default_rng(graine)
    h, w = forme or (H, W)
    ny, nx = int(h / echelle) + 3, int(w / echelle) + 3
    g = rng.random((ny, nx)).astype(np.float32)
    fy = np.arange(h)[:, None] / echelle
    fx = np.arange(w)[None, :] / echelle
    i0, j0 = fy.astype(int), fx.astype(int)
    ty, tx = fy - i0, fx - j0
    ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    return ((g[i0, j0] * (1 - tx) + g[i0, j0 + 1] * tx) * (1 - ty)
            + (g[i0 + 1, j0] * (1 - tx) + g[i0 + 1, j0 + 1] * tx) * ty)


def fbm(echelles, graine):
    t, s = 0, 0
    for k, e in enumerate(echelles):
        poids = 1 / (k + 1)
        t = t + bruit(e, graine + k) * poids
        s += poids
    return t / s


# --- formes en distance signée (coordonnées absolues en pixels) -------------
def seg(X, Y, a, b, r):
    ax, ay = a
    bx, by = b
    px, py = X - ax, Y - ay
    dx, dy = bx - ax, by - ay
    h = np.clip((px * dx + py * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
    return np.hypot(px - dx * h, py - dy * h) - r


def ligne(X, Y, pts, r0, r1=None):
    r1 = r0 if r1 is None else r1
    d = None
    n = len(pts) - 1
    for i in range(n):
        di = seg(X, Y, pts[i], pts[i + 1], r0 + (r1 - r0) * (i + 0.5) / n)
        d = di if d is None else np.minimum(d, di)
    return d


def poly(X, Y, pts):
    pts = np.asarray(pts, dtype=float)
    d = np.full(X.shape, np.inf)
    dedans = np.zeros(X.shape, dtype=bool)
    for i in range(len(pts)):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
        px, py = X - ax, Y - ay
        dx, dy = bx - ax, by - ay
        h = np.clip((px * dx + py * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.minimum(d, np.hypot(px - dx * h, py - dy * h))
        dedans ^= ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / (by - ay + 1e-12) + ax)
    return np.where(dedans, -d, d)


def cercle(X, Y, c, r):
    return np.hypot(X - c[0], Y - c[1]) - r


class Calque:
    """Couche d'encre (alpha). On y tamponne des formes sur des zones locales."""

    def __init__(self):
        self.a = np.zeros((H, W), np.float32)

    def tampon(self, boite, f, force=1.0, plein=True):
        x0, y0, x1, y1 = [int(v) for v in boite]
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, W), min(y1, H)
        if x1 <= x0 or y1 <= y0:
            return
        Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
        d = f(X, Y)
        al = np.clip(0.5 - d, 0, 1) * force
        zone = self.a[y0:y1, x0:x1]
        np.maximum(zone, al, out=zone)

    def gommer(self, boite, f):
        x0, y0, x1, y1 = [int(v) for v in boite]
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, W), min(y1, H)
        Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
        self.a[y0:y1, x0:x1] *= np.clip(f(X, Y) + 0.5, 0, 1)


# --- analyse de la capture ---------------------------------------------------
def analyser():
    im = bpy.data.images.load(SOURCE)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(im)
    px = np.stack([flou(px[..., k], 1) for k in range(3)], -1)
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    rg, gb = r - g, g - b

    herbe_sable = (gb > 0.025) | (rg > -0.065)
    rocher = (gb < -0.016) & (rg > -0.135)
    # retire les traits fins (grille de l'éditeur, pontons, reflets) puis bouche les trous
    terre = dilater(eroder(herbe_sable, 5), 5)
    terre = remplir_trous(terre)
    terre_ou_rocher = remplir_trous(dilater(eroder(terre | rocher, 3), 3))

    interieur = eroder(terre, 9)
    mare = interieur & (rg < -0.15) & (gb < 0.02) & ~rocher
    mare = dilater(eroder(mare, 3), 3)
    roc = dilater(eroder(rocher & terre_ou_rocher, 2), 2)
    sentier = interieur & (rg > -0.122) & (rg < -0.07) & (gb > 0.025)
    clairiere = interieur & (rg > -0.07) & (gb > -0.01)
    return dict(terre=terre_ou_rocher, ile=terre, roc=roc, mare=mare, sentier=sentier, clairiere=clairiere)


# --- dessins ----------------------------------------------------------------
def palmier(cal, cx, cy, s, graine):
    rng = np.random.default_rng(graine)
    pench = rng.uniform(-0.35, 0.35)
    haut = (cx + pench * s, cy - 1.0 * s)
    tronc = [(cx, cy), (cx + pench * 0.45 * s, cy - 0.5 * s), haut]
    feuilles = []
    n = 6
    for k in range(n):
        ang = -math.pi / 2 + (k - (n - 1) / 2) * 0.62 + rng.uniform(-0.12, 0.12)
        lg = s * rng.uniform(0.62, 0.8)
        pts = [haut]
        for t in (0.35, 0.7, 1.0):
            px = haut[0] + math.cos(ang) * lg * t * 1.25
            py = haut[1] + math.sin(ang) * lg * t + (t * t) * lg * 0.85
            pts.append((px, py))
        feuilles.append(pts)

    def f(X, Y):
        d = ligne(X, Y, tronc, 0.11 * s, 0.07 * s)
        for p in feuilles:
            d = np.minimum(d, ligne(X, Y, p, 0.1 * s, 0.025 * s))
        d = np.minimum(d, seg(X, Y, (cx - 0.3 * s, cy + 0.05 * s), (cx + 0.32 * s, cy + 0.05 * s), 0.035 * s))
        return d

    cal.tampon((cx - 2 * s, cy - 2.2 * s, cx + 2 * s, cy + 0.6 * s), f)


def maison(cal, cx, cy, s, gomme):
    corps = [(cx - s, cy - 0.2 * s), (cx + s, cy - 0.2 * s), (cx + s, cy + 0.8 * s), (cx - s, cy + 0.8 * s)]
    toit = [(cx - 1.25 * s, cy - 0.15 * s), (cx, cy - 1.1 * s), (cx + 1.25 * s, cy - 0.15 * s)]
    boite = (cx - 2 * s, cy - 2 * s, cx + 2 * s, cy + 2 * s)
    gomme.tampon(boite, lambda X, Y: np.minimum(poly(X, Y, corps), poly(X, Y, toit)) - 3)

    def f(X, Y):
        contour = np.maximum(poly(X, Y, corps), -(poly(X, Y, corps) + 1.6))
        t = poly(X, Y, toit)
        porte = poly(X, Y, [(cx - 0.22 * s, cy + 0.25 * s), (cx + 0.22 * s, cy + 0.25 * s),
                            (cx + 0.22 * s, cy + 0.8 * s), (cx - 0.22 * s, cy + 0.8 * s)])
        return np.minimum(np.minimum(contour, t), porte)

    cal.tampon(boite, f)


def navire(cal, cx, cy, s):
    coque = [(cx - 1.4 * s, cy), (cx + 1.5 * s, cy), (cx + 1.05 * s, cy + 0.45 * s), (cx - 1.0 * s, cy + 0.45 * s)]
    voiles = [
        [(cx - 0.75 * s, cy - 0.15 * s), (cx - 0.65 * s, cy - 1.2 * s), (cx + 0.05 * s, cy - 1.15 * s),
         (cx - 0.05 * s, cy - 0.2 * s)],
        [(cx + 0.2 * s, cy - 0.2 * s), (cx + 0.3 * s, cy - 1.55 * s), (cx + 1.0 * s, cy - 1.5 * s),
         (cx + 0.9 * s, cy - 0.25 * s)],
    ]

    def f(X, Y):
        d = poly(X, Y, coque)
        for v in voiles:
            pv = poly(X, Y, v)
            d = np.minimum(d, np.maximum(pv, -(pv + 1.8)))       # voile en contour
            d = np.minimum(d, np.maximum(pv, seg(X, Y, (v[0][0], (v[0][1] + v[1][1]) / 2),
                                                 (v[3][0], (v[2][1] + v[3][1]) / 2), 0.9)))
        d = np.minimum(d, seg(X, Y, (cx - 0.4 * s, cy), (cx - 0.35 * s, cy - 1.45 * s), 1.6))
        d = np.minimum(d, seg(X, Y, (cx + 0.6 * s, cy), (cx + 0.62 * s, cy - 1.85 * s), 1.6))
        d = np.minimum(d, poly(X, Y, [(cx + 0.62 * s, cy - 1.85 * s), (cx + 1.0 * s, cy - 1.75 * s),
                                      (cx + 0.62 * s, cy - 1.65 * s)]))
        d = np.minimum(d, seg(X, Y, (cx + 1.5 * s, cy), (cx + 2.0 * s, cy - 0.35 * s), 1.2))
        for k in range(3):     # vagues sous la coque
            x = cx - 1.5 * s + k * 1.1 * s
            d = np.minimum(d, ligne(X, Y, [(x, cy + 0.7 * s), (x + 0.3 * s, cy + 0.6 * s), (x + 0.6 * s, cy + 0.7 * s),
                                           (x + 0.9 * s, cy + 0.6 * s)], 1.0))
        return d

    cal.tampon((cx - 2.5 * s, cy - 2.5 * s, cx + 2.5 * s, cy + 1.3 * s), f)


def vagues(cal, cx, cy, s):
    def f(X, Y):
        d = None
        for k, (ox, oy) in enumerate(((0, 0), (0.7 * s, 0.55 * s))):
            pts = [(cx + ox + s * (t / 6 - 0.5), cy + oy - 0.18 * s * math.sin(t / 6 * 2 * math.pi)) for t in range(7)]
            dk = ligne(X, Y, pts, 1.3, 0.6)
            d = dk if d is None else np.minimum(d, dk)
        return d

    cal.tampon((cx - s, cy - s, cx + 1.6 * s, cy + s), f, force=0.75)


def rose_des_vents(cal, gomme, cx, cy, R):
    gomme.tampon((cx - R * 1.3, cy - R * 1.5, cx + R * 1.3, cy + R * 1.3), lambda X, Y: cercle(X, Y, (cx, cy), R * 1.08))

    def f(X, Y):
        d = np.maximum(cercle(X, Y, (cx, cy), R), -cercle(X, Y, (cx, cy), R - 2.2))
        d = np.minimum(d, np.maximum(cercle(X, Y, (cx, cy), R * 0.82), -cercle(X, Y, (cx, cy), R * 0.82 - 1.2)))
        for k in range(32):                      # graduations
            a = k * math.pi / 16
            l = 0.12 if k % 4 else 0.0
            d = np.minimum(d, seg(X, Y, (cx + math.cos(a) * R * 0.82, cy + math.sin(a) * R * 0.82),
                                  (cx + math.cos(a) * R * (0.95 - l), cy + math.sin(a) * R * (0.95 - l)), 0.8))
        return d

    cal.tampon((cx - R * 1.3, cy - R * 1.3, cx + R * 1.3, cy + R * 1.3), f)

    def branches(longueur, largeur, decal, pleine):
        for k in range(4):
            a = decal + k * math.pi / 2
            pt = (cx + math.cos(a) * longueur, cy + math.sin(a) * longueur)
            g = (cx + math.cos(a + math.pi / 2) * largeur, cy + math.sin(a + math.pi / 2) * largeur)
            dr = (cx + math.cos(a - math.pi / 2) * largeur, cy + math.sin(a - math.pi / 2) * largeur)
            moitie_g = [(cx, cy), g, pt]
            moitie_d = [(cx, cy), pt, dr]
            gomme.tampon((cx - R, cy - R, cx + R, cy + R),
                         lambda X, Y: np.minimum(poly(X, Y, moitie_g), poly(X, Y, moitie_d)) - 1)
            cal.tampon((cx - R, cy - R, cx + R, cy + R), lambda X, Y: poly(X, Y, moitie_g))     # moitié pleine
            cal.tampon((cx - R, cy - R, cx + R, cy + R),
                       lambda X, Y: np.maximum(poly(X, Y, moitie_d), -(poly(X, Y, moitie_d) + 1.5)))

    branches(R * 0.62, R * 0.09, math.pi / 4, False)
    branches(R * 1.0, R * 0.13, -math.pi / 2, True)
    cal.tampon((cx - 8, cy - 8, cx + 8, cy + 8), lambda X, Y: cercle(X, Y, (cx, cy), 3.2))
    # N au-dessus
    ny = cy - R * 1.22
    h = R * 0.13
    cal.tampon((cx - 20, ny - 25, cx + 20, ny + 25),
               lambda X, Y: ligne(X, Y, [(cx - h * 0.6, ny + h), (cx - h * 0.6, ny - h), (cx + h * 0.6, ny + h),
                                         (cx + h * 0.6, ny - h)], 2.0))


def croix_peinte(cal, cx, cy, s, graine):
    """X tracé en deux coups de pinceau : épais au départ, effilé à la fin, un peu de travers."""
    rng = np.random.default_rng(100 + graine)
    traits = []
    for ang in (45, 135):
        a = math.radians(ang + rng.uniform(-8, 8))
        lg = s * rng.uniform(0.95, 1.1)
        dx, dy = math.cos(a) * lg, math.sin(a) * lg
        courbe = rng.uniform(-0.12, 0.12) * lg
        nx, ny = -math.sin(a) * courbe, math.cos(a) * courbe
        pts = [(cx - dx, cy - dy), (cx - dx * 0.3 + nx, cy - dy * 0.3 + ny), (cx + dx * 0.4 + nx, cy + dy * 0.4 + ny),
               (cx + dx, cy + dy)]
        traits.append(pts)

    def f(X, Y):
        d = None
        for pts in traits:
            dk = ligne(X, Y, pts, s * 0.19, s * 0.07)
            d = dk if d is None else np.minimum(d, dk)
        return d

    cal.tampon((cx - 2 * s, cy - 2 * s, cx + 2 * s, cy + 2 * s), f)


# --- composition ------------------------------------------------------------
def regler_vue(source, zone, largeur=2048):
    """Choisit la capture et la zone reprise ; fixe la taille de la carte."""
    global SOURCE, CX0, CX1, CY0, CY1, W, H, ECH
    SOURCE = source
    CX0, CX1, CY0, CY1 = zone
    W = largeur
    H = int(round(W * (CY1 - CY0) / (CX1 - CX0)))
    ECH = W / (CX1 - CX0)


def pointilles(encre, chemins, pas=15, demi=3.0, r=1.8):
    """Sentiers en tirets courts. Renvoie le tracé (masque fin)."""
    trace = np.zeros((H, W), bool)
    for chemin in chemins:
        pts = [carte_xy(*p) for p in chemin]
        reste = 0.0
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            lg = math.hypot(bx - ax, by - ay)
            ux, uy = (bx - ax) / lg, (by - ay) / lg
            t = reste
            while t < lg:
                x, y = ax + ux * t, ay + uy * t
                encre.tampon((x - 12, y - 12, x + 12, y + 12),
                             lambda X, Y, x=x, y=y, ux=ux, uy=uy: seg(X, Y, (x - ux * demi, y - uy * demi),
                                                                     (x + ux * demi, y + uy * demi), r), force=0.9)
                t += pas
            reste = t - lg
            n = int(lg) + 1
            xs_ = np.clip(np.linspace(ax, bx, n).astype(int), 0, W - 1)
            ys_ = np.clip(np.linspace(ay, by, n).astype(int), 0, H - 1)
            trace[ys_, xs_] = True
    return trace


def composer(sortie, cfg):
    os.makedirs(os.path.dirname(os.path.abspath(sortie)), exist_ok=True)
    e = cfg.get("echelle", 1.0)

    z = cfg["analyser"]()
    terre = flou(vers_carte(z["terre"]), 3) > 0.5
    roc = flou(vers_carte(z["roc"]), 2) > 0.5
    mare = flou(vers_carte(z["mare"]), 2) > 0.5 if "mare" in z else np.zeros((H, W), bool)
    print("masques ok")

    d_mer = distance(terre, int(90 * e))     # distance à la côte côté mer
    d_terre = distance(~terre, 40)           # distance à la côte côté terre
    d_mer_l = flou(d_mer, 5)
    Yg, Xg = np.mgrid[0:H, 0:W].astype(np.float32)

    encre = Calque()
    gomme = Calque()

    # côte : trait principal + lignes d'eau qui s'éloignent
    bord = flou(terre.astype(np.float32), 1)
    encre.a = np.maximum(encre.a, np.clip(1.0 - np.abs(bord - 0.5) * 3.2 / e, 0, 1))
    casse = fbm((40, 14), 3)
    for k, (dist, force) in enumerate(((9, 0.75), (19, 0.55), (31, 0.4), (46, 0.26))):
        l = np.clip(1.1 - np.abs(d_mer_l - dist * e) * 1.1, 0, 1) * force
        l *= np.clip((casse - 0.25 - 0.05 * k) * 5, 0, 1)
        encre.a = np.maximum(encre.a, l)

    # plage : pointillés
    grain = RNG.random((H, W)) < 0.05
    if "sable" in z:
        plage = (flou(vers_carte(z["sable"]), 2) > 0.5) & terre & ~roc
    else:
        plage = terre & (d_terre < 11) & ~roc
    encre.a = np.maximum(encre.a, (plage & grain) * 0.7)

    # rochers : contour + hachures du côté de l'ombre + lignes de crête
    d_roc = flou(distance(~roc, int(30 * e)), 3)
    contour_roc = np.clip(1.0 - np.abs(flou(roc, 1) - 0.5) * 3.0, 0, 1)
    gx = np.zeros_like(d_roc)
    gx[:, 1:-1] = d_roc[:, 2:] - d_roc[:, :-2]
    gy = np.zeros_like(d_roc)
    gy[1:-1] = d_roc[2:] - d_roc[:-2]
    ombre = np.clip(-(gx * 0.7 + gy * 0.7) * 2.0, 0, 1)
    hach = np.clip(1.4 - np.abs(((Xg - Yg) % 7.0) - 3.5) * 1.2, 0, 1)
    encre.a = np.maximum(encre.a, contour_roc * 0.95)
    encre.a = np.maximum(encre.a, hach * ombre * roc * 0.8)
    # hachures légères sur tout le rocher, pour qu'un grand rocher ne se lise pas comme de l'eau
    hach2 = np.clip(1.2 - np.abs(((Xg + Yg) % 9.0) - 4.5) * 1.2, 0, 1)
    interieur_roc = np.clip((d_roc - 3) / 6, 0, 1) * roc
    encre.a = np.maximum(encre.a, hach2 * interieur_roc * 0.3 * np.clip((casse - 0.2) * 3, 0, 1))
    for niv in (12,):
        crete = np.clip(1.0 - np.abs(d_roc - niv * e) * 0.9, 0, 1) * 0.45 * roc
        encre.a = np.maximum(encre.a, crete * np.clip((casse - 0.3) * 4, 0, 1))

    # mare
    if mare.any():
        encre.a = np.maximum(encre.a, np.clip(1.0 - np.abs(flou(mare, 1) - 0.5) * 3.0, 0, 1))
        d_mare = flou(distance(~mare, 12), 1)
        encre.a = np.maximum(encre.a, np.clip(1 - np.abs(d_mare - 6) * 1.2, 0, 1) * mare * 0.5)

    sentier = pointilles(encre, cfg["sentiers"], **cfg.get("style_sentiers", {}))

    dessus = Calque()                        # dessins posés par-dessus (village, bateaux, rose)
    ctx = dict(encre=dessus, gomme=gomme, terre=terre, roc=roc, d_mer=d_mer, Xg=Xg, Yg=Yg)
    exclu = cfg["decor"](ctx)               # zones sans palmiers (village, clairière...)

    # palmiers
    sentier_large = dilater(sentier, int(8 * e))
    places = []
    pas_p = cfg.get("pas_palmiers", 34)
    t0, t1 = cfg.get("taille_palmiers", (14, 19))
    marge = cfg.get("marge_cote", 16)
    for gy_ in range(0, H, pas_p):
        for gx_ in range(0, W, pas_p):
            x = int(gx_ + RNG.uniform(0, pas_p))
            y = int(gy_ + RNG.uniform(0, pas_p))
            if not (0 <= x < W and 0 <= y < H):
                continue
            if not terre[y, x] or d_terre[y, x] < marge or plage[y, x]:
                continue
            if sentier_large[y, x] or mare[y, x] or exclu[y, x] or distance_min_roc(roc, x, y, int(16 * e)):
                continue
            places.append((x, y))
    for i, (x, y) in enumerate(places):
        palmier(encre, x, y, RNG.uniform(t0, t1), i)
    print("palmiers :", len(places))

    tv = cfg.get("taille_vagues", 26)
    for (x, y) in cfg["vagues"]:
        if 0 <= x < W and 0 <= y < H and d_mer[y, x] > 50:
            vagues(encre, x, y, tv)

    # lignes de rhumb depuis la rose (seulement en mer, très légères)
    rx, ry, R = cfg["rose"]
    ang = np.arctan2(Yg - ry, Xg - rx)
    rhumb = np.zeros((H, W), np.float32)
    rr = np.hypot(Xg - rx, Yg - ry)
    for k in range(16):
        a = k * math.pi / 8
        dl = np.abs(np.sin(ang - a)) * rr
        rhumb = np.maximum(rhumb, np.clip(1.0 - dl * 1.1, 0, 1) * (np.cos(ang - a) > 0))
    rhumb *= (d_mer > 22) * 0.28 * (rr > R * 1.25)
    rose_des_vents(dessus, gomme, rx, ry, R)


    # --- parchemin ---
    taches = fbm((260, 90, 30, 9), 11)
    fibres = bruit(3, 21)
    col = PAPIER[None, None, :] * (0.82 + 0.25 * taches[..., None]) * (0.97 + 0.05 * fibres[..., None])
    # quelques grosses taches d'humidité
    for (x, y, r) in ((1500, 300, 160), (600, 1300, 220), (1800, 1300, 120), (900, 500, 90)):
        x, y = x * W / 2048, y * H / 1663
        t = np.clip(1 - np.hypot(Xg - x, Yg - y) / r, 0, 1)
        anneau = np.clip(1 - np.abs(np.hypot(Xg - x, Yg - y) - r * 0.95) / 8, 0, 1)
        col *= (1 - 0.07 * t - 0.03 * anneau * (taches > 0.45))[..., None]
    # mer légèrement teintée le long des côtes, terre un peu plus chaude
    lavis_mer = np.clip(1 - d_mer / 70, 0, 1) * (~terre)
    col = col * (1 - 0.13 * lavis_mer[..., None]) + np.array([0.5, 0.64, 0.6]) * 0.13 * lavis_mer[..., None]
    col = np.where(terre[..., None], col * np.array([1.0, 1.0, 0.93]) + np.array([0.0, 0.015, 0.0]), col)
    col = np.where(roc[..., None], col * np.array([0.84, 0.84, 0.86]), col)
    col = np.where(mare[..., None], col * 0.82 + np.array([0.55, 0.66, 0.6]) * 0.18, col)

    # plis (2 verticaux, 1 horizontal)
    for x in (W / 3, 2 * W / 3):
        col *= (1 - 0.09 * np.clip(1 - np.abs(Xg - x) / 3, 0, 1) + 0.04 * np.clip(1 - np.abs(Xg - x - 6) / 6, 0, 1))[..., None]
    col *= (1 - 0.09 * np.clip(1 - np.abs(Yg - H / 2) / 3, 0, 1) + 0.04 * np.clip(1 - np.abs(Yg - H / 2 - 6) / 6, 0, 1))[..., None]

    # encre (usée par endroits) sur le papier
    usure = np.clip((fbm((25, 6), 31) - 0.18) * 4, 0.55, 1)
    sous = 1 - np.clip(gomme.a, 0, 1)        # ce qui passe sous les dessins posés est effacé
    a_encre = np.maximum(np.clip(encre.a, 0, 1) * sous, np.clip(dessus.a, 0, 1)) * usure
    a_rhumb = rhumb * (1 - np.clip(encre.a * 3, 0, 1)) * sous
    col = col * (1 - a_rhumb[..., None]) + ENCRE * a_rhumb[..., None]
    col = col * (1 - a_encre[..., None]) + ENCRE * a_encre[..., None]

    # croix rouges (trésors), peintes au pinceau par-dessus tout le reste
    if cfg.get("croix"):
        peinture = Calque()
        for i, (x, y) in enumerate(cfg["croix"]):
            croix_peinte(peinture, x, y, cfg.get("taille_croix", 26), i)
        a_rouge = peinture.a * np.clip((fbm((9, 3), 51) - 0.12) * 5, 0.65, 1)
        col = col * (1 - a_rouge[..., None]) + ROUGE * a_rouge[..., None]

    # bords déchirés et brûlés
    bord_d = np.minimum(np.minimum(Xg, W - 1 - Xg), np.minimum(Yg, H - 1 - Yg))
    dechire = bord_d - 22 - (fbm((70, 20, 6), 41) - 0.5) * 60
    brule = np.clip(1 - dechire / 55, 0, 1) ** 1.6
    col *= (1 - 0.55 * brule)[..., None]
    col = col * (1 - (np.clip(1 - dechire / 6, 0, 1) * 0.6)[..., None]) + np.array([0.12, 0.06, 0.02]) * (
        np.clip(1 - dechire / 6, 0, 1) * 0.6)[..., None]
    alpha = np.clip(dechire + 1, 0, 1)

    img = np.zeros((H, W, 4), np.float32)
    img[..., :3] = np.clip(col, 0, 1)
    img[..., 3] = alpha
    im = bpy.data.images.new("CarteTresor", W, H, alpha=True)
    im.pixels = img[::-1].ravel()
    im.filepath_raw = os.path.abspath(sortie)
    im.file_format = "PNG"
    im.save()
    print("image:", os.path.abspath(sortie), W, "x", H)


def decor_ile(ctx):
    encre, gomme, Xg, Yg = ctx["encre"], ctx["gomme"], ctx["Xg"], ctx["Yg"]
    # cercle de pierres dans la clairière
    ccx, ccy = carte_xy(CLAIRIERE[0], CLAIRIERE[1])
    rx_, ry_ = CLAIRIERE[2] * ECH, CLAIRIERE[3] * ECH
    clairiere = ((Xg - ccx) / rx_) ** 2 + ((Yg - ccy) / ry_) ** 2 < 1.4
    for k in range(14):
        a = k * 2 * math.pi / 14
        x, y = ccx + math.cos(a) * rx_, ccy + math.sin(a) * ry_
        encre.tampon((x - 8, y - 8, x + 8, y + 8), lambda X, Y, x=x, y=y: np.maximum(
            cercle(X, Y, (x, y), 4.2), -(cercle(X, Y, (x, y), 4.2) + 1.4)))
    # village et pontons (côte ouest)
    for (a, b) in (((522, 404), (466, 404)), ((522, 438), (458, 438))):
        (ax, ay), (bx, by) = carte_xy(*a), carte_xy(*b)
        encre.tampon((min(ax, bx) - 10, ay - 10, max(ax, bx) + 10, ay + 10),
                     lambda X, Y, ax=ax, ay=ay, bx=bx: np.maximum(seg(X, Y, (ax, ay), (bx, ay), 5),
                                                                  -(seg(X, Y, (ax, ay), (bx, ay), 5) + 1.6)))
    for (x, y) in ((534, 352), (536, 377), (536, 402), (536, 427), (588, 318)):
        mx, my = carte_xy(x, y)
        maison(encre, mx, my, 12, gomme)
    navire(encre, 250, 250, 46)
    vx, vy = carte_xy(540, 395)
    return clairiere | (np.hypot(Xg - vx, Yg - vy) < 95)


def distance_min_roc(roc, x, y, r):
    y0, y1, x0, x1 = max(y - r, 0), min(y + r, H), max(x - r, 0), min(x + r, W)
    return roc[y0:y1, x0:x1].any()


VUE_ILE = dict(
    analyser=analyser,
    sentiers=SENTIERS,
    decor=decor_ile,
    vagues=((420, 900), (300, 620), (1700, 1550), (1880, 1150), (1450, 120), (900, 120), (1250, 1500),
            (620, 1420), (1900, 520), (1180, 1070)),
    rose=(190, 1663 - 240, 120),
)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sortie = args[0] if args else os.path.join(ICI, "..", "..", "Assets", "_Project", "Art", "Textures", "Carte",
                                               "CarteTresor.png")
    regler_vue(os.path.join(ICI, "references", "ile_vue_dessus.webp"), (215, 1545, 40, 1120))
    composer(sortie, VUE_ILE)


if __name__ == "__main__":
    main()
