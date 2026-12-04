"""
Capitaine de fin : il attend sur le ponton et pose la dernière énigme.

Propositions (variable d'environnement VARIANTE_CAPITAINE) :
  A : le légendaire  — long manteau bordeaux, tricorne noir à plume, longue barbe noire tressée, sabre
  B : le vieux loup  — (retenu pour le capitaine de fin) manteau bleu marine à épaulettes d'or, bicorne, barbe blanche, crochet, longue-vue
  C : la pirate      — (PNJ de décor du village, exportée sous le nom « Pirate ») chemise blanche, corset de cuir, ceinture rouge, tricorne de cuir, cheveux roux, sabre

Lancer (depuis la racine du projet) :
  VARIANTE_CAPITAINE=A /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/capitaine.py -- [--apercus DOSSIER] [--planche DOSSIER] [--export]
"""
import math
import os
import sys

import bpy  # noqa: F401
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perso_commun as pc  # noqa: E402

VARIANTE = os.environ.get("VARIANTE_CAPITAINE", "B")  # B = le capitaine de fin ; C = pirate du village (décor)
NOM = {"A": "CapitaineA", "B": "Capitaine", "C": "Pirate"}[VARIANTE]
FEMME = VARIANTE == "C"

PEAU = {"A": pc._degrade(3, 1, 0.05, 0.55), "B": pc._degrade(5, 1, 0.05, 0.5),
        "C": pc._degrade(4, 1, 0.05, 0.45)}[VARIANTE]
POILS = {"A": pc._case(0, 5), "B": pc._case(14, 5), "C": pc._case(11, 2)}[VARIANTE]
LEVRES = pc._case(0, 4) if not FEMME else pc._case(11, 4)
MANTEAU = {"A": pc._degrade(2, 0, 0.72, 0.98), "B": pc._case(8, 0)}.get(VARIANTE)
REVERS = {"A": "or", "B": "or"}.get(VARIANTE)
METAL = pc._case(12, 5)


def rotation(x=0, y=0, z=0):
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()


