"""
Coach (prof de sport) : grand gaillard noir, chauve, carrure en V,
épée dans son fourreau à la hanche gauche.

Trois propositions de tenue (variable d'environnement VARIANTE_COACH) :
  A : maître d'armes — torse nu, baudrier, ceinture de tissu rouge, bouc
  B : coach         — gilet de cuir ouvert, sifflet autour du cou, moustache
  C : gladiateur    — épaulière de cuir, avant-bras bandés, ceinture de tissu rouge, courte barbe (retenue)

Lancer (depuis la racine du projet) :
  VARIANTE_COACH=A /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/coach.py -- [--apercus DOSSIER] [--planche DOSSIER] [--export]
"""
import math
import os
import sys

import bpy  # noqa: F401
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perso_commun as pc  # noqa: E402

NOM = "Coach"
VARIANTE = os.environ.get("VARIANTE_COACH", "C")  # retenue : C + ceinture de tissu
PEAU = pc._degrade(5, 1, 0.5, 0.9)
LEVRES = pc._case(0, 4)
POILS = pc._case(1, 5)


def rotation(x=0, y=0, z=0):
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()


def lisser(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# Proportions : ~1,90 m, épaules larges, taille fine.
# Le perso regarde vers -Y (= +Z dans Unity), sa gauche est +X.
# ---------------------------------------------------------------------------
HANCHE = 0.92
GENOU = 0.49
CHEVILLE = Vector((0.11, 0.0, 0.07))
TETE = Vector((0, 0, 1.71))
COU = Vector((0, -0.01, 1.57))
ECHELLE_TETE = 1.05
EPAULE = Vector((0.265, 0.0, 1.475))
COUDE = Vector((0.335, 0.02, 1.2))
POIGNET = Vector((0.36, -0.02, 0.965))
BOUT_MAIN = Vector((0.365, -0.03, 0.875))

PROFIL_CORPS = [(0.15, 0.88), (0.155, 0.98), (0.15, 1.06), (0.172, 1.16), (0.215, 1.29),
                (0.245, 1.4), (0.24, 1.47), (0.155, 1.54), (0.07, 1.57)]
ECRASE_Y = 0.62
Z_TORSE = 1.37


def rayon_profil(z):
    for (r0, z0), (r1, z1) in zip(PROFIL_CORPS, PROFIL_CORPS[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return PROFIL_CORPS[0][0] if z < PROFIL_CORPS[0][1] else PROFIL_CORPS[-1][0]


def rayon_torse(r, z, a, force=0.2):
    devant = max(0.0, -math.sin(a))
    return r * (1 + force * math.exp(-((z - Z_TORSE) / 0.1) ** 2) * devant ** 2)


def avant(x, z, marge=0.0):
    r = rayon_profil(z)
    a = -math.pi / 2
    for _ in range(4):
        rr = rayon_torse(r, z, a)
        a = -math.acos(max(-1.0, min(1.0, x / rr)))
    return rayon_torse(r, z, a) * math.sin(a) * ECRASE_Y - marge


def poids_corps(co):
    t = lisser((co.z - 0.98) / 0.24)
    return {"Bassin": 1 - t, "Torse": t}


# ---------------------------------------------------------------------------
# Squelette (mêmes noms d'os que les autres persos)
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
        (f"Cuisse.{cote}", (0.11 * s, 0.0, HANCHE), (0.115 * s, 0.0, GENOU), "Bassin"),
        (f"Jambe.{cote}", (0.115 * s, 0.0, GENOU), _sym(CHEVILLE, s), f"Cuisse.{cote}"),
        (f"Pied.{cote}", _sym(CHEVILLE, s), (0.11 * s, -0.14, 0.025), f"Jambe.{cote}"),
    ]


OS = [
    ("Racine", (0, 0, 0), (0, 0, 0.15), None),
    ("Bassin", (0, 0, HANCHE), (0, 0, 1.05), "Racine"),
    ("Torse", (0, 0, 1.05), (0, 0, 1.55), "Bassin"),
    ("Tete", (0, 0, 1.56), (0, 0, 1.9), "Torse"),
    *os_bras("L"), *os_bras("R"),
    *os_jambe("L"), *os_jambe("R"),
]


# ---------------------------------------------------------------------------
# Base commune
# ---------------------------------------------------------------------------
def corps(at):
    at.poids_fn = poids_corps
    at.tour("Torse", PROFIL_CORPS, PEAU, "Torse", seg=14, echelle_y=ECRASE_Y, rayon_fn=rayon_torse,
            lisse=False)
    at.poids_fn = None
    at.tube("Cou", (0, -0.005, 1.5), (0, -0.012, 1.65), 0.074, 0.064, PEAU, "Tete", seg=8, lisse=False)


def bras(at):
    d = (BOUT_MAIN - POIGNET).normalized()
    d_av = (POIGNET - COUDE).normalized()
    objs = [
        at.sphere("Epaule.L", EPAULE, (0.074, 0.074, 0.074), PEAU, "Bras.L", seg=8, anneaux=6, lisse=False),
        at.tube("Bras.L", EPAULE, COUDE, 0.074, 0.056, PEAU, "Bras.L", seg=8, lisse=False),
        at.sphere("Coude.L", COUDE, (0.054, 0.054, 0.054), PEAU, "AvantBras.L", seg=7, anneaux=5, lisse=False),
        at.tube("AvantBras.L", COUDE, POIGNET, 0.06, 0.042, PEAU, "AvantBras.L", seg=7, lisse=False),
        at.sphere("Main.L", POIGNET + d * 0.06, (0.048, 0.04, 0.066), PEAU, "Main.L", seg=8, anneaux=6,
                  lisse=False),
        at.sphere("Pouce.L", POIGNET + d * 0.045 + Vector((-0.03, -0.033, 0.0)), (0.017, 0.017, 0.034),
                  PEAU, "Main.L", seg=6, anneaux=4),
    ]
    if VARIANTE == "A":
        objs.append(at.tube("Brassard.L", POIGNET - d_av * 0.12, POIGNET + d_av * 0.01, 0.05, 0.046,
                            "cuir", "AvantBras.L", seg=7, lisse=False))
    if VARIANTE == "C":
        for i in range(4):
            t0 = 0.35 + i * 0.16
            p0 = COUDE + (POIGNET - COUDE) * t0
            p1 = COUDE + (POIGNET - COUDE) * (t0 + 0.13)
            objs.append(at.tube(f"Bande{i}.L", p0, p1, 0.058 - 0.004 * i, 0.055 - 0.004 * i, "lin",
                                "AvantBras.L", seg=7, lisse=False))
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))


