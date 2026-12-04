"""
Animations du moussaillon (joueur).

Marcher et Courir sont des cycles "sur place" (pas de déplacement de la racine) :
Unity les mélange selon la vitesse du joueur.
  Marcher : 1 cycle (2 pas) en 1 s, prévu pour ~1,5 m/s
  Courir  : 1 cycle en 0,67 s, prévu pour ~4 m/s (vitesse max du joueur)

Repère du perso : X = sa gauche, -Y = devant lui, Z = haut.
  (X, -a) lève vers l'avant une cuisse ou un bras ; (X, +a) plie le genou
  (le tibia part en arrière) ; pour le pied, (X, +a) pointe vers le bas.
  (Y, +a) incline vers sa gauche ; lève le bras DROIT sur le côté.
  (Z, +a) tourne vers sa gauche.
"""
from perso_commun import X, Y, Z


def idle(pc, sq):
    """Petit nouveau qui ne tient pas en place : respire, se dandine, regarde partout."""
    a = pc.Animation(sq, "Idle", 120)
    a.piste("Bassin", [(0, [], (0, 0, 0)), (30, [(Y, 2)], (0.008, 0, -0.006)), (60, [], (0, 0, 0)),
                       (90, [(Y, -2)], (-0.008, 0, -0.006)), (120, [], (0, 0, 0))])
    a.piste("Torse", [(0, []), (30, [(Y, -2), (X, -1.5)]), (60, []), (90, [(Y, 2), (X, -1.5)]), (120, [])])
    a.piste("Tete", [(0, []), (20, [(Z, 18), (X, -4)]), (45, [(Z, 18), (X, -4)]),
                     (55, [(Y, 6)]), (75, [(Z, -15)]), (100, [(Z, -15)]), (120, [])])
    for cote, s in (("L", 1), ("R", -1)):
        a.piste(f"Bras.{cote}", [(0, [(Y, -4 * s)]), (60, [(Y, -6 * s), (X, 3)]), (120, [(Y, -4 * s)])])
        a.piste(f"AvantBras.{cote}", [(0, [(X, -8)]), (60, [(X, -12)]), (120, [(X, -8)])])
    a.terminer()


def _cycle(a, n, cuisse_av, cuisse_ar, genou_max, bras_amp, coude, bob, penche=0.0, rot_bassin=4):
    """Cycle de marche / course. n = nombre d'images d'un cycle complet (2 pas)."""
    def f(t):
        return round(n * t)

    # Jambe gauche ; la droite est la même décalée d'un demi-cycle
    jambe = [  # (temps, cuisse, genou, pied)
        (0.00, cuisse_av, 5, -8),          # talon qui touche devant
        (0.12, cuisse_av * 0.6, 15, 0),    # amorti
        (0.25, 0, 5, 0),                   # passage sous le corps
        (0.45, cuisse_ar, 12, 18),         # poussée derrière
        (0.60, cuisse_ar * 0.3, genou_max, 25),  # le pied décolle, genou très plié
        (0.80, cuisse_av * 0.9, genou_max * 0.4, 0),  # la jambe revient devant
        (1.00, cuisse_av, 5, -8),
    ]
    for cote, decal in (("L", 0.0), ("R", 0.5)):
        cles_c, cles_g, cles_p = [], [], []
        pts = sorted(((t + decal) % 1.0, c, g, p) for (t, c, g, p) in jambe[:-1])
        pts = [(0.0,) + _interp(pts, 0.0)] + pts + [(1.0,) + _interp(pts, 0.0)]
        vus = set()
        for (t, c, g, p) in pts:
            fr = f(t)
            if fr in vus:
                continue
            vus.add(fr)
            cles_c.append((fr, [(X, c)]))
            cles_g.append((fr, [(X, g)]))
            cles_p.append((fr, [(X, p)]))
        a.piste(f"Cuisse.{cote}", cles_c)
        a.piste(f"Jambe.{cote}", cles_g)
        a.piste(f"Pied.{cote}", cles_p)
    # Bras opposés aux jambes
    for cote, s, decal in (("L", 1, 0.5), ("R", -1, 0.0)):
        av = [(X, -bras_amp), (Y, -5 * s)]
        ar = [(X, bras_amp * 0.8), (Y, -5 * s)]
        cles = [(0, av if decal == 0 else ar), (f(0.5), ar if decal == 0 else av),
                (n, av if decal == 0 else ar)]
        a.piste(f"Bras.{cote}", cles)
        a.piste(f"AvantBras.{cote}", [(0, [(X, -coude)]), (f(0.25), [(X, -coude * 1.25)]),
                                      (f(0.5), [(X, -coude)]), (f(0.75), [(X, -coude * 1.25)]),
                                      (n, [(X, -coude)])])
    # Le bassin monte et descend deux fois par cycle, et pivote un peu
    a.piste("Bassin", [(0, [(Z, rot_bassin)], (0, 0, -bob)), (f(0.25), [], (0, 0, bob)),
                       (f(0.5), [(Z, -rot_bassin)], (0, 0, -bob)), (f(0.75), [], (0, 0, bob)),
                       (n, [(Z, rot_bassin)], (0, 0, -bob))])
    a.piste("Torse", [(0, [(Z, -rot_bassin * 1.5), (X, penche)]), (f(0.5), [(Z, rot_bassin * 1.5), (X, penche)]),
                      (n, [(Z, -rot_bassin * 1.5), (X, penche)])])
    a.piste("Tete", [(0, [(Z, rot_bassin * 0.8), (X, -penche * 0.6)]),
                     (f(0.5), [(Z, -rot_bassin * 0.8), (X, -penche * 0.6)]),
                     (n, [(Z, rot_bassin * 0.8), (X, -penche * 0.6)])])


