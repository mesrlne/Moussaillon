"""
Le moussaillon : le personnage joué (les deux joueurs ont le même modèle).
Jeune costaud qui n'a rien : torse nu et musclé, crâne rasé, barbe de
quelques jours, regard déterminé, pantalon délavé retroussé, pieds nus,
bandes de tissu aux poignets et une ancre tatouée sur l'épaule.
Sa ceinture de tissu a son propre matériau : Unity la recolore pour chaque joueur.

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/moussaillon.py -- [--apercus DOSSIER] [--planche DOSSIER] [--export]
"""
import math
import os
import sys

import bpy  # noqa: F401
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perso_commun as pc  # noqa: E402

NOM = "Moussaillon"
MATERIAU_TISSU = "MoussaillonTissu"   # recoloré par joueur dans Unity (AnimationJoueur)
PEAU = "peau"


def rotation(x=0, y=0, z=0):
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()


def lisser(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# Proportions : ~1,80 m (la capsule du Joueur fait 1,80 m), silhouette en V.
# Le perso regarde vers -Y (= +Z dans Unity), sa gauche est +X.
# ---------------------------------------------------------------------------
HANCHE = 0.88
GENOU = 0.47
CHEVILLE = Vector((0.1, 0.0, 0.07))
TETE = Vector((0, 0, 1.6))
COU = Vector((0, -0.01, 1.48))
ECHELLE_TETE = 1.1
EPAULE = Vector((0.215, 0.0, 1.4))
COUDE = Vector((0.285, 0.015, 1.15))
POIGNET = Vector((0.312, -0.02, 0.92))
BOUT_MAIN = Vector((0.318, -0.03, 0.83))

PROFIL_CORPS = [(0.13, 0.85), (0.135, 0.94), (0.13, 1.02), (0.15, 1.12), (0.182, 1.24),
                (0.2, 1.33), (0.196, 1.4), (0.125, 1.46), (0.055, 1.49)]
ECRASE_Y = 0.62
Z_PECS = 1.3


def rayon_profil(z):
    for (r0, z0), (r1, z1) in zip(PROFIL_CORPS, PROFIL_CORPS[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return PROFIL_CORPS[0][0] if z < PROFIL_CORPS[0][1] else PROFIL_CORPS[-1][0]


def rayon_torse(r, z, a, force=0.22):
    devant = max(0.0, -math.sin(a))
    return r * (1 + force * math.exp(-((z - Z_PECS) / 0.1) ** 2) * devant ** 2)


def avant(x, z, marge=0.0):
    """Y de la surface avant du torse en (x, z)."""
    r = rayon_profil(z)
    a = -math.pi / 2
    for _ in range(4):
        rr = rayon_torse(r, z, a)
        a = -math.acos(max(-1.0, min(1.0, x / rr)))
    return rayon_torse(r, z, a) * math.sin(a) * ECRASE_Y - marge


def poids_corps(co):
    t = lisser((co.z - 0.95) / 0.22)
    return {"Bassin": 1 - t, "Torse": t}


# ---------------------------------------------------------------------------
# Squelette
# ---------------------------------------------------------------------------
def _sym(v, s):
    return (v.x * s, v.y, v.z)


def os_bras(cote):
    s = 1 if cote == "L" else -1
    return [
        (f"Bras.{cote}", _sym(EPAULE, s), _sym(COUDE, s), "Torse"),
        (f"AvantBras.{cote}", _sym(COUDE, s), _sym(POIGNET, s), f"Bras.{cote}"),
        (f"Main.{cote}", _sym(POIGNET, s), _sym(BOUT_MAIN, s), f"AvantBras.{cote}"),
    ]


def os_jambe(cote):
    s = 1 if cote == "L" else -1
    return [
        (f"Cuisse.{cote}", (0.1 * s, 0.0, HANCHE), (0.105 * s, 0.0, GENOU), "Bassin"),
        (f"Jambe.{cote}", (0.105 * s, 0.0, GENOU), _sym(CHEVILLE, s), f"Cuisse.{cote}"),
        (f"Pied.{cote}", _sym(CHEVILLE, s), (0.1 * s, -0.13, 0.025), f"Jambe.{cote}"),
    ]


OS = [
    ("Racine", (0, 0, 0), (0, 0, 0.15), None),
    ("Bassin", (0, 0, HANCHE), (0, 0, 1.0), "Racine"),
    ("Torse", (0, 0, 1.0), (0, 0, 1.46), "Bassin"),
    ("Tete", (0, 0, 1.47), (0, 0, 1.8), "Torse"),
    *os_bras("L"), *os_bras("R"),
    *os_jambe("L"), *os_jambe("R"),
]


# ---------------------------------------------------------------------------
# Corps
# ---------------------------------------------------------------------------
def corps(at):
    at.poids_fn = poids_corps
    at.tour("Torse", PROFIL_CORPS, PEAU, "Torse", seg=14, echelle_y=ECRASE_Y, rayon_fn=rayon_torse,
            lisse=False)
    at.poids_fn = None
    # Cou épais
    at.tube("Cou", (0, -0.005, 1.42), (0, -0.012, 1.56), 0.058, 0.052, PEAU, "Tete", seg=8,
            lisse=False)


def bras(at):
    d = (BOUT_MAIN - POIGNET).normalized()
    haut = (COUDE - EPAULE)
    objs = [
        # Épaule : simple rotule du diamètre du bras
        at.sphere("Epaule.L", EPAULE, (0.058, 0.058, 0.058), PEAU, "Bras.L", seg=8, anneaux=6,
                  lisse=False),
        at.tube("Bras.L", EPAULE, COUDE, 0.058, 0.044, PEAU, "Bras.L", seg=7, lisse=False),
        at.sphere("Coude.L", COUDE, (0.044, 0.044, 0.044), PEAU, "AvantBras.L", seg=7, anneaux=5,
                  lisse=False),
        at.tube("AvantBras.L", COUDE, POIGNET, 0.05, 0.034, PEAU, "AvantBras.L", seg=7, lisse=False),
        # Bande de tissu au poignet
        at.tube("Bande.L", POIGNET - (POIGNET - COUDE).normalized() * 0.07,
                POIGNET + (POIGNET - COUDE).normalized() * 0.01, 0.039, 0.037, "lin", "AvantBras.L",
                seg=7, lisse=False),
        at.sphere("Main.L", POIGNET + d * 0.055, (0.04, 0.033, 0.058), PEAU, "Main.L",
                  seg=8, anneaux=6, lisse=False),
        at.sphere("Pouce.L", POIGNET + d * 0.04 + Vector((-0.026, -0.029, 0.0)), (0.015, 0.015, 0.03),
                  PEAU, "Main.L", seg=6, anneaux=4),
    ]
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))
    tatouage(at)


def tatouage(at):
    """Petite ancre tatouée sur l'épaule gauche (côté extérieur)."""
    B = "Bras.L"
    axe = (COUDE - EPAULE).normalized()
    p = EPAULE + (COUDE - EPAULE) * 0.3
    dehors = Vector((1, 0, 0))
    base = p + dehors * 0.059
    encre = "ardoise_fonce"
    at.tube("AncreTige", base + axe * -0.035, base + axe * 0.035, 0.004, 0.004, encre, B, seg=4, lisse=False)
    at.tube("AncreBarre", base + axe * -0.02 + Vector((0, -0.022, 0)), base + axe * -0.02 + Vector((0, 0.022, 0)),
            0.0035, 0.0035, encre, B, seg=4, lisse=False)
    for s in (1, -1):
        at.tube(f"AncreCrochet{s}", base + axe * 0.035, base + axe * 0.022 + Vector((0, 0.025 * s, 0)),
                0.0035, 0.0035, encre, B, seg=4, lisse=False)
    at.tore("AncreAnneau", base + axe * -0.043, 0.008, 0.0025, encre, B, seg=6, seg2=3,
            rot=rotation(y=90))


def jambes(at):
    # Pantalon bleu marine délavé
    at.sphere("Fond", (0, 0.005, HANCHE - 0.02), (0.155, 0.12, 0.11), "rayure_bleu", "Bassin",
              seg=10, anneaux=6)
    at.tour("Taille", [(0.137, HANCHE - 0.03), (0.142, HANCHE + 0.05)], "rayure_bleu", "Bassin", seg=10,
            echelle_y=0.74, fermer_haut=False, fermer_bas=False)
    objs = [
        at.tube("Cuisse.L", (0.1, 0, HANCHE + 0.02), (0.105, 0, GENOU - 0.02), 0.085, 0.07,
                "rayure_bleu", "Cuisse.L", seg=8, lisse=False),
        at.tube("Mollet.L", (0.105, 0, GENOU + 0.02), (0.1, 0, 0.27), 0.07, 0.066, "rayure_bleu",
                "Jambe.L", seg=8, lisse=False),
        at.tore("Retrousse.L", (0.1, 0, 0.27), 0.066, 0.02, "bleu_delave", "Jambe.L", seg=8, seg2=4),
        at.tube("Cheville.L", (0.1, 0, 0.28), CHEVILLE, 0.04, 0.032, PEAU, "Jambe.L", seg=7),
        at.sphere("Pied.L", (0.1, -0.06, 0.035), (0.045, 0.115, 0.036), PEAU, "Pied.L",
                  seg=8, anneaux=6, lisse=False),
        at.sphere("Talon.L", (0.1, 0.012, 0.04), (0.037, 0.042, 0.04), PEAU, "Pied.L", seg=6, anneaux=4),
    ]
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))

    # Ceinture de tissu nouée sur la hanche (couleur du joueur)
    at.mat_force = pc.materiau_uni(MATERIAU_TISSU, (0.55, 0.12, 0.08, 1.0))
    at.tour("Ceinture", [(0.142, HANCHE + 0.0), (0.148, HANCHE + 0.07)], "blanc_sale", "Bassin", seg=12,
            echelle_y=0.76, fermer_haut=False, fermer_bas=False, lisse=False)
    at.interieur(at.morceaux[-1], "blanc_sale", retrait=0.006)
    noeud = Vector((0.125, -0.06, HANCHE + 0.035))
    at.sphere("Noeud", noeud, (0.026, 0.02, 0.026), "blanc_sale", "Bassin", seg=6, anneaux=4, lisse=False)
    at.tube("Pan1", noeud, noeud + Vector((0.02, -0.01, -0.2)), 0.03, 0.022, "blanc_sale", "Bassin",
            seg=4, ecrase=0.3, lisse=False)
    at.tube("Pan2", noeud, noeud + Vector((0.045, 0.01, -0.15)), 0.026, 0.02, "blanc_sale", "Bassin",
            seg=4, ecrase=0.3, lisse=False)
    at.mat_force = None


