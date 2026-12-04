"""
Animations du prof d'école (toutes sur place, il reste près du tableau).

Repère du perso : X = sa gauche, -Y = devant lui, Z = haut.
Rotations en degrés :
  (X, +a) penche vers l'avant ce qui est au-dessus de l'articulation
          (hoche la tête) ; pour un bras, (X, -a) le lève vers l'avant.
  (Y, +a) incline vers sa gauche ; lève le bras DROIT sur le côté
          (bras gauche : (Y, -a)).
  (Z, +a) tourne vers sa gauche.
"""
from perso_commun import X, Y, Z

# Bras droit qui tient l'arête de poisson levée, pose de base
ARETE_LEVEE = [(Y, 12), (X, -45)]
AVANT_ARETE = [(X, -45)]


def idle(pc, sq):
    a = pc.Animation(sq, "Idle", 80)
    a.piste("Ventre", [(0, [], None, (1, 1, 1)), (40, [], None, (1.03, 1.07, 1.03)),
                       (80, [], None, (1, 1, 1))])
    a.piste("Bassin", [(0, [], (0, 0, 0)), (40, [], (0, 0, -0.012)), (80, [], (0, 0, 0))])
    a.piste("Torse", [(0, []), (40, [(X, -2.5)]), (80, [])])
    a.piste("Tete", [(0, [(Y, -2)]), (40, [(Y, 3), (X, 2)]), (80, [(Y, -2)])])
    a.piste("Bras.R", [(0, ARETE_LEVEE), (40, [(Y, 14), (X, -50)]), (80, ARETE_LEVEE)])
    a.piste("AvantBras.R", [(0, AVANT_ARETE), (40, [(X, -48)]), (80, AVANT_ARETE)])
    a.piste("Bras.L", [(0, [(Y, -6)]), (40, [(Y, -9), (X, -4)]), (80, [(Y, -6)])])
    a.piste("AvantBras.L", [(0, [(X, -10)]), (40, [(X, -14)]), (80, [(X, -10)])])
    a.terminer()


def parler(pc, sq):
    """Geste court et posé au début d'une réplique (~2 s), joué une seule fois."""
    a = pc.Animation(sq, "Parler", 66)
    a.piste("Bras.R", [
        (0, ARETE_LEVEE), (16, [(Y, 16), (X, -58)]), (34, [(Y, 10), (X, -44)]),
        (50, [(Y, 15), (X, -55)]), (66, ARETE_LEVEE)])
    a.piste("AvantBras.R", [
        (0, AVANT_ARETE), (16, [(X, -55)]), (34, [(X, -40)]), (50, [(X, -52)]), (66, AVANT_ARETE)])
    a.piste("Bras.L", [
        (0, [(Y, -6)]), (20, [(Y, -18), (X, -22)]), (46, [(Y, -16), (X, -18)]), (66, [(Y, -6)])])
    a.piste("AvantBras.L", [
        (0, [(X, -10)]), (20, [(X, -32)]), (46, [(X, -28)]), (66, [(X, -10)])])
    a.piste("Tete", [
        (0, []), (12, [(X, 4)]), (26, [(X, -2), (Y, 3)]), (40, [(X, 3)]),
        (54, [(Z, 4)]), (66, [])])
    a.piste("Torse", [(0, []), (24, [(Z, 3)]), (48, [(Z, -2)]), (66, [])])
    a.piste("Ventre", [
        (0, [], None, (1, 1, 1)), (16, [], None, (1.02, 1.04, 1.02)), (32, [], None, (1, 1, 1)),
        (50, [], None, (1.02, 1.04, 1.02)), (66, [], None, (1, 1, 1))])
    a.terminer()