def _interp(pts, t):
    """Valeurs (cuisse, genou, pied) au temps t (cyclique) entre les points triés."""
    avant = [p for p in pts if p[0] <= t]
    apres = [p for p in pts if p[0] > t]
    p0 = avant[-1] if avant else (pts[-1][0] - 1.0,) + pts[-1][1:]
    p1 = apres[0] if apres else (pts[0][0] + 1.0,) + pts[0][1:]
    k = (t - p0[0]) / (p1[0] - p0[0]) if p1[0] != p0[0] else 0.0
    return tuple(p0[i] + (p1[i] - p0[i]) * k for i in (1, 2, 3))


def marcher(pc, sq):
    a = pc.Animation(sq, "Marcher", 30)
    _cycle(a, 30, cuisse_av=-24, cuisse_ar=18, genou_max=55, bras_amp=18, coude=14, bob=0.018,
           penche=2)
    a.terminer()


def courir(pc, sq):
    a = pc.Animation(sq, "Courir", 20)
    _cycle(a, 20, cuisse_av=-45, cuisse_ar=28, genou_max=95, bras_amp=42, coude=75, bob=0.035,
           penche=9, rot_bassin=6)
    a.terminer()


def saluer(pc, sq):
    """Grand coucou de la main droite (pour se faire remarquer de l'autre joueur)."""
    a = pc.Animation(sq, "Saluer", 50)
    leve = [(Y, 150), (X, -10)]
    a.piste("Bras.R", [(0, []), (10, leve), (40, leve), (50, [])])
    a.piste("AvantBras.R", [(0, [(X, -8)]), (10, [(Y, 20)]), (16, [(Y, -25)]), (22, [(Y, 25)]),
                            (28, [(Y, -25)]), (34, [(Y, 25)]), (40, [(Y, 0)]), (50, [(X, -8)])])
    a.piste("Tete", [(0, []), (10, [(Y, -8)]), (40, [(Y, -8)]), (50, [])])
    a.piste("Torse", [(0, []), (10, [(Y, -4)]), (40, [(Y, -4)]), (50, [])])
    a.piste("Bassin", [(0, [], (0, 0, 0)), (8, [], (0, 0, 0.03)), (14, [], (0, 0, 0)), (50, [], (0, 0, 0))])
    a.terminer()


def creer(sq, pc):
    idle(pc, sq)
    marcher(pc, sq)
    courir(pc, sq)
    saluer(pc, sq)