def lisser(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# Proportions : ~1,82 m (un peu plus fin pour la capitaine).
# Le perso regarde vers -Y (= +Z dans Unity), sa gauche est +X.
# ---------------------------------------------------------------------------
HANCHE = 0.9
GENOU = 0.48
CHEVILLE = Vector((0.1, 0.0, 0.07))
TETE = Vector((0, 0, 1.65))
COU = Vector((0, -0.01, 1.5))
ECHELLE_TETE = 1.12
EPAULE = Vector((0.205 if FEMME else 0.225, 0.0, 1.41))
COUDE = Vector((0.26 if FEMME else 0.28, 0.02, 1.15))
POIGNET = Vector((0.29 if FEMME else 0.31, -0.02, 0.93))
BOUT_MAIN = Vector((0.295 if FEMME else 0.315, -0.03, 0.85))

if FEMME:
    PROFIL_CORPS = [(0.16, 0.86), (0.165, 0.96), (0.13, 1.06), (0.14, 1.16), (0.165, 1.27),
                    (0.18, 1.36), (0.175, 1.41), (0.12, 1.47), (0.058, 1.5)]
else:
    PROFIL_CORPS = [(0.15, 0.86), (0.157, 0.96), (0.152, 1.05), (0.165, 1.15), (0.192, 1.27),
                    (0.207, 1.36), (0.2, 1.41), (0.13, 1.47), (0.065, 1.5)]
ECRASE_Y = 0.66
Z_TORSE = 1.3


def rayon_profil(z, profil=None):
    profil = profil or PROFIL_CORPS
    for (r0, z0), (r1, z1) in zip(profil, profil[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return profil[0][0] if z < profil[0][1] else profil[-1][0]


def rayon_torse(r, z, a, force=None):
    force = (0.28 if FEMME else 0.12) if force is None else force
    devant = max(0.0, -math.sin(a))
    return r * (1 + force * math.exp(-((z - Z_TORSE) / 0.09) ** 2) * devant ** 2)


def poids_corps(co):
    t = lisser((co.z - 0.96) / 0.24)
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
        (f"Cuisse.{cote}", (0.1 * s, 0.0, HANCHE), (0.105 * s, 0.0, GENOU), "Bassin"),
        (f"Jambe.{cote}", (0.105 * s, 0.0, GENOU), _sym(CHEVILLE, s), f"Cuisse.{cote}"),
        (f"Pied.{cote}", _sym(CHEVILLE, s), (0.1 * s, -0.14, 0.025), f"Jambe.{cote}"),
    ]


OS = [
    ("Racine", (0, 0, 0), (0, 0, 0.15), None),
    ("Bassin", (0, 0, HANCHE), (0, 0, 1.03), "Racine"),
    ("Torse", (0, 0, 1.03), (0, 0, 1.48), "Bassin"),
    ("Tete", (0, 0, 1.49), (0, 0, 1.85), "Torse"),
    *os_bras("L"), *os_bras("R"),
    *os_jambe("L"), *os_jambe("R"),
]


# ---------------------------------------------------------------------------
# Corps : chemise, cou, bras (manches), jambes et bottes
# ---------------------------------------------------------------------------
def corps(at):
    at.poids_fn = poids_corps
    at.tour("Chemise", PROFIL_CORPS, "blanc_sale", "Torse", seg=14, echelle_y=ECRASE_Y, rayon_fn=rayon_torse,
            lisse=False)
    at.poids_fn = None
    at.tube("Cou", (0, -0.005, 1.44), (0, -0.012, 1.58), 0.058 if FEMME else 0.066, 0.054, PEAU, "Tete",
            seg=8, lisse=False)
    # col de chemise ouvert
    at.tore("Col", (0, -0.008, 1.47), 0.075, 0.016, "blanc_sale", "Torse", seg=10, seg2=4, rot=rotation(x=-12),
            echelle_y=0.85)


def bras(at):
    d = (BOUT_MAIN - POIGNET).normalized()
    d_av = (POIGNET - COUDE).normalized()
    manche = MANTEAU or "blanc_sale"
    gros = 1.25 if VARIANTE == "C" else 1.0          # manches bouffantes de chemise
    objs = [
        at.sphere("Epaule.L", EPAULE, (0.068 * gros, 0.068 * gros, 0.068 * gros), manche, "Bras.L", seg=8,
                  anneaux=6, lisse=False),
        at.tube("Bras.L", EPAULE, COUDE, 0.066 * gros, 0.056 * gros, manche, "Bras.L", seg=8, lisse=False),
        at.sphere("Coude.L", COUDE, (0.055 * gros, 0.055 * gros, 0.055 * gros), manche, "AvantBras.L", seg=7,
                  anneaux=5, lisse=False),
        at.tube("AvantBras.L", COUDE, POIGNET - d_av * 0.02, 0.056 * gros, 0.05 * gros, manche, "AvantBras.L",
                seg=7, lisse=False),
    ]
    if MANTEAU:   # gros revers de manche
        objs.append(at.tube("Revers.L", POIGNET - d_av * 0.13, POIGNET + d_av * 0.0, 0.066, 0.07, REVERS,
                            "AvantBras.L", seg=8, lisse=False))
    else:         # poignet de chemise resserré + brassard de cuir
        objs.append(at.tube("Brassard.L", POIGNET - d_av * 0.12, POIGNET + d_av * 0.0, 0.046, 0.043,
                            "cuir", "AvantBras.L", seg=7, lisse=False))
    main = [
        at.sphere("Main.L", POIGNET + d * 0.055, (0.042, 0.035, 0.06), PEAU, "Main.L", seg=8, anneaux=6,
                  lisse=False),
        at.sphere("Pouce.L", POIGNET + d * 0.04 + Vector((-0.026, -0.03, 0.0)), (0.015, 0.015, 0.03),
                  PEAU, "Main.L", seg=6, anneaux=4),
    ]
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))
    if VARIANTE == "B":
        crochet(at)
    else:
        for o in main:
            at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))


