"""
Animations du coach (sur place, il surveille l'épreuve de sport).

Repère du perso : X = sa gauche, -Y = devant lui, Z = haut.
  (X, -a) lève un bras vers l'avant ; (X, +a) penche la tête en avant.
  (Y, +a) lève le bras DROIT sur le côté ; bras gauche : (Y, -a).
  Pour l'avant-bras gauche, (Y, +a) ramène la main vers le corps (droit : (Y, -a)).
  (Z, +a) tourne vers sa gauche.
"""
from perso_commun import X, Y, Z


def mains_hanches(s):
    """Pose « mains sur les hanches », s = 1 pour le côté gauche, -1 pour le droit."""
    return [(Y, -42 * s), (X, 12)], [(Y, 95 * s), (X, -20)]


BRAS_G, AV_G = mains_hanches(1)
BRAS_D, AV_D = mains_hanches(-1)
MENTON = (X, -4)


def idle(pc, sq):
    """Mains sur les hanches, torse bombé, il balaie la zone du regard."""
    a = pc.Animation(sq, "Idle", 120)
    a.piste("Bras.L", [(0, BRAS_G), (60, [(Y, -44), (X, 14)]), (120, BRAS_G)])
    a.piste("AvantBras.L", [(0, AV_G), (120, AV_G)])
    a.piste("Bras.R", [(0, BRAS_D), (60, [(Y, 44), (X, 14)]), (120, BRAS_D)])
    a.piste("AvantBras.R", [(0, AV_D), (120, AV_D)])
    a.piste("Torse", [(0, []), (60, [(X, -2.5)]), (120, [])])
    a.piste("Bassin", [(0, [], (0, 0, 0)), (60, [], (0, 0, -0.008)), (120, [], (0, 0, 0))])
    a.piste("Tete", [(0, [MENTON]), (25, [MENTON, (Z, 22)]), (50, [MENTON, (Z, 22)]),
                     (70, [MENTON, (Z, -20)]), (100, [MENTON, (Z, -20)]), (120, [MENTON])])
    a.terminer()


def parler(pc, sq):
    """Geste court au début d'une réplique : main droite tendue vers le joueur, puis retour sur la hanche."""
    a = pc.Animation(sq, "Parler", 60)
    a.piste("Bras.L", [(0, BRAS_G), (60, BRAS_G)])
    a.piste("AvantBras.L", [(0, AV_G), (60, AV_G)])
    a.piste("Bras.R", [(0, BRAS_D), (14, [(X, -55), (Y, 12)]), (40, [(X, -50), (Y, 10)]), (60, BRAS_D)])
    a.piste("AvantBras.R", [(0, AV_D), (14, [(X, -25)]), (24, [(X, -40)]), (32, [(X, -22)]), (40, [(X, -30)]),
                            (60, AV_D)])
    a.piste("Tete", [(0, [MENTON]), (12, [(X, 6)]), (24, [(X, -2)]), (36, [(X, 5)]), (60, [MENTON])])
    a.piste("Torse", [(0, []), (14, [(X, 4), (Z, 4)]), (40, [(X, 3)]), (60, [])])
    a.terminer()


def encourager(pc, sq):
    """Coup de poing vers le ciel : « Bien joué ! »."""
    a = pc.Animation(sq, "Encourager", 50)
    haut = [(Y, 165), (X, -5)]
    a.piste("Bras.L", [(0, BRAS_G), (50, BRAS_G)])
    a.piste("AvantBras.L", [(0, AV_G), (50, AV_G)])
    a.piste("Bras.R", [(0, BRAS_D), (10, haut), (16, [(Y, 140), (X, -5)]), (22, haut), (28, [(Y, 140), (X, -5)]),
                       (36, haut), (50, BRAS_D)])
    a.piste("AvantBras.R", [(0, AV_D), (10, [(Y, -10)]), (36, [(Y, -10)]), (50, AV_D)])
    a.piste("Tete", [(0, [MENTON]), (10, [(X, -12)]), (36, [(X, -12)]), (50, [MENTON])])
    a.piste("Torse", [(0, []), (10, [(X, -5), (Y, 4)]), (36, [(X, -5), (Y, 4)]), (50, [])])
    a.piste("Bassin", [(0, [], (0, 0, 0)), (8, [], (0, 0, 0.025)), (14, [], (0, 0, 0)), (50, [], (0, 0, 0))])
    a.terminer()


def montrer(pc, sq):
    """Pointe une direction avec le bras droit (ex. le prochain défi)."""
    a = pc.Animation(sq, "Montrer", 70)
    pointe = [(Y, 80), (X, -25)]
    a.piste("Bras.L", [(0, BRAS_G), (70, BRAS_G)])
    a.piste("AvantBras.L", [(0, AV_G), (70, AV_G)])
    a.piste("Bras.R", [(0, BRAS_D), (14, pointe), (56, pointe), (70, BRAS_D)])
    a.piste("AvantBras.R", [(0, AV_D), (14, [(X, -5)]), (56, [(X, -5)]), (70, AV_D)])
    a.piste("Tete", [(0, [MENTON]), (14, [(Z, -35)]), (40, [(Z, -35)]), (50, [(Z, 0), (X, 4)]), (70, [MENTON])])
    a.piste("Torse", [(0, []), (14, [(Z, -12)]), (56, [(Z, -12)]), (70, [])])
    a.terminer()


def creer(sq, pc):
    idle(pc, sq)
    parler(pc, sq)
    encourager(pc, sq)
    montrer(pc, sq)