def jambes(at):
    pantalon = {"A": "ardoise_fonce", "B": "toile", "C": "ardoise_fonce"}[VARIANTE]
    at.sphere("Fond", (0, 0.005, HANCHE - 0.02), (0.17, 0.13, 0.11), pantalon, "Bassin", seg=10, anneaux=6)
    at.tour("Taille", [(0.152, HANCHE - 0.03), (0.157, HANCHE + 0.05)], pantalon, "Bassin", seg=10,
            echelle_y=0.74, fermer_haut=False, fermer_bas=False)
    objs = [
        at.tube("Cuisse.L", (0.11, 0, HANCHE + 0.02), (0.115, 0, GENOU - 0.02), 0.1, 0.078, pantalon,
                "Cuisse.L", seg=8, lisse=False),
        at.tube("Mollet.L", (0.115, 0, GENOU + 0.02), (0.11, 0, 0.36), 0.078, 0.07, pantalon,
                "Jambe.L", seg=8, lisse=False),
        at.tube("Botte.L", (0.11, 0, 0.42), (0.11, 0, 0.04), 0.072, 0.066, "botte_noire", "Jambe.L", seg=8),
        at.tube("RevBotte.L", (0.11, 0, 0.47), (0.11, 0, 0.39), 0.084, 0.078, "cuir_fonce", "Jambe.L", seg=8),
        at.sphere("Pied.L", (0.11, -0.07, 0.042), (0.062, 0.13, 0.045), "botte_noire", "Pied.L",
                  seg=8, anneaux=6),
        at.boite("Talon.L", (0.11, 0.035, 0.022), (0.065, 0.065, 0.044), "cuir_fonce", "Jambe.L"),
    ]
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))


def epee(at):
    """Épée dans son fourreau, à la hanche gauche, poignée vers l'avant."""
    B = "Bassin"
    haut = Vector((0.2, -0.06, HANCHE + 0.02))
    bas = Vector((0.25, 0.26, 0.42))
    d = (bas - haut).normalized()
    at.tube("Fourreau", haut, bas, 0.03, 0.022, "cuir_fonce", B, seg=6, ecrase=0.45, lisse=False)
    at.tube("Bouterolle", bas - d * 0.06, bas + d * 0.01, 0.026, 0.01, "laiton", B, seg=6, ecrase=0.45,
            lisse=False)
    at.tube("Chape", haut - d * 0.005, haut + d * 0.05, 0.034, 0.033, "laiton", B, seg=6, ecrase=0.5,
            lisse=False)
    garde = haut - d * 0.012
    perp = d.cross(Vector((1, 0, 0))).normalized()
    at.tube("Garde", garde + perp * 0.075, garde - perp * 0.075, 0.012, 0.012, "laiton", B, seg=5,
            lisse=False)
    poignee = garde - d * 0.14
    at.tube("Poignee", garde, poignee, 0.016, 0.016, "cuir_fonce", B, seg=6, lisse=False)
    at.sphere("Pommeau", poignee - d * 0.012, (0.024, 0.024, 0.024), "laiton", B, seg=6, anneaux=4,
              lisse=False)
    # Ceinture d'épée
    at.tour("CeintureEpee", [(0.158, HANCHE + 0.0), (0.163, HANCHE + 0.045)], "cuir_fonce", B, seg=12,
            echelle_y=0.76, fermer_haut=False, fermer_bas=False, lisse=False)