def crochet(at):
    """Main droite remplacée par un crochet de fer sur un manchon de cuir."""
    w = Vector((-POIGNET.x, POIGNET.y, POIGNET.z))
    at.tube("Manchon", w + Vector((0, 0, 0.01)), w + Vector((0, -0.005, -0.06)), 0.04, 0.034, "cuir_fonce",
            "Main.R", seg=8, lisse=False)
    pts = [(0, -0.005, -0.06), (0, -0.008, -0.12), (0, -0.025, -0.158), (0, -0.055, -0.165),
           (0, -0.077, -0.145), (0, -0.08, -0.115)]
    pts = [w + Vector(p) for p in pts]
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        r0 = 0.011 - 0.0012 * i
        at.tube(f"Crochet{i}", p0, p1, r0, r0 - 0.0012, METAL, "Main.R", seg=6, lisse=False)
    at.cone("PointeCrochet", pts[-1], pts[-1] + Vector((0, 0.004, 0.02)), 0.005, METAL, "Main.R", seg=5)


def jambes(at):
    pantalon = {"A": "botte_noire", "B": "ardoise_fonce", "C": "toile"}[VARIANTE]
    at.sphere("Fond", (0, 0.005, HANCHE - 0.02), (0.165, 0.125, 0.11), pantalon, "Bassin", seg=10, anneaux=6)
    at.tour("Taille", [(0.15, HANCHE - 0.03), (0.155, HANCHE + 0.06)], pantalon, "Bassin", seg=10,
            echelle_y=0.74, fermer_haut=False, fermer_bas=False)
    haut_botte = 0.6 if VARIANTE in ("A", "C") else 0.45
    objs = [
        at.tube("Cuisse.L", (0.1, 0, HANCHE + 0.02), (0.105, 0, GENOU - 0.02), 0.092, 0.072, pantalon,
                "Cuisse.L", seg=8, lisse=False),
        at.tube("Mollet.L", (0.105, 0, GENOU + 0.02), (0.1, 0, 0.36), 0.072, 0.064, pantalon,
                "Jambe.L", seg=8, lisse=False),
        at.tube("Botte.L", (0.1, 0, haut_botte - 0.04), (0.1, 0, 0.04), 0.068, 0.062, "botte_noire", "Jambe.L",
                seg=8),
        at.tube("RevBotte.L", (0.1, 0, haut_botte + 0.06), (0.1, 0, haut_botte - 0.05), 0.092, 0.076,
                "cuir_fonce", "Cuisse.L" if haut_botte > GENOU else "Jambe.L", seg=8),
        at.sphere("Pied.L", (0.1, -0.07, 0.042), (0.058, 0.13, 0.045), "botte_noire", "Pied.L",
                  seg=8, anneaux=6),
        at.boite("Talon.L", (0.1, 0.035, 0.022), (0.06, 0.06, 0.044), "cuir_fonce", "Jambe.L"),
    ]
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))


# ---------------------------------------------------------------------------
# Manteau long (A, B) : ouvert devant, jusqu'aux genoux
# ---------------------------------------------------------------------------
PROFIL_MANTEAU = [(0.24, 0.5), (0.215, 0.72), (0.185, 0.9), (0.17, 1.03), (0.178, 1.15), (0.205, 1.27),
                  (0.222, 1.36), (0.218, 1.42), (0.14, 1.49)]


