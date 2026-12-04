"""
Animations du capitaine (sur le ponton, il pose la dernière énigme).

Repère du perso : X = sa gauche, -Y = devant lui, Z = haut.
  (X, +a) penche vers l'avant ; pour un bras, (X, -a) le lève vers l'avant.
  (Y, +a) lève le bras DROIT sur le côté ; bras gauche : (Y, -a).
  (Z, +a) tourne vers sa gauche.
Main droite = crochet, main gauche = longue-vue.
"""
from perso_commun import X, Y, Z

MENTON = (X, -4)
VUE = [(X, -4), (Y, -3)]           # bras gauche, la longue-vue le long de la jambe
AV_VUE = [(X, -12)]


def idle(pc, sq):
    """Droit comme un mât, il respire, scrute l'horizon puis les joueurs."""
    a = pc.Animation(sq, "Idle", 140)
    a.piste("Torse", [(0, []), (70, [(X, -2)]), (140, [])])
    a.piste("Bassin", [(0, [], (0, 0, 0)), (70, [], (0, 0, -0.006)), (140, [], (0, 0, 0))])
    a.piste("Tete", [(0, [MENTON]), (30, [(X, -7), (Z, 28)]), (65, [(X, -7), (Z, 28)]),
                     (85, [MENTON, (Z, -8)]), (120, [MENTON, (Z, -8)]), (140, [MENTON])])
    a.piste("Bras.L", [(0, VUE), (70, [(X, -6), (Y, -3)]), (140, VUE)])
    a.piste("AvantBras.L", [(0, AV_VUE), (70, [(X, -15)]), (140, AV_VUE)])
    a.piste("Bras.R", [(0, [(X, -3)]), (70, [(X, -5), (Y, 3)]), (140, [(X, -3)])])
    a.terminer()


def parler(pc, sq):
    """Geste court au début d'une réplique : il lève le crochet vers le joueur."""
    a = pc.Animation(sq, "Parler", 60)
    leve = [(X, -42), (Y, 6)]
    a.piste("Bras.R", [(0, [(X, -3)]), (14, leve), (42, [(X, -38), (Y, 5)]), (60, [(X, -3)])])
    a.piste("AvantBras.R", [(0, []), (14, [(X, -35)]), (24, [(X, -50)]), (32, [(X, -32)]), (42, [(X, -40)]),
                            (60, [])])
    a.piste("Bras.L", [(0, VUE), (60, VUE)])
    a.piste("AvantBras.L", [(0, AV_VUE), (60, AV_VUE)])
    a.piste("Tete", [(0, [MENTON]), (12, [(X, 5)]), (24, [(X, -3)]), (36, [(X, 4)]), (60, [MENTON])])
    a.piste("Torse", [(0, []), (14, [(X, 3), (Z, -3)]), (42, [(X, 2)]), (60, [])])
    a.terminer()


def reflechir(pc, sq):
    """Se gratte la barbe du bout du crochet, l'air rusé : « Résolvez donc cette énigme… »."""
    a = pc.Animation(sq, "Reflechir", 110)
    menton = [(X, -50), (Y, 30), (Z, 60)]      # trouvé par recherche : crochet sous le menton
    a.piste("Bras.R", [(0, [(X, -3)]), (18, menton), (92, menton), (110, [(X, -3)])])
    cles = [(0, []), (18, [(X, -110)])]
    for f in range(26, 90, 16):            # petits grattements
        cles += [(f, [(X, -116)]), (f + 8, [(X, -106)])]
    cles += [(92, [(X, -110)]), (110, [])]
    a.piste("AvantBras.R", cles)
    a.piste("Bras.L", [(0, VUE), (110, VUE)])
    a.piste("AvantBras.L", [(0, AV_VUE), (110, AV_VUE)])
    a.piste("Tete", [(0, [MENTON]), (18, [(X, -8), (Y, 8)]), (60, [(X, -8), (Y, 8), (Z, 10)]),
                     (92, [(X, -6), (Y, 6), (Z, -6)]), (110, [MENTON])])
    a.piste("Torse", [(0, []), (18, [(X, -3)]), (92, [(X, -3)]), (110, [])])
    a.terminer()


def montrer(pc, sq):
    """Pointe l'horizon avec sa longue-vue : « Là-bas, moussaillons ! »."""
    a = pc.Animation(sq, "Montrer", 80)
    pointe = [(Y, -78), (X, -30)]
    a.piste("Bras.L", [(0, VUE), (16, pointe), (62, pointe), (80, VUE)])
    a.piste("AvantBras.L", [(0, AV_VUE), (16, [(X, -10)]), (62, [(X, -10)]), (80, AV_VUE)])
    a.piste("Tete", [(0, [MENTON]), (16, [(Z, 38), (X, -6)]), (62, [(Z, 38), (X, -6)]), (80, [MENTON])])
    a.piste("Torse", [(0, []), (16, [(Z, 12)]), (62, [(Z, 12)]), (80, [])])
    a.terminer()


def creer(sq, pc, variante="B"):
    idle(pc, sq)
    parler(pc, sq)
    montrer(pc, sq)
    if variante == "B":      # geste du crochet dans la barbe : propre au capitaine
        reflechir(pc, sq)
