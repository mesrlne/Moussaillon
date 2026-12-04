"""
Garde du camp de Moussaillon : le premier PNJ qu'on croise en arrivant.
Un sergent pète-sec, grand et sec, raide comme un mât, qui aboie sur le
joueur pour qu'il se dépêche. Mousquet planté au sol, bandana rouge sombre,
et un sablier qu'il brandit sous le nez des retardataires.

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/garde_camp.py -- [--apercus DOSSIER] [--planche DOSSIER] [--export]
"""
import math
import os
import sys

import bpy  # noqa: F401
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perso_commun as pc  # noqa: E402

NOM = "GardeCamp"


def rotation(x=0, y=0, z=0):
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()


def lisser(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# Proportions : ~1,95 m, longues jambes, taille fine, torse bombé.
# Le perso regarde vers -Y, sa gauche est +X.
# ---------------------------------------------------------------------------
HANCHE = 0.98
GENOU = 0.52
TETE = Vector((0, 0, 1.73))
COU = Vector((0, -0.01, 1.57))
ECHELLE_TETE = 1.15
EPAULE = Vector((0.22, 0.0, 1.49))
COUDE = Vector((0.29, 0.0, 1.21))
POIGNET = Vector((0.31, -0.05, 0.96))
BOUT_MAIN = Vector((0.315, -0.06, 0.87))
CHEVILLE = Vector((0.12, 0.0, 0.08))

PROFIL_CORPS = [(0.15, 0.94), (0.16, 1.02), (0.165, 1.12), (0.19, 1.24), (0.215, 1.36),
                (0.22, 1.45), (0.19, 1.52), (0.11, 1.57), (0.05, 1.59)]
ECRASE_Y = 0.72
Z_TORSE = 1.38


def bosse_torse(z):
    return math.exp(-((z - Z_TORSE) / 0.12) ** 2)


def rayon_torse(r, z, a, force=0.2):
    devant = max(0.0, -math.sin(a))
    return r * (1 + force * bosse_torse(z) * devant ** 2)


def rayon_profil(z):
    for (r0, z0), (r1, z1) in zip(PROFIL_CORPS, PROFIL_CORPS[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return PROFIL_CORPS[0][0] if z < PROFIL_CORPS[0][1] else PROFIL_CORPS[-1][0]


def surface_avant(x, z, marge=0.0):
    r = rayon_profil(z)
    a = -math.pi / 2
    for _ in range(4):
        rr = rayon_torse(r, z, a)
        a = -math.acos(max(-1.0, min(1.0, x / rr)))
    rr = rayon_torse(r, z, a)
    return rr * math.sin(a) * ECRASE_Y - marge


def poids_corps(co):
    t = lisser((co.z - 1.04) / 0.22)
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
        (f"Cuisse.{cote}", (0.11 * s, 0.0, HANCHE), (0.12 * s, 0.0, GENOU), "Bassin"),
        (f"Jambe.{cote}", (0.12 * s, 0.0, GENOU), _sym(CHEVILLE, s), f"Cuisse.{cote}"),
        (f"Pied.{cote}", _sym(CHEVILLE, s), (0.12 * s, -0.14, 0.03), f"Jambe.{cote}"),
    ]


OS = [
    ("Racine", (0, 0, 0), (0, 0, 0.15), None),
    ("Bassin", (0, 0, HANCHE), (0, 0, 1.12), "Racine"),
    ("Torse", (0, 0, 1.12), (0, 0, 1.56), "Bassin"),
    ("Tete", (0, 0, 1.57), (0, 0, 1.95), "Torse"),
    *os_bras("L"), *os_bras("R"),
    *os_jambe("L"), *os_jambe("R"),
]


# ---------------------------------------------------------------------------
# Corps
# ---------------------------------------------------------------------------
def corps(at):
    # Chemise de lin
    at.poids_fn = poids_corps
    at.tour("Chemise", PROFIL_CORPS, "lin", "Torse", seg=12, echelle_y=ECRASE_Y,
            rayon_fn=rayon_torse)
    # Gilet de cuir ouvert
    profil_gilet = [(0.172, 0.99), (0.178, 1.06), (0.2, 1.2), (0.228, 1.34), (0.236, 1.44),
                    (0.206, 1.51), (0.13, 1.565)]
    debut, fin = math.radians(-60), math.radians(240)
    gilet = at.tour("Gilet", profil_gilet, "cuir", "Torse", seg=14, echelle_y=ECRASE_Y,
                    angle_debut=debut, angle_fin=fin,
                    rayon_fn=lambda r, z, a: rayon_torse(r, z, a, force=0.12))
    at.interieur(gilet, "cuir_fonce", retrait=0.012)
    # Ceinture
    at.tour("Ceinture", [(0.17, 0.995), (0.176, 1.06)], "cuir_fonce", "Bassin", seg=12,
            echelle_y=ECRASE_Y, rayon_fn=lambda r, z, a: rayon_torse(r * 1.06, z, a))
    at.poids_fn = None
    yb = surface_avant(0, 1.03, 0.02)
    at.boite("Boucle", (0, yb, 1.028), (0.07, 0.016, 0.06), "laiton", "Bassin")
    at.boite("BoucleTrou", (0, yb - 0.007, 1.028), (0.04, 0.01, 0.032), "cuir_fonce", "Bassin")

    # Cartouchière en travers du torse (épaule gauche -> hanche droite)
    pts = []
    for i in range(8):
        t = i / 7
        x = 0.15 - 0.31 * t
        z = 1.49 - 0.46 * t
        pts.append(Vector((x, surface_avant(x, z, 0.016), z)))
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        os_n = "Torse" if (p0.z + p1.z) / 2 > 1.08 else "Bassin"
        at.tube(f"Cartouchiere{i}", p0, p1, 0.03, 0.03, "cuir_fonce", os_n, seg=4, ecrase=0.25,
                lisse=False)
    for i in range(1, 6):
        p = pts[i].lerp(pts[i + 1], 0.5)
        d = (pts[i + 1] - pts[i]).normalized()
        ang = math.degrees(math.atan2(d.z, d.x))
        at.boite(f"Cartouche{i}", p + Vector((0, -0.012, 0)), (0.026, 0.02, 0.04), "cuir_clair",
                 "Torse" if p.z > 1.08 else "Bassin", rot=rotation(y=-(ang + 90)))
        at.boite(f"Capsule{i}", p + Vector((0, -0.016, 0)) + d.cross(Vector((0, 1, 0))) * -0.0,
                 (0.012, 0.012, 0.012), "laiton", "Torse" if p.z > 1.08 else "Bassin")

    # Cou
    at.tube("Cou", (0, -0.005, 1.52), (0, -0.012, 1.66), 0.056, 0.05, "peau_garde", "Tete", seg=8)


def bras(at):
    d_av = (POIGNET - COUDE).normalized()
    objs = [
        at.sphere("Epaule.L", EPAULE + Vector((0.005, 0, 0)), (0.07, 0.068, 0.07), "lin",
                  "Bras.L", seg=8, anneaux=6),
        at.tube("Manche.L", EPAULE, COUDE + Vector((0, 0, 0.03)), 0.066, 0.056, "lin", "Bras.L", seg=8),
        # Manche retroussée
        at.tore("Retrousse.L", COUDE + Vector((0, 0, 0.03)), 0.052, 0.018, "lin", "Bras.L",
                seg=8, seg2=4, rot=(Vector((0, 0, 1)).rotation_difference(COUDE - EPAULE).to_matrix())),
        at.sphere("Coude.L", COUDE, (0.048, 0.048, 0.048), "peau_garde", "AvantBras.L", seg=7, anneaux=5),
        at.tube("AvantBras.L", COUDE, POIGNET, 0.047, 0.04, "peau_garde", "AvantBras.L", seg=7),
        at.tube("Brassard.L", POIGNET - d_av * 0.1, POIGNET + d_av * 0.005, 0.05, 0.047, "cuir",
                "AvantBras.L", seg=7, lisse=False),
    ]
    d = (BOUT_MAIN - POIGNET).normalized()
    objs.append(at.sphere("Main.L", POIGNET + d * 0.06, (0.045, 0.04, 0.06), "peau_garde",
                          "Main.L", seg=8, anneaux=6, lisse=False))
    objs.append(at.sphere("Pouce.L", POIGNET + d * 0.045 + Vector((-0.03, -0.035, 0.0)),
                          (0.017, 0.017, 0.03), "peau_garde", "Main.L", seg=6, anneaux=4))
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))