def manteau(at):
    debut, fin = math.radians(-62), math.radians(242)

    def rayon(r, z, a):
        return rayon_torse(r, z, a) if z > 1.0 else r

    at.poids_fn = poids_corps
    m = at.tour("Manteau", PROFIL_MANTEAU, MANTEAU, "Torse", seg=16, echelle_y=ECRASE_Y * 1.04,
                angle_debut=debut, angle_fin=fin, rayon_fn=rayon, lisse=False)
    at.interieur(m, "cuir_fonce" if VARIANTE == "A" else "ardoise_fonce", retrait=0.01)
    at.poids_fn = None
    # boutons dorés le long des deux bords
    for a in (debut, fin):
        for k in range(5):
            z = 1.02 + k * 0.075
            r = rayon(rayon_profil(z, PROFIL_MANTEAU), z, a)
            p = Vector((math.cos(a) * r, math.sin(a) * r * ECRASE_Y * 1.04 - 0.004, z))
            at.sphere(f"Bouton{a:.1f}_{k}", p, (0.011, 0.008, 0.011), "or", "Torse", seg=6, anneaux=4,
                      lisse=False)
    # col relevé
    at.tour("ColManteau", [(0.11, 1.46), (0.125, 1.53)], MANTEAU, "Torse", seg=12, echelle_y=0.8,
            angle_debut=math.radians(-40), angle_fin=math.radians(220), fermer_haut=False, fermer_bas=False,
            lisse=False)


def ceinture_cuir(at, z=HANCHE + 0.06):
    at.tour("Ceinture", [(0.157, z - 0.03), (0.16, z + 0.03)], "cuir_fonce", "Bassin", seg=12, echelle_y=0.75,
            fermer_haut=False, fermer_bas=False, lisse=False)
    at.boite("Boucle", (0, -0.122, z), (0.07, 0.014, 0.055), "or", "Bassin")
    at.boite("BoucleTrou", (0, -0.13, z), (0.04, 0.006, 0.028), "cuir_fonce", "Bassin")


def ceinture_tissu(at):
    at.tour("Echarpe", [(0.152, HANCHE + 0.02), (0.157, HANCHE + 0.11)], "bandana", "Bassin", seg=12,
            echelle_y=0.75, fermer_haut=False, fermer_bas=False, lisse=False)
    n = Vector((0.12, -0.075, HANCHE + 0.065))
    at.sphere("NoeudEcharpe", n, (0.026, 0.02, 0.026), "bandana", "Bassin", seg=6, anneaux=4, lisse=False)
    at.tube("Pan1", n, n + Vector((0.02, -0.01, -0.22)), 0.03, 0.022, "bandana", "Bassin", seg=4, ecrase=0.3,
            lisse=False)
    at.tube("Pan2", n, n + Vector((0.05, 0.01, -0.16)), 0.026, 0.018, "bandana", "Bassin", seg=4, ecrase=0.3,
            lisse=False)


def sabre(at, cote=1):
    """Sabre dans son fourreau à la hanche gauche, poignée vers l'avant."""
    B = "Bassin"
    haut = Vector((0.19 * cote, -0.07, HANCHE + 0.02))
    bas = Vector((0.24 * cote, 0.24, 0.42))
    d = (bas - haut).normalized()
    at.tube("Fourreau", haut, bas, 0.028, 0.02, "cuir_fonce", B, seg=6, ecrase=0.45, lisse=False)
    at.tube("Bouterolle", bas - d * 0.06, bas + d * 0.01, 0.024, 0.01, "or", B, seg=6, ecrase=0.45, lisse=False)
    garde = haut - d * 0.01
    poignee = garde - d * 0.12
    at.tube("Poignee", garde, poignee, 0.015, 0.015, "cuir_fonce", B, seg=6, lisse=False)
    # garde en coquille (sabre de pirate)
    at.sphere("Coquille", garde - d * 0.02, (0.05, 0.05, 0.05), "or", B, seg=8, anneaux=5, lisse=False,
              deformer=lambda v: Vector((v.x, v.y, min(v.z, 0.25))))
    at.sphere("Pommeau", poignee - d * 0.01, (0.02, 0.02, 0.02), "or", B, seg=6, anneaux=4, lisse=False)


def longue_vue(at):
    """Longue-vue tenue dans la main gauche, le long de la jambe."""
    p0 = Vector((POIGNET.x + 0.005, -0.05, POIGNET.z - 0.02))
    p1 = p0 + Vector((0.0, -0.05, -0.3))
    d = (p1 - p0).normalized()
    at.tube("VueTube1", p0 - d * 0.05, p0 + d * 0.12, 0.022, 0.022, "or", "Main.L", seg=8, lisse=False)
    at.tube("VueTube2", p0 + d * 0.12, p1, 0.028, 0.03, "cuir_fonce", "Main.L", seg=8, lisse=False)
    at.tube("VueBague", p1 - d * 0.03, p1 + d * 0.005, 0.034, 0.034, "or", "Main.L", seg=8, lisse=False)