def montrer(pc, sq):
    """Montre le tableau sur sa droite avec l'arête, tapote deux fois, se retourne vers le joueur."""
    a = pc.Animation(sq, "Montrer", 75)
    pointe = [(X, -35), (Y, 72)]
    a.piste("Bras.R", [(0, ARETE_LEVEE), (14, pointe), (60, pointe), (75, ARETE_LEVEE)])
    a.piste("AvantBras.R", [
        (0, AVANT_ARETE), (14, [(X, -12)]), (22, [(X, -12)]), (26, [(X, -32)]), (30, [(X, -10)]),
        (34, [(X, -32)]), (38, [(X, -10)]), (60, [(X, -12)]), (75, AVANT_ARETE)])
    a.piste("Torse", [(0, []), (14, [(Z, -18)]), (44, [(Z, -18)]), (52, [(Z, -6)]),
                      (75, [])])
    a.piste("Tete", [(0, []), (14, [(Z, -30), (X, -4)]), (42, [(Z, -30), (X, -4)]),
                     (50, [(Z, 12), (Y, 6), (X, 4)]), (64, [(Z, 12), (Y, 6), (X, 4)]), (75, [])])
    a.piste("Bras.L", [(0, [(Y, -6)]), (14, [(Y, -20), (X, 8)]), (60, [(Y, -20), (X, 8)]),
                       (75, [(Y, -6)])])
    a.piste("AvantBras.L", [(0, [(X, -10)]), (14, [(X, -40), (Z, -30)]),
                            (60, [(X, -40), (Z, -30)]), (75, [(X, -10)])])
    a.terminer()


def rire(pc, sq):
    """Gros rire qui secoue le ventre."""
    a = pc.Animation(sq, "Rire", 48)
    cles_v, cles_t, cles_b = [], [], []
    for i, f in enumerate(range(0, 49, 6)):
        fort = i % 2 == 1 and f not in (0, 48)
        cles_v.append((f, [], None, (1.06, 1.12, 1.06) if fort else (0.98, 0.96, 0.98)))
        cles_t.append((f, [(X, -16 + (3 if fort else 0))]))
        cles_b.append((f, [], (0, 0, 0.012 if fort else 0)))
    cles_v[0] = (0, [], None, (0.98, 0.96, 0.98))
    cles_v[-1] = (48, [], None, (0.98, 0.96, 0.98))
    a.piste("Ventre", cles_v)
    a.piste("Tete", cles_t)
    a.piste("Bassin", cles_b)
    a.piste("Torse", [(0, [(X, -6)]), (24, [(X, -9)]), (48, [(X, -6)])])
    # Main gauche sur le ventre, arête brandie
    a.piste("Bras.L", [(0, [(X, -38), (Y, -12)]), (24, [(X, -42), (Y, -14)]), (48, [(X, -38), (Y, -12)])])
    a.piste("AvantBras.L", [(0, [(X, -45), (Z, -35)]), (48, [(X, -45), (Z, -35)])])
    a.piste("Bras.R", [(0, [(Y, 30), (X, -95)]), (12, [(Y, 36), (X, -105)]), (24, [(Y, 30), (X, -95)]),
                       (36, [(Y, 36), (X, -105)]), (48, [(Y, 30), (X, -95)])])
    a.piste("AvantBras.R", [(0, [(X, -20)]), (48, [(X, -20)])])
    a.terminer()


def perroquet(pc, sq):
    """Clip à part pour le perroquet, joué en boucle sur son propre calque dans
    Unity : il reste tranquille et ne bouge que de temps en temps (11 s)."""
    a = pc.Animation(sq, "Perroquet", 330)
    a.piste("PerroquetTete", [
        (0, []), (95, []),
        (102, [(Z, 40)]), (135, [(Z, 40)]),          # regarde sur le côté
        (141, [(Z, 30), (Y, 22)]), (165, [(Z, 30), (Y, 22)]),  # penche la tête, curieux
        (174, []),
        (232, []), (236, [(X, 16)]), (240, [(X, -10)]), (244, [(X, 16)]), (248, [(X, -10)]),
        (254, []),                                     # petit "croâ"
        (330, [])])
    a.piste("Perroquet", [
        (0, [], None, (1, 1, 1)), (228, [], None, (1, 1, 1)),
        (234, [], None, (1.08, 1.08, 1.08)), (250, [], None, (1.08, 1.08, 1.08)),
        (258, [], None, (1, 1, 1)), (330, [], None, (1, 1, 1))])
    a.terminer()


def creer(sq, pc):
    idle(pc, sq)
    parler(pc, sq)
    montrer(pc, sq)
    rire(pc, sq)
    perroquet(pc, sq)