def jambes(at):
    at.sphere("Bassin", (0, 0.005, HANCHE - 0.03), (0.17, 0.13, 0.1), "ardoise_fonce", "Bassin",
              seg=10, anneaux=6)
    objs = [
        at.tube("Cuisse.L", (0.11, 0, HANCHE), (0.12, 0, GENOU - 0.02), 0.082, 0.064,
                "ardoise_fonce", "Cuisse.L", seg=8),
        at.tube("Mollet.L", (0.12, 0, GENOU + 0.02), (0.12, 0, 0.5), 0.062, 0.06, "ardoise_fonce",
                "Jambe.L", seg=8),
        at.tube("Botte.L", (0.12, 0, 0.6), (0.12, 0, 0.04), 0.066, 0.06, "botte_noire", "Jambe.L",
                seg=8),
        at.tube("RevBotte.L", (0.12, 0, 0.66), (0.12, 0, 0.56), 0.082, 0.075, "cuir_fonce", "Jambe.L",
                seg=8),
        at.sphere("Pied.L", (0.12, -0.065, 0.04), (0.058, 0.12, 0.042), "botte_noire", "Pied.L",
                  seg=8, anneaux=6),
        at.boite("Talon.L", (0.12, 0.03, 0.022), (0.06, 0.06, 0.044), "cuir_fonce", "Jambe.L"),
    ]
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))