# ---------------------------------------------------------------------------
# Tête : crâne rasé, mâchoire carrée, regard dur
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
    at.sphere("Crane", c, (0.095, 0.105, 0.12), PEAU, T, seg=12, anneaux=8,
              deformer=lambda v: Vector((v.x * (1.1 if v.z < 0 else 1), v.y, v.z)))
    for s in (1, -1):
        at.sphere(f"Oreille{s}", c + Vector((0.098 * s, 0.005, 0.0)), (0.014, 0.026, 0.036), PEAU, T,
                  seg=6, anneaux=4, lisse=False)
        at.sphere(f"Oeil{s}", c + Vector((0.036 * s, -0.091, 0.022)), (0.019, 0.009, 0.0095),
                  "blanc_sale", T, seg=8, anneaux=5)
        at.sphere(f"Pupille{s}", c + Vector((0.035 * s, -0.099, 0.022)), (0.0085, 0.004, 0.0085),
                  "pupille", T, seg=6, anneaux=4)
        at.boite(f"Sourcil{s}", c + Vector((0.037 * s, -0.097, 0.04)), (0.05, 0.018, 0.015), "pupille", T,
                 rot=rotation(y=-14 * s))
        if VARIANTE in ("A", "C"):
            at.tore(f"Anneau{s}", c + Vector((0.103 * s, 0.0, -0.035)), 0.015, 0.0045, "laiton", T,
                    seg=8, seg2=3, rot=rotation(y=90))
    at.sphere("Arcade", c + Vector((0, -0.088, 0.034)), (0.075, 0.024, 0.017), PEAU, T, seg=8, anneaux=4,
              lisse=False)
    # Nez droit
    at.sphere("Nez", c + Vector((0, -0.102, -0.004)), (0.016, 0.026, 0.032), PEAU, T, seg=6, anneaux=4,
              lisse=False, rot=rotation(x=-10))
    # Lèvres serrées
    at.boite("Levres", c + Vector((0, -0.097, -0.055)), (0.046, 0.014, 0.013), LEVRES, T)
    at.boite("Bouche", c + Vector((0, -0.105, -0.055)), (0.04, 0.004, 0.004), "pupille", T)
    if VARIANTE == "A":
        # Petit bouc taillé net
        at.boite("Bouc", c + Vector((0, -0.09, -0.094)), (0.036, 0.026, 0.03), POILS, T)
        at.boite("Mouche", c + Vector((0, -0.101, -0.07)), (0.014, 0.008, 0.012), POILS, T)
    if VARIANTE == "B":
        # Fine moustache
        at.boite("Moustache", c + Vector((0, -0.106, -0.041)), (0.05, 0.01, 0.009), POILS, T)
    if VARIANTE == "C":
        # Courte barbe arrondie sur le menton
        at.sphere("Barbe", c + Vector((0, -0.075, -0.098)), (0.06, 0.04, 0.04), POILS, T, seg=8, anneaux=5,
                  lisse=False)
        at.boite("Moustache", c + Vector((0, -0.105, -0.041)), (0.055, 0.012, 0.011), POILS, T)


# ---------------------------------------------------------------------------
# Tenues
# ---------------------------------------------------------------------------
def ceinture_tissu(at):
    """Large ceinture de tissu rouge sombre nouée sur la hanche droite."""
    at.tour("Ceinture", [(0.155, HANCHE + 0.04), (0.16, HANCHE + 0.13)], "bandana", "Bassin", seg=12,
            echelle_y=0.75, fermer_haut=False, fermer_bas=False, lisse=False)
    at.interieur(at.morceaux[-1], "bandana", retrait=0.006)
    n = Vector((-0.13, -0.075, HANCHE + 0.085))
    at.sphere("Noeud", n, (0.028, 0.02, 0.028), "bandana", "Bassin", seg=6, anneaux=4, lisse=False)
    at.tube("Pan1", n, n + Vector((-0.02, -0.01, -0.22)), 0.032, 0.024, "bandana", "Bassin", seg=4,
            ecrase=0.3, lisse=False)
    at.tube("Pan2", n, n + Vector((-0.05, 0.01, -0.17)), 0.028, 0.02, "bandana", "Bassin", seg=4,
            ecrase=0.3, lisse=False)


