"""
Animations du garde du camp (sur place, il garde l'entrée).

Repère du perso : X = sa gauche, -Y = devant lui, Z = haut.
  (X, +a) penche vers l'avant ; pour un bras, (X, -a) le lève vers l'avant ;
          pour le pied, (X, -a) lève la pointe.
  (Y, +a) incline vers sa gauche ; lève le bras DROIT sur le côté
          (bras gauche : (Y, -a)).
  (Z, +a) tourne vers sa gauche.
"""
from perso_commun import X, Y, Z

MENTON = (X, -5)               # menton levé, l'air supérieur
SABLIER_REPOS = [(Y, -6), (X, -6)]
AVANT_SABLIER = [(X, -38)]


def idle(pc, sq):
    """Garde-à-vous, tapote du pied d'impatience, jette des coups d'œil."""
    a = pc.Animation(sq, "Idle", 90)
    a.piste("Torse", [(0, []), (45, [(X, -2)]), (90, [])])
    a.piste("Bassin", [(0, [], (0, 0, 0)), (45, [], (0, 0, -0.006)), (90, [], (0, 0, 0))])
    a.piste("Tete", [(0, [MENTON]), (28, [MENTON, (Z, 14)]), (48, [MENTON, (Z, 14)]),
                     (58, [MENTON, (Z, -10)]), (78, [MENTON, (Z, -10)]), (90, [MENTON])])
    a.piste("Bras.L", [(0, SABLIER_REPOS), (45, [(Y, -8), (X, -8)]), (90, SABLIER_REPOS)])
    a.piste("AvantBras.L", [(0, AVANT_SABLIER), (45, [(X, -42)]), (90, AVANT_SABLIER)])
    cles = [(0, [])]
    for f in range(6, 84, 12):
        cles += [(f, [(X, -24)]), (f + 6, [])]
    cles.append((90, []))
    a.piste("Pied.L", cles)
    a.terminer()


def engueuler(pc, sq):
    """Se penche vers le joueur, aboie, secoue le sablier sous son nez."""
    a = pc.Animation(sq, "Engueuler", 60)
    a.piste("Torse", [(0, [(X, 6)]), (15, [(X, 10), (Z, 3)]), (30, [(X, 6)]),
                      (45, [(X, 10), (Z, -3)]), (60, [(X, 6)])])
    a.piste("Tete", [(0, [(X, 2)]), (8, [(X, 12)]), (15, [(X, -4)]), (23, [(X, 12)]),
                     (30, [(X, -4), (Z, 6)]), (38, [(X, 13)]), (45, [(X, -4)]),
                     (53, [(X, 12), (Z, -5)]), (60, [(X, 2)])])
    a.piste("Bras.L", [(0, [(X, -55), (Y, -10)]), (10, [(X, -72), (Y, -16)]),
                       (20, [(X, -55), (Y, -10)]), (30, [(X, -74), (Y, -12)]),
                       (40, [(X, -55), (Y, -10)]), (50, [(X, -72), (Y, -16)]),
                       (60, [(X, -55), (Y, -10)])])
    a.piste("AvantBras.L", [(0, [(X, -40)]), (10, [(X, -22)]), (20, [(X, -45)]), (30, [(X, -22)]),
                            (40, [(X, -40)]), (50, [(X, -22)]), (60, [(X, -40)])])
    a.piste("Bras.R", [(0, [(X, -6)]), (30, [(X, -12)]), (60, [(X, -6)])])
    a.terminer()


def presser(pc, sq):
    """Brandit le sablier, le secoue, puis montre le chemin : « par là ! »."""
    a = pc.Animation(sq, "Presser", 80)
    leve = [(X, -100), (Y, -22)]
    pointe = [(Y, -82), (X, -22)]
    a.piste("Bras.L", [(0, SABLIER_REPOS), (14, leve), (40, leve), (52, pointe), (70, pointe),
                       (80, SABLIER_REPOS)])
    a.piste("AvantBras.L", [(0, AVANT_SABLIER), (14, [(X, -62)]), (40, [(X, -62)]),
                            (52, [(X, -6)]), (70, [(X, -6)]), (80, AVANT_SABLIER)])
    a.piste("Main.L", [(0, []), (16, []), (20, [(Y, 35)]), (24, [(Y, -35)]), (28, [(Y, 35)]),
                       (32, [(Y, -35)]), (36, [(Y, 30)]), (40, []), (80, [])])
    a.piste("Tete", [(0, [MENTON]), (14, [(Z, 18), (X, 4)]), (40, [(Z, 18), (X, 4)]),
                     (52, [(Z, 38), MENTON]), (66, [(Z, 38), MENTON]), (74, [(Z, 0), (X, 8)]),
                     (80, [MENTON])])
    a.piste("Torse", [(0, []), (14, [(X, 3)]), (40, [(X, 3)]), (52, [(Z, 16)]), (70, [(Z, 16)]),
                      (80, [])])
    a.terminer()


def creer(sq, pc):
    idle(pc, sq)
    engueuler(pc, sq)
    presser(pc, sq)