# ---------------------------------------------------------------------------
# Tête : crâne rasé, barbe de quelques jours, regard déterminé, sourire en coin
# ---------------------------------------------------------------------------
def tete(at):
    debut = len(at.morceaux)
    _tete(at)
    m = Matrix.Translation(COU) @ Matrix.Scale(ECHELLE_TETE, 4) @ Matrix.Translation(-COU)
    for o in at.morceaux[debut:]:
        o.data.transform(m)


# Variante du visage (A : brin de paille, B : barbiche tressée, C : sourire et dent en or)
VARIANTE = os.environ.get("VARIANTE_VISAGE", "C")


def _tete(at):
    T = "Tete"
    c = TETE
    R = (0.092, 0.1, 0.115)

    def machoire(v):
        return Vector((v.x * (1.07 if v.z < 0 else 1), v.y, v.z))

    at.sphere("Crane", c, R, PEAU, T, seg=12, anneaux=8, deformer=machoire)
    for s in (1, -1):
        at.sphere(f"Oreille{s}", c + Vector((0.094 * s, 0.005, 0.0)), (0.014, 0.026, 0.036), PEAU, T,
                  seg=6, anneaux=4, lisse=False)
        at.sphere(f"Oeil{s}", c + Vector((0.035 * s, -0.087, 0.022)), (0.019, 0.009, 0.0095),
                  "blanc_sale", T, seg=8, anneaux=5)
        at.sphere(f"Pupille{s}", c + Vector((0.034 * s, -0.095, 0.022)), (0.008, 0.004, 0.008),
                  "pupille", T, seg=6, anneaux=4)
    # Sourcils épais : le gauche relevé (l'air sûr de lui) sauf en variante B
    releve = VARIANTE in ("A", "C")
    at.boite("SourcilG", c + Vector((0.036, -0.092, 0.054 if releve else 0.042)), (0.046, 0.016, 0.014),
             "cheveux_bruns", T, rot=rotation(y=10 if releve else -9))
    at.boite("SourcilD", c + Vector((-0.036, -0.092, 0.042)), (0.046, 0.016, 0.014),
             "cheveux_bruns", T, rot=rotation(y=9))
    at.sphere("Arcade", c + Vector((0, -0.083, 0.036)), (0.07, 0.022, 0.016), PEAU, T, seg=8, anneaux=4,
              lisse=False)
    at.sphere("Nez", c + Vector((0, -0.1, -0.004)), (0.016, 0.026, 0.032), PEAU, T, seg=6, anneaux=4,
              lisse=False, rot=rotation(x=-10))

    if VARIANTE == "C":
        # Grand sourire confiant, une dent en or
        at.sphere("Bouche", c + Vector((0.006, -0.088, -0.054)), (0.036, 0.016, 0.019), "pupille", T,
                  seg=10, anneaux=5, lisse=False, rot=rotation(y=-8),
                  deformer=lambda v: Vector((v.x, v.y, v.z * (0.3 if v.z > 0 else 1) + 0.35 * v.x * v.x)))
        # Rangée de dents du haut, l'une d'elles en or
        for i in range(5):
            x = 0.006 + (i - 2) * 0.0105
            z = -0.05 + (x - 0.006) * 0.14
            at.boite(f"Dent{i}", c + Vector((x, -0.1, z)), (0.0108, 0.006, 0.009),
                     "laiton" if i == 3 else "blanc_sale", T, rot=rotation(y=-8))
    else:
        # Sourire en coin
        at.boite("Bouche", c + Vector((-0.004, -0.093, -0.054)), (0.03, 0.007, 0.007), "pupille", T)
        at.boite("Coin", c + Vector((0.017, -0.092, -0.051)), (0.016, 0.007, 0.007), "pupille", T,
                 rot=rotation(y=-28))
    if VARIANTE == "A":
        # Brin de paille au coin de la bouche
        at.tube("Paille", c + Vector((0.018, -0.094, -0.052)), c + Vector((0.095, -0.17, -0.03)),
                0.0045, 0.0035, "paille", T, seg=4, lisse=False)
        at.cone("Epi", c + Vector((0.092, -0.166, -0.031)), c + Vector((0.115, -0.188, -0.022)), 0.008,
                "paille", T, seg=4)
    if VARIANTE == "B":
        # Barbiche tressée avec une perle
        at.boite("Mouche", c + Vector((0, -0.093, -0.07)), (0.014, 0.006, 0.013), "cheveux_bruns", T)
        for i, (dy, dz, r) in enumerate(((-0.072, -0.112, 0.017), (-0.077, -0.132, 0.015),
                                         (-0.08, -0.15, 0.013), (-0.082, -0.166, 0.011))):
            at.sphere(f"Tresse{i}", c + Vector((0, dy, dz)), (r, r, r * 1.2), "cheveux_bruns", T,
                      seg=6, anneaux=4, lisse=False)
        at.sphere("Perle", c + Vector((0, -0.083, -0.182)), (0.01, 0.01, 0.01), "laiton", T,
                  seg=6, anneaux=4)
    # Petit anneau d'or à l'oreille gauche
    at.tore("Anneau", c + Vector((0.098, 0.0, -0.035)), 0.013, 0.004, "laiton", T, seg=8, seg2=3,
            rot=rotation(y=90))


# ---------------------------------------------------------------------------
def construire():
    pc.scene_vide()
    at = pc.Atelier()
    corps(at)
    bras(at)
    jambes(at)
    tete(at)
    maillage = at.fusionner(NOM)
    squelette = pc.creer_squelette(f"{NOM}_Squelette", OS)
    squelette.name = f"{NOM}_Squelette"
    pc.attacher(maillage, squelette)
    return maillage, squelette


def animations(squelette):
    import animations_moussaillon
    animations_moussaillon.creer(squelette, pc)


pc.lancer(NOM, construire, animations, cible_visage=(0, 0, 1.63))