def epaulettes(at):
    for s in (1, -1):
        c = Vector((EPAULE.x * s * 0.95, 0, EPAULE.z + 0.06))
        os_n = "Bras.L" if s > 0 else "Bras.R"
        at.sphere(f"Epaulette{s}", c, (0.075, 0.07, 0.022), "or", os_n, seg=10, anneaux=4, lisse=False,
                  rot=rotation(y=-14 * s))
        for k in range(7):          # franges sur le bord extérieur
            p = c + Vector((0.068 * s, -0.06 + k * 0.02, -0.01))
            at.tube(f"Frange{s}_{k}", p, p + Vector((0.004 * s, 0, -0.05)), 0.006, 0.005, "or", os_n, seg=4,
                    lisse=False)


def corset(at):
    """Corset de cuir lacé sur la chemise (capitaine)."""
    prof = [(0.168, 0.92), (0.136, 1.05), (0.142, 1.15), (0.16, 1.25)]
    at.poids_fn = poids_corps
    at.tour("Corset", [(r * 1.07, z) for r, z in prof], "cuir", "Torse", seg=14, echelle_y=ECRASE_Y,
            rayon_fn=lambda r, z, a: rayon_torse(r, z, a, force=0.15), fermer_haut=False, fermer_bas=False,
            lisse=False)
    at.poids_fn = None
    for k in range(5):
        z = 0.96 + k * 0.065
        y = -rayon_profil(z, prof) * 1.07 * ECRASE_Y - 0.004
        at.boite(f"Lacet{k}", (0, y, z), (0.05, 0.006, 0.008), "blanc_sale", "Torse",
                 rot=rotation(y=25 if k % 2 else -25))


# ---------------------------------------------------------------------------
# Tête et chapeaux
# ---------------------------------------------------------------------------
def tete(at):
    debut = len(at.morceaux)
    _tete(at)
    chapeau(at)
    m = Matrix.Translation(COU) @ Matrix.Scale(ECHELLE_TETE, 4) @ Matrix.Translation(-COU)
    for o in at.morceaux[debut:]:
        o.data.transform(m)