# ---------------------------------------------------------------------------
# Tête : mâchoire carrée, sourcils en V, il aboie
# ---------------------------------------------------------------------------
def tete(at):
    debut = len(at.morceaux)
    _tete(at)
    m = Matrix.Translation(COU) @ Matrix.Scale(ECHELLE_TETE, 4) @ Matrix.Translation(-COU)
    for o in at.morceaux[debut:]:
        o.data.transform(m)


def _tete(at):
    T = "Tete"
    c = TETE
    at.sphere("Crane", c, (0.105, 0.115, 0.135), "peau_garde", T, seg=12, anneaux=8,
              deformer=lambda v: Vector((v.x * (1.12 if v.z < 0 else 1), v.y,
                                         v.z * (1.08 if v.z < 0 else 1))))
    # Menton carré, mal rasé
    at.sphere("Menton", c + Vector((0, -0.045, -0.105)), (0.085, 0.075, 0.048), "cheveux_bruns", T,
              seg=8, anneaux=5, lisse=False,
              deformer=lambda v: Vector((v.x, v.y, max(v.z, -0.6))))
    for s in (1, -1):
        at.sphere(f"Oreille{s}", c + Vector((0.106 * s, 0.01, 0.0)), (0.016, 0.028, 0.038),
                  "peau_garde", T, seg=6, anneaux=4, lisse=False)
        # Yeux plissés, regard noir
        at.sphere(f"Oeil{s}", c + Vector((0.041 * s, -0.103, 0.03)), (0.021, 0.01, 0.011),
                  "blanc_sale", T, seg=8, anneaux=5)
        at.sphere(f"Pupille{s}", c + Vector((0.039 * s, -0.112, 0.029)), (0.009, 0.005, 0.009),
                  "pupille", T, seg=6, anneaux=4)
        # Gros sourcils en V
        at.boite(f"Sourcil{s}", c + Vector((0.043 * s, -0.116, 0.05)), (0.062, 0.028, 0.022),
                 "cheveux_bruns", T, rot=rotation(y=-26 * s))
        # Longues rouflaquettes
        at.boite(f"Favori{s}", c + Vector((0.1 * s, -0.025, -0.035)), (0.022, 0.05, 0.1),
                 "cheveux_bruns", T, rot=rotation(z=8 * s))
    # Arcade sourcilière
    at.sphere("Arcade", c + Vector((0, -0.098, 0.052)), (0.085, 0.03, 0.022), "peau_garde", T,
              seg=8, anneaux=4, lisse=False)
    # Nez cassé
    at.sphere("Nez", c + Vector((0.006, -0.124, -0.002)), (0.022, 0.04, 0.045), "nez_garde", T,
              seg=6, anneaux=4, lisse=False, rot=rotation(x=-15, z=18))
    # Moustache taillée au cordeau
    at.boite("Moustache", c + Vector((0, -0.118, -0.045)), (0.085, 0.026, 0.02), "cheveux_bruns", T)
    # Bouche grande ouverte : il gueule
    at.sphere("Bouche", c + Vector((0, -0.112, -0.078)), (0.034, 0.022, 0.03), "pupille", T,
              seg=8, anneaux=5, lisse=False,
              deformer=lambda v: Vector((v.x * (1 - 0.25 * max(0, -v.z)), v.y, v.z)))
    at.boite("Dents", c + Vector((0, -0.13, -0.061)), (0.044, 0.008, 0.011), "blanc_sale", T)
    at.sphere("Langue", c + Vector((0, -0.12, -0.093)), (0.022, 0.012, 0.008), "nez_garde", T,
              seg=6, anneaux=3, lisse=False)
    # Cicatrice sur la joue gauche
    at.boite("Cicatrice", c + Vector((0.068, -0.092, -0.018)), (0.008, 0.008, 0.07), "cicatrice", T,
             rot=rotation(y=30))
    bandana(at)