def tenue_a(at):
    """Maître d'armes : baudrier en cuir, ceinture de tissu rouge."""
    pts = []
    for i in range(8):
        t = i / 7
        x = -0.19 + 0.37 * t
        z = 1.47 - 0.52 * t
        pts.append(Vector((x, avant(x, z, 0.014), z)))
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        at.tube(f"Baudrier{i}", p0, p1, 0.038, 0.038, "cuir", "Torse" if p0.z > 1.08 else "Bassin",
                seg=4, ecrase=0.25, lisse=False)
    at.boite("BoucleBaudrier", pts[2] + Vector((0, -0.012, 0)), (0.05, 0.012, 0.045), "laiton", "Torse",
             rot=rotation(y=-55))
    ceinture_tissu(at)


def tenue_b(at):
    """Coach : gilet de cuir ouvert sans manches, sifflet autour du cou."""
    profil = [(0.157, 0.97), (0.155, 1.06), (0.177, 1.16), (0.22, 1.29), (0.25, 1.4), (0.245, 1.47),
              (0.16, 1.54)]
    at.poids_fn = poids_corps
    gilet = at.tour("Gilet", profil, "botte_noire", "Torse", seg=14, echelle_y=ECRASE_Y,
                    angle_debut=math.radians(-68), angle_fin=math.radians(248),
                    rayon_fn=lambda r, z, a: rayon_torse(r * 1.05, z, a, force=0.24), lisse=False)
    at.interieur(gilet, "cuir_fonce", retrait=0.01)
    at.poids_fn = None
    # ceinture
    at.tour("Ceinture", [(0.155, HANCHE + 0.04), (0.16, HANCHE + 0.1)], "cuir", "Bassin", seg=12,
            echelle_y=0.75, fermer_haut=False, fermer_bas=False, lisse=False)
    at.boite("Boucle", (0, -0.125, HANCHE + 0.07), (0.06, 0.014, 0.05), "laiton", "Bassin")
    # cordon et sifflet
    at.tore("Cordon", (0, -0.03, 1.5), 0.085, 0.005, "bandana", "Torse", seg=14, seg2=3,
            rot=rotation(x=-35), echelle_y=1.15)
    pz = 1.38
    p = Vector((0.0, avant(0.0, pz, 0.025), pz))
    at.tube("Sifflet", p + Vector((-0.03, 0, 0)), p + Vector((0.03, 0, 0)), 0.016, 0.016, "laiton", "Torse",
            seg=7, lisse=False)
    at.sphere("SiffletBoule", p + Vector((0.025, 0, -0.008)), (0.022, 0.02, 0.022), "laiton", "Torse",
              seg=7, anneaux=5, lisse=False)


def tenue_c(at):
    """Gladiateur : épaulière de cuir à gauche + sangle, ceinture de tissu rouge."""
    centre = EPAULE + Vector((0.015, 0, 0.02))
    for i, (r, dz) in enumerate(((0.105, 0.0), (0.098, -0.04), (0.09, -0.08))):
        at.sphere(f"Epauliere{i}", centre + Vector((0.012 * i, 0, dz)), (r, r * 0.95, r * 0.7),
                  "cuir" if i % 2 == 0 else "cuir_fonce", "Bras.L", seg=10, anneaux=6, lisse=False,
                  rot=rotation(y=-25), deformer=lambda v: Vector((v.x, v.y, max(v.z, 0.0))))
    pts = []
    for i in range(8):
        t = i / 7
        x = 0.2 - 0.36 * t
        z = 1.42 - 0.38 * t
        pts.append(Vector((x, avant(x, z, 0.014), z)))
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        at.tube(f"Sangle{i}", p0, p1, 0.03, 0.03, "cuir_fonce", "Torse", seg=4, ecrase=0.25, lisse=False)
    ceinture_tissu(at)


# ---------------------------------------------------------------------------
def construire():
    pc.scene_vide()
    at = pc.Atelier()
    corps(at)
    bras(at)
    jambes(at)
    tete(at)
    epee(at)
    {"A": tenue_a, "B": tenue_b, "C": tenue_c}[VARIANTE](at)
    maillage = at.fusionner(NOM)
    squelette = pc.creer_squelette(f"{NOM}_Squelette", OS)
    squelette.name = f"{NOM}_Squelette"
    pc.attacher(maillage, squelette)
    return maillage, squelette


def animations(squelette):
    chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), "animations_coach.py")
    if os.path.exists(chemin):
        import animations_coach
        animations_coach.creer(squelette, pc)


pc.lancer(NOM, construire, animations, cible_visage=(0, 0, 1.72))