def _tete(at):
    T = "Tete"
    c = TETE
    larg = 0.088 if FEMME else 0.094
    at.sphere("Crane", c, (larg, 0.1, 0.115), PEAU, T, seg=12, anneaux=8,
              deformer=lambda v: Vector((v.x * (1.06 if v.z < 0 else 1), v.y, v.z)))
    for s in (1, -1):
        at.sphere(f"Oreille{s}", c + Vector(((larg + 0.004) * s, 0.005, 0.0)), (0.013, 0.024, 0.034), PEAU, T,
                  seg=6, anneaux=4, lisse=False)
        at.sphere(f"Oeil{s}", c + Vector((0.034 * s, -0.087, 0.02)), (0.019, 0.009, 0.0105 if FEMME else 0.0095),
                  "blanc_sale", T, seg=8, anneaux=5)
        at.sphere(f"Pupille{s}", c + Vector((0.033 * s, -0.095, 0.02)), (0.0085, 0.004, 0.0085),
                  "pupille", T, seg=6, anneaux=4)
        sourcil = POILS if VARIANTE == "B" else "pupille"
        epais = 0.02 if VARIANTE == "B" else (0.009 if FEMME else 0.014)
        at.boite(f"Sourcil{s}", c + Vector((0.035 * s, -0.093, 0.04)), (0.048, 0.018, epais), sourcil, T,
                 rot=rotation(y=(-8 if FEMME else -16) * s))
        at.tore(f"Anneau{s}", c + Vector(((larg + 0.008) * s, 0.0, -0.035)), 0.014, 0.004, "or", T,
                seg=8, seg2=3, rot=rotation(y=90))
    at.sphere("Arcade", c + Vector((0, -0.084, 0.032)), (0.07, 0.022, 0.016), PEAU, T, seg=8, anneaux=4,
              lisse=False)
    at.sphere("Nez", c + Vector((0, -0.099, -0.006)), (0.014 if FEMME else 0.017, 0.026, 0.03), PEAU, T,
              seg=6, anneaux=4, lisse=False, rot=rotation(x=-10))
    at.boite("Levres", c + Vector((0, -0.093, -0.052)), (0.04, 0.014, 0.014 if FEMME else 0.011), LEVRES, T)
    at.boite("Bouche", c + Vector((0, -0.1, -0.052)), (0.034, 0.004, 0.004), "pupille", T)

    if VARIANTE == "A":
        # longue barbe noire en pointe, deux tresses, moustache tombante, cheveux longs
        at.sphere("Barbe", c + Vector((0, -0.07, -0.1)), (0.075, 0.05, 0.075), POILS, T, seg=8, anneaux=6,
                  lisse=False)
        at.sphere("BarbePointe", c + Vector((0, -0.075, -0.17)), (0.05, 0.035, 0.07), POILS, T, seg=8, anneaux=5,
                  lisse=False)
        for s in (1, -1):
            p0 = c + Vector((0.022 * s, -0.09, -0.2))
            at.tube(f"Tresse{s}", p0, p0 + Vector((0.004 * s, -0.01, -0.09)), 0.012, 0.008, POILS, T, seg=5,
                    lisse=False)
            at.tore(f"PerleTresse{s}", p0 + Vector((0.004 * s, -0.01, -0.075)), 0.011, 0.005, "bandana", T,
                    seg=6, seg2=3)
            at.tube(f"Moustache{s}", c + Vector((0.0, -0.104, -0.035)), c + Vector((0.05 * s, -0.095, -0.07)),
                    0.011, 0.006, POILS, T, seg=5, lisse=False)
        at.sphere("Cheveux", c + Vector((0, 0.045, -0.06)), (0.1, 0.07, 0.15), POILS, T, seg=10, anneaux=6,
                  lisse=False)
    elif VARIANTE == "B":
        # grosse barbe blanche arrondie, moustache en guidon
        at.sphere("Barbe", c + Vector((0, -0.06, -0.095)), (0.088, 0.062, 0.088), POILS, T, seg=10, anneaux=6,
                  lisse=False)
        for s in (1, -1):
            at.sphere(f"Favori{s}", c + Vector((0.08 * s, -0.025, -0.035)), (0.022, 0.04, 0.06), POILS, T,
                      seg=6, anneaux=4, lisse=False)
            at.tube(f"Moustache{s}", c + Vector((0.0, -0.106, -0.036)), c + Vector((0.065 * s, -0.09, -0.022)),
                    0.014, 0.007, POILS, T, seg=5, lisse=False)
        at.sphere("Cheveux", c + Vector((0, 0.03, -0.02)), (0.098, 0.08, 0.1), POILS, T, seg=10, anneaux=6,
                  lisse=False, deformer=lambda v: Vector((v.x, max(v.y, -0.2), v.z)))
    else:
        # cheveux roux longs : calotte, mèche sur le côté, longue queue de cheval tressée dans le dos
        at.sphere("Cheveux", c + Vector((0, 0.008, 0.022)), (0.096, 0.106, 0.1), POILS, T, seg=12, anneaux=7,
                  lisse=False, deformer=lambda v: Vector((v.x, v.y, max(v.z, -0.15 - 0.85 * max(v.y, 0)))))
        at.sphere("Meche", c + Vector((-0.045, -0.085, 0.045)), (0.05, 0.022, 0.028), POILS, T, seg=6, anneaux=4,
                  lisse=False, rot=rotation(y=20))
        at.sphere("Dos", c + Vector((0, 0.06, -0.09)), (0.085, 0.05, 0.13), POILS, T, seg=8, anneaux=6,
                  lisse=False)
        for s in (1, -1):
            at.sphere(f"Longs{s}", c + Vector((0.075 * s, 0.01, -0.09)), (0.03, 0.045, 0.11), POILS, T, seg=6,
                      anneaux=5, lisse=False)
        for k in range(4):
            at.sphere(f"Queue{k}", c + Vector((0, 0.085, -0.22 - k * 0.07)), (0.035 - 0.004 * k, 0.03, 0.045),
                      POILS, T, seg=6, anneaux=4, lisse=False)