def bandana(at):
    T = "Tete"
    c = TETE
    # Calotte de tissu, plus basse derrière que devant
    at.sphere("Bandana", c + Vector((0, 0.008, 0.04)), (0.116, 0.126, 0.118), "bandana", T,
              seg=12, anneaux=8, lisse=False,
              deformer=lambda v: Vector((v.x, v.y, max(v.z, 0.02 - 0.3 * v.y))))
    # Ourlet roulé sur le front
    at.tore("Ourlet", c + Vector((0, 0.004, 0.058)), 0.113, 0.011, "bandana", T, seg=14, seg2=4,
            rot=rotation(x=-14), echelle_y=1.09)
    # Nœud et pans qui pendent derrière
    at.sphere("Noeud", c + Vector((0, 0.13, 0.04)), (0.03, 0.022, 0.025), "bandana", T,
              seg=6, anneaux=4, lisse=False)
    for s in (1, -1):
        at.tube(f"Pan{s}", c + Vector((0.008 * s, 0.135, 0.035)), c + Vector((0.035 * s, 0.17, -0.085)),
                0.022, 0.014, "bandana", T, seg=4, ecrase=0.3, lisse=False)


# ---------------------------------------------------------------------------
# Accessoires
# ---------------------------------------------------------------------------
def sablier(at):
    """Sablier tenu dans la main gauche."""
    M = "Main.L"
    c = Vector((0.318, -0.1, 0.89))
    h = 0.1
    for s in (1, -1):
        at.tube(f"SabDisque{s}", c + Vector((0, 0, h * s)), c + Vector((0, 0, (h + 0.016) * s)),
                0.048, 0.048, "bois", M, seg=8, lisse=False)
    for i in range(3):
        a = 2 * math.pi * i / 3 + 0.4
        p = Vector((math.cos(a) * 0.038, math.sin(a) * 0.038, 0))
        at.tube(f"SabMontant{i}", c + p + Vector((0, 0, -h)), c + p + Vector((0, 0, h)), 0.006, 0.006,
                "laiton", M, seg=4, lisse=False)
    at.tube("SabVerreHaut", c + Vector((0, 0, h)), c, 0.032, 0.006, "blanc_sale", M, seg=8)
    at.tube("SabVerreBas", c, c + Vector((0, 0, -h)), 0.006, 0.032, "blanc_sale", M, seg=8)
    # le sable : un petit tas en bas, un reste en haut
    at.tube("SableBas", c + Vector((0, 0, -h + 0.002)), c + Vector((0, 0, -h + 0.05)), 0.03, 0.004,
            "sable", M, seg=8)
    at.tube("SableHaut", c + Vector((0, 0, 0.02)), c + Vector((0, 0, 0.05)), 0.008, 0.02, "sable", M, seg=8)


def mousquet(at):
    """Long mousquet tenu dans la main droite, crosse posée au sol."""
    M = "Main.R"
    x, y = -0.318, -0.075

    def p(z):
        return Vector((x, y, z))

    at.boite("Crosse", p(0.11) + Vector((0, 0.01, 0)), (0.04, 0.11, 0.22), "bois_use", M)
    at.tube("Fut", p(0.21), p(0.72), 0.034, 0.024, "bois_use", M, seg=6, lisse=False)
    at.boite("Platine", p(0.66) + Vector((0.018, 0, 0)), (0.012, 0.05, 0.07), "gris_fonce", M)
    at.boite("Chien", p(0.71) + Vector((0.022, 0.015, 0)), (0.01, 0.015, 0.035), "gris_fonce", M,
             rot=rotation(x=-25))
    at.tube("Canon", p(0.55), p(1.44), 0.015, 0.013, "botte_noire", M, seg=6)
    at.tube("Baguette", p(0.62) + Vector((0, 0.02, 0)), p(1.36) + Vector((0, 0.02, 0)), 0.005, 0.005,
            "bois", M, seg=4, lisse=False)
    for i, z in enumerate((0.78, 1.08, 1.34)):
        at.tore(f"Bague{i}", p(z), 0.02, 0.006, "laiton", M, seg=8, seg2=3)
    at.tore("Bouche", p(1.43), 0.016, 0.005, "laiton", M, seg=8, seg2=3)


# ---------------------------------------------------------------------------
def construire():
    pc.scene_vide()
    at = pc.Atelier()
    corps(at)
    bras(at)
    jambes(at)
    tete(at)
    sablier(at)
    mousquet(at)
    maillage = at.fusionner(NOM)
    squelette = pc.creer_squelette(f"{NOM}_Squelette", OS)
    squelette.name = f"{NOM}_Squelette"
    pc.attacher(maillage, squelette)
    return maillage, squelette


def animations(squelette):
    import animations_garde
    animations_garde.creer(squelette, pc)


pc.lancer(NOM, construire, animations, cible_visage=(0, 0, 1.76))