def chapeau(at):
    T = "Tete"
    c = TETE
    if VARIANTE == "B":
        # bicorne porté en travers, cocarde dorée
        z = c.z + 0.07
        # fin, posé en travers : le crâne dépasse un peu devant, c'est ce qui le rend marrant
        at.sphere("Bicorne", (0, 0.0, z), (0.22, 0.055, 0.14), "botte_noire", T, seg=14, anneaux=7, lisse=False,
                  deformer=lambda v: Vector((v.x, v.y, max(v.z, 0.0))))
        at.sphere("Galon", (0, 0.0, z - 0.004), (0.226, 0.06, 0.016), "or", T, seg=14, anneaux=4, lisse=False)
        at.sphere("Cocarde", (0.0, -0.058, z + 0.07), (0.024, 0.008, 0.024), "or", T, seg=8, anneaux=4,
                  lisse=False)
        return
    # tricorne : bord relevé en triangle, une pointe devant
    zb = c.z + 0.065
    couleur = "botte_noire" if VARIANTE == "A" else "cuir_fonce"

    def triangle(r, z, a):
        return r * (1 + 0.2 * math.cos(3 * (a + math.pi / 2)))

    at.sphere("Calotte", (0, 0.01, zb), (0.098, 0.106, 0.085), couleur, T, seg=12, anneaux=6, lisse=False,
              deformer=lambda v: Vector((v.x, v.y, max(v.z, 0.0))))
    at.tour("Bord", [(0.09, zb - 0.005), (0.17, zb), (0.172, zb + 0.07)], couleur, T, seg=18, centre=(0, 0.01, 0),
            rayon_fn=triangle, lisse=False)
    at.interieur(at.morceaux[-1], couleur, retrait=0.006)
    at.tour("Galon", [(0.172, zb + 0.068), (0.174, zb + 0.08)], "or" if VARIANTE == "A" else "cuir",
            T, seg=18, centre=(0, 0.01, 0), rayon_fn=triangle, fermer_haut=False, fermer_bas=False, lisse=False)
    # plume
    plume = "bandana" if VARIANTE == "A" else "blanc_sale"
    base = Vector((0.11, 0.06, zb + 0.06))
    at.sphere("Plume", base + Vector((0.03, 0.04, 0.06)), (0.022, 0.09, 0.03), plume, T, seg=6, anneaux=5,
              lisse=False, rot=rotation(x=35, z=-25))


# ---------------------------------------------------------------------------
def construire():
    pc.scene_vide()
    at = pc.Atelier()
    corps(at)
    bras(at)
    jambes(at)
    tete(at)
    if VARIANTE == "A":
        manteau(at)
        ceinture_cuir(at, z=HANCHE + 0.07)
        sabre(at)
    elif VARIANTE == "B":
        manteau(at)
        epaulettes(at)
        ceinture_cuir(at, z=HANCHE + 0.07)
        longue_vue(at)
    else:
        corset(at)
        ceinture_tissu(at)
        sabre(at)
    maillage = at.fusionner(NOM)
    squelette = pc.creer_squelette(f"{NOM}_Squelette", OS)
    squelette.name = f"{NOM}_Squelette"
    pc.attacher(maillage, squelette)
    return maillage, squelette


def animations(squelette):
    chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), "animations_capitaine.py")
    if os.path.exists(chemin):
        import animations_capitaine
        animations_capitaine.creer(squelette, pc, VARIANTE)


pc.lancer(NOM, construire, animations, cible_visage=(0, 0, 1.8))
