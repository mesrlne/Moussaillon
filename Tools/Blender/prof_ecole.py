"""
Prof d'école de Moussaillon : un vieux loup de mer bedonnant et bourru.
Jambe de bois, cache-œil, perroquet gris sur l'épaule, et une arête de
poisson en guise de baguette. Style "vrai pirate" : couleurs sourdes et usées.

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/prof_ecole.py -- [--apercus DOSSIER] [--planche DOSSIER] [--export]

  --apercus DOSSIER : images de contrôle (face, 3/4, profil, dos)
                      (+ --pose NomAnim --frame N pour une pose précise)
  --planche DOSSIER : une ligne d'images par animation
  --export          : écrit Assets/_Project/Art/Modeles/Personnages/ProfEcole.fbx
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perso_commun as pc  # noqa: E402
from perso_commun import Z  # noqa: E402

NOM = "ProfEcole"
SORTIE_FBX = os.path.join(pc.RACINE_PROJET, "Assets", "_Project", "Art", "Modeles",
                          "Personnages", f"{NOM}.fbx")


def rotation(x=0, y=0, z=0):
    return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix()


def lisser(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# Proportions (mètres). Le perso regarde vers -Y, sa gauche est +X.
# Environ 1,90 m chapeau compris, tête ~1/6,5 de la hauteur.
# ---------------------------------------------------------------------------
HANCHE = 0.86
GENOU = 0.47
TETE = Vector((0, 0, 1.63))            # centre du crâne
EPAULE = Vector((0.29, 0.0, 1.39))
COUDE = Vector((0.40, -0.02, 1.12))
POIGNET = Vector((0.44, -0.09, 0.89))
BOUT_MAIN = Vector((0.45, -0.11, 0.80))

PROFIL_CORPS = [(0.25, 0.80), (0.33, 0.88), (0.37, 0.98), (0.375, 1.08),
                (0.35, 1.19), (0.30, 1.29), (0.23, 1.38), (0.14, 1.45), (0.07, 1.48)]
ECRASE_Y = 0.88
Z_VENTRE = 1.0


def bosse_ventre(z):
    return math.exp(-((z - Z_VENTRE) / 0.17) ** 2)


def rayon_ventre(r, z, a, force=0.24):
    devant = max(0.0, -math.sin(a))  # 1 pile devant (a = -90°)
    return r * (1 + force * bosse_ventre(z) * devant ** 2)


def rayon_profil(z):
    for (r0, z0), (r1, z1) in zip(PROFIL_CORPS, PROFIL_CORPS[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return PROFIL_CORPS[0][0] if z < PROFIL_CORPS[0][1] else PROFIL_CORPS[-1][0]


def surface_avant(x, z, marge=0.0):
    """Point Y de la surface avant du corps en (x, z)."""
    r = rayon_profil(z)
    a = -math.pi / 2
    for _ in range(4):
        rr = rayon_ventre(r, z, a)
        a = -math.acos(max(-1.0, min(1.0, x / rr)))
    rr = rayon_ventre(r, z, a)
    return rr * math.sin(a) * ECRASE_Y - marge


def poids_corps(co):
    t = lisser((co.z - 0.92) / 0.38)
    devant = max(0.0, -co.y) / 0.42
    v = 0.85 * bosse_ventre(co.z) * lisser(devant)
    reste = 1 - v
    return {"Bassin": reste * (1 - t), "Torse": reste * t, "Ventre": v}


def poids_manteau(co):
    t = lisser((co.z - 0.92) / 0.38)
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
        (f"Cuisse.{cote}", (0.13 * s, 0.0, HANCHE), (0.14 * s, 0.0, GENOU), "Bassin"),
        (f"Jambe.{cote}", (0.14 * s, 0.0, GENOU), (0.14 * s, 0.0, 0.07), f"Cuisse.{cote}"),
    ]


OS = [
    ("Racine", (0, 0, 0), (0, 0, 0.15), None),
    ("Bassin", (0, 0, HANCHE), (0, 0, 1.0), "Racine"),
    ("Ventre", (0, -0.12, Z_VENTRE), (0, -0.40, Z_VENTRE), "Bassin"),
    ("Torse", (0, 0, 1.0), (0, 0, 1.46), "Bassin"),
    ("Tete", (0, 0, 1.47), (0, 0, 1.84), "Torse"),
    *os_bras("L"), *os_bras("R"),
    *os_jambe("L"), *os_jambe("R"),
]

# Le perroquet est modélisé autour d'un point de référence, puis posé sur l'épaule
REF_PERROQUET = Vector((0.27, 0.03, 1.12))
POSE_PERROQUET = Vector((0.24, 0.03, 1.425))
ECHELLE_PERROQUET = 1.2
MATRICE_PERROQUET = (Matrix.Translation(POSE_PERROQUET) @ Matrix.Scale(ECHELLE_PERROQUET, 4)
                     @ Matrix.Translation(-REF_PERROQUET))


def _p(x, y, z):
    return tuple(MATRICE_PERROQUET @ Vector((x, y, z)))


OS += [
    ("Perroquet", _p(0.27, 0.03, 1.12), _p(0.27, 0.03, 1.25), "Torse"),
    ("PerroquetTete", _p(0.27, 0.02, 1.25), _p(0.27, -0.01, 1.36), "Perroquet"),
]


# ---------------------------------------------------------------------------
# Corps
# ---------------------------------------------------------------------------
def corps(at):
    # Chemise de lin sale, tendue sur le ventre
    at.poids_fn = poids_corps
    at.tour("Chemise", PROFIL_CORPS, "lin", "Torse", seg=14, echelle_y=ECRASE_Y,
            rayon_fn=rayon_ventre)
    at.poids_fn = None
    # Col lacé
    for i, z in enumerate((1.33, 1.36)):
        at.boite(f"Lacet{i}", (0, surface_avant(0, z, 0.004), z), (0.07, 0.008, 0.008),
                 "cuir_fonce", "Torse", rot=rotation(y=12 if i else -12))

    # Large ceinture de cuir + boucle de laiton terni
    at.poids_fn = poids_corps
    at.tour("Ceinture", [(0.30, 0.82), (0.335, 0.90)], "cuir_fonce", "Bassin", seg=14,
            echelle_y=ECRASE_Y, rayon_fn=lambda r, z, a: rayon_ventre(r * 1.05, z, a))
    at.poids_fn = None
    yb = surface_avant(0, 0.86, 0.035)
    at.boite("Boucle", (0, yb, 0.86), (0.085, 0.018, 0.07), "laiton", "Bassin")
    at.boite("BoucleTrou", (0, yb - 0.008, 0.86), (0.05, 0.012, 0.038), "cuir_fonce", "Bassin")

    # Baudrier en cuir en travers du ventre (épaule droite -> hanche gauche)
    pts = []
    for i in range(9):
        t = i / 8
        x = -0.17 + 0.43 * t
        z = 1.39 - 0.50 * t
        pts.append(Vector((x, surface_avant(x, z, 0.014), z)))
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        os_n = "Torse" if (p0.z + p1.z) / 2 > 1.05 else "Ventre" if (p0.z + p1.z) / 2 > 0.93 else "Bassin"
        at.tube(f"Baudrier{i}", p0, p1, 0.035, 0.035, "cuir", os_n, seg=4, ecrase=0.25,
                lisse=False)
    pb = pts[2]
    at.boite("BoucleBaudrier", (pb.x, pb.y - 0.012, pb.z), (0.055, 0.012, 0.05), "laiton", "Torse",
             rot=rotation(y=-40))

    # Long manteau gris-bleu délavé, ouvert sur le ventre
    profil = [(0.43, 0.52), (0.42, 0.66), (0.41, 0.80), (0.42, 0.93), (0.43, 1.05),
              (0.40, 1.18), (0.34, 1.29), (0.26, 1.38), (0.16, 1.45)]

    def rayon_manteau(r, z, a):
        return rayon_ventre(r, z, a, force=0.12)

    debut, fin = math.radians(-58), math.radians(238)
    at.poids_fn = poids_manteau
    manteau = at.tour("Manteau", profil, "ardoise", "Torse", seg=16, echelle_y=ECRASE_Y,
                      angle_debut=debut, angle_fin=fin, rayon_fn=rayon_manteau)
    at.interieur(manteau, "ardoise_fonce", retrait=0.018)
    # Col du manteau relevé dans le dos
    at.tour("ColManteau", [(0.17, 1.43), (0.19, 1.51)], "ardoise_revers", "Torse", seg=12,
            echelle_y=0.95, angle_debut=math.radians(-20), angle_fin=math.radians(200),
            fermer_haut=False, fermer_bas=False)
    at.interieur(at.morceaux[-1], "ardoise_fonce", retrait=0.012)
    at.poids_fn = None

    # Revers sombres le long de l'ouverture + boutons de laiton
    for nom, a, s in (("BordG", debut, 1), ("BordD", fin, -1)):
        pts = []
        for (r, z) in profil:
            rr = rayon_manteau(r, z, a) + 0.004
            pts.append(Vector((rr * math.cos(a), rr * math.sin(a) * ECRASE_Y, z)))
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            os_n = "Torse" if (p0.z + p1.z) / 2 > 1.05 else "Bassin"
            at.tube(f"{nom}{i}", p0, p1, 0.022, 0.022, "ardoise_revers", os_n, seg=4,
                    lisse=False)
        if s == 1:
            for i, p in enumerate(pts[2:7]):
                d = Vector((p.x, p.y, 0)).normalized() * 0.03
                os_n = "Torse" if p.z > 1.05 else "Bassin"
                at.sphere(f"Bouton{i}", p + d + Vector((0.025, 0, 0)), (0.016, 0.016, 0.016),
                          "laiton", os_n, seg=6, anneaux=4, lisse=False)


def bras(at):
    d_av = (POIGNET - COUDE).normalized()
    objs = [
        at.sphere("Epaule.L", EPAULE + Vector((0.01, 0, 0)), (0.1, 0.1, 0.1), "ardoise",
                  "Bras.L", seg=8, anneaux=6),
        at.tube("Manche.L", EPAULE, COUDE, 0.092, 0.08, "ardoise", "Bras.L", seg=8),
        at.sphere("Coude.L", COUDE, (0.08, 0.08, 0.08), "ardoise", "AvantBras.L", seg=8, anneaux=6),
        at.tube("AvantManche.L", COUDE, POIGNET - d_av * 0.05, 0.08, 0.078, "ardoise",
                "AvantBras.L", seg=8),
        # Gros revers de manche retournés
        at.tube("Revers.L", POIGNET - d_av * 0.12, POIGNET + d_av * 0.01, 0.1, 0.105,
                "ardoise_revers", "AvantBras.L", seg=8),
        # Manchette de chemise qui dépasse
        at.tube("Manchette.L", POIGNET - d_av * 0.01, POIGNET + d_av * 0.03, 0.065, 0.07,
                "lin", "AvantBras.L", seg=7),
    ]
    d = (BOUT_MAIN - POIGNET).normalized()
    objs.append(at.sphere("Main.L", POIGNET + d * 0.07, (0.055, 0.045, 0.075), "peau_tannee",
                          "Main.L", seg=8, anneaux=6, lisse=False))
    objs.append(at.sphere("Pouce.L", POIGNET + d * 0.055 + Vector((-0.035, -0.04, 0.0)),
                          (0.02, 0.02, 0.035), "peau_tannee", "Main.L", seg=6, anneaux=4))
    for o in objs:
        at.miroir(o, o.name.replace(".L", ".R"), o.vertex_groups[0].name.replace(".L", ".R"))


def jambes(at):
    at.sphere("Bassin", (0, 0.01, HANCHE - 0.04), (0.27, 0.23, 0.12), "toile", "Bassin",
              seg=12, anneaux=6)
    for s, cote in ((1, "L"), (-1, "R")):
        at.tube(f"Cuisse.{cote}", (0.13 * s, 0, HANCHE), (0.14 * s, 0, GENOU - 0.02),
                0.12, 0.095, "toile", f"Cuisse.{cote}", seg=8)
    # Gauche : vraie jambe, grande botte à revers
    at.tube("Mollet.L", (0.14, 0, GENOU + 0.02), (0.14, 0, 0.3), 0.09, 0.08, "toile", "Jambe.L", seg=8)
    at.tube("Botte.L", (0.14, 0, 0.42), (0.14, 0, 0.0), 0.088, 0.085, "botte_noire", "Jambe.L", seg=8)
    at.tube("RevBotte.L", (0.14, 0, 0.5), (0.14, 0, 0.4), 0.11, 0.1, "cuir_fonce", "Jambe.L", seg=8)
    at.sphere("Pied.L", (0.14, -0.08, 0.045), (0.08, 0.14, 0.05), "botte_noire", "Jambe.L",
              seg=8, anneaux=6)
    at.boite("Talon.L", (0.14, 0.04, 0.02), (0.075, 0.06, 0.04), "cuir_fonce", "Jambe.L")
    # Droite : jambe de bois, pantalon noué au genou
    at.tube("FinPantalon.R", (-0.14, 0, GENOU + 0.04), (-0.14, 0, GENOU - 0.06), 0.1, 0.085,
            "toile", "Jambe.R", seg=8)
    at.tore("Corde.R", (-0.14, 0, GENOU - 0.05), 0.08, 0.014, "cuir_clair", "Jambe.R", seg=10, seg2=4)
    at.tube("Emboiture.R", (-0.14, 0, GENOU - 0.04), (-0.14, 0, GENOU - 0.14), 0.07, 0.055,
            "bois_use", "Jambe.R", seg=7, lisse=False)
    at.tube("JambeBois.R", (-0.14, 0, GENOU - 0.12), (-0.14, 0, 0.02), 0.05, 0.03, "bois_use",
            "Jambe.R", seg=7, lisse=False)
    at.tore("Cerclage.R", (-0.14, 0, 0.12), 0.036, 0.008, "botte_noire", "Jambe.R", seg=8, seg2=3)
    at.tube("Embout.R", (-0.14, 0, 0.035), (-0.14, 0, 0.0), 0.034, 0.036, "botte_noire",
            "Jambe.R", seg=7)


# ---------------------------------------------------------------------------
# Tête : visage bourru, sourcils lourds, grosse barbe poivre et sel
# ---------------------------------------------------------------------------
ECHELLE_TETE = 1.18
COU = Vector((0, -0.02, 1.47))


def tete(at):
    debut = len(at.morceaux)
    _tete(at)
    # tête un peu plus grosse que nature : plus lisible sur un écran de téléphone
    m = Matrix.Translation(COU) @ Matrix.Scale(ECHELLE_TETE, 4) @ Matrix.Translation(-COU)
    for o in at.morceaux[debut:]:
        o.data.transform(m)


def _tete(at):
    T = "Tete"
    c = TETE
    at.sphere("Crane", c, (0.13, 0.135, 0.155), "peau_tannee", T, seg=12, anneaux=8,
              deformer=lambda v: Vector((v.x * (1.08 if v.z < 0 else 1), v.y, v.z)))
    # --- Visage de vieux marin un peu toqué ---
    # Arcade lourde seulement côté cache-œil (l'autre côté est "étonné")
    at.sphere("Arcade", c + Vector((-0.045, -0.11, 0.05)), (0.06, 0.035, 0.028), "peau_tannee", T,
              seg=7, anneaux=4, lisse=False)
    for s in (1, -1):
        at.sphere(f"Oreille{s}", c + Vector((0.13 * s, 0.01, 0.0)), (0.02, 0.036, 0.05),
                  "peau_tannee", T, seg=6, anneaux=4, lisse=False)
    # Gros nez en patate
    at.sphere("Nez", c + Vector((0.004, -0.152, -0.005)), (0.042, 0.045, 0.04), "nez_tanne", T,
              seg=8, anneaux=6, lisse=False)
    # Joues rondes remontées par le sourire (la gauche plus haut : sourire en coin)
    at.sphere("JoueG", c + Vector((0.07, -0.11, -0.022)), (0.04, 0.03, 0.03), "nez_tanne", T,
              seg=7, anneaux=5, lisse=False)
    at.sphere("JoueD", c + Vector((-0.07, -0.11, -0.035)), (0.036, 0.028, 0.028), "nez_tanne", T,
              seg=7, anneaux=5, lisse=False)
    # Gros œil exorbité, petite pupille qui regarde de travers
    at.sphere("Oeil", c + Vector((0.05, -0.118, 0.03)), (0.036, 0.022, 0.036), "blanc_sale", T,
              seg=10, anneaux=7)
    at.sphere("Pupille", c + Vector((0.06, -0.139, 0.039)), (0.009, 0.005, 0.01), "pupille", T,
              seg=6, anneaux=4)
    # Cache-œil en cuir + lanière
    at.sphere("CacheOeil", c + Vector((-0.048, -0.124, 0.03)), (0.036, 0.012, 0.03),
              "botte_noire", T, seg=7, anneaux=4, rot=rotation(z=-20), lisse=False)
    at.tore("Laniere", c + Vector((0, 0, 0.05)), 0.138, 0.005, "botte_noire", T, seg=16, seg2=3,
            rot=rotation(y=-14, x=-8))
    # Sourcils : le gauche arqué très haut, le droit froncé sur le cache
    at.boite("SourcilG1", c + Vector((0.032, -0.128, 0.083)), (0.042, 0.03, 0.022), "gris_fonce", T,
             rot=rotation(y=-28))
    at.boite("SourcilG2", c + Vector((0.07, -0.118, 0.092)), (0.04, 0.03, 0.022), "gris_fonce", T,
             rot=rotation(y=14))
    at.boite("SourcilD", c + Vector((-0.05, -0.134, 0.062)), (0.072, 0.03, 0.024), "gris_fonce", T,
             rot=rotation(y=18))
    # Grosse barbe poivre et sel, en pointe
    at.sphere("Barbe", c + Vector((0, -0.055, -0.1)), (0.142, 0.105, 0.125), "gris_poivre", T,
              seg=10, anneaux=7, lisse=False,
              deformer=lambda v: Vector((v.x * (1 - 0.45 * max(0, -v.z)), v.y,
                                         v.z * (1.45 if v.z < 0 else 1))))
    for s in (1, -1):
        at.sphere(f"Favori{s}", c + Vector((0.112 * s, -0.02, -0.03)), (0.03, 0.06, 0.07),
                  "gris_poivre", T, seg=6, anneaux=4, lisse=False)
    # Grand sourire de travers, dents en moins et une dent en or
    at.sphere("Bouche", c + Vector((0.012, -0.16, -0.08)), (0.058, 0.022, 0.026), "pupille", T,
              seg=10, anneaux=5, rot=rotation(y=-10), lisse=False,
              deformer=lambda v: Vector((v.x, v.y, v.z * (0.45 if v.z > 0 else 1))))
    at.sphere("Langue", c + Vector((0.02, -0.168, -0.093)), (0.026, 0.012, 0.01), "nez_tanne", T,
              seg=6, anneaux=4, lisse=False)
    for i, x in enumerate((-0.03, -0.012, 0.006, 0.024, 0.042)):
        if i == 1:
            continue  # dent manquante
        z = -0.072 + 0.176 * (x - 0.012)
        at.boite(f"Dent{i}", c + Vector((x, -0.177, z)), (0.014, 0.008, 0.016),
                 "laiton" if i == 3 else "blanc_sale", T, rot=rotation(y=-10))
    # Moustache retroussée en guidon, bouts enroulés
    for s in (1, -1):
        at.sphere(f"Moustache{s}", c + Vector((0.05 * s, -0.158, -0.045)), (0.055, 0.022, 0.02),
                  "gris_fonce", T, seg=7, anneaux=4, rot=rotation(y=-25 * s), lisse=False)
        at.sphere(f"Boucle{s}", c + Vector((0.1 * s, -0.146, -0.016)), (0.016, 0.016, 0.018),
                  "gris_fonce", T, seg=6, anneaux=4, lisse=False)
    # Cheveux gris noués en petite queue derrière
    at.sphere("Cheveux", c + Vector((0, 0.07, 0.035)), (0.125, 0.075, 0.085), "gris_poivre", T,
              seg=8, anneaux=5, lisse=False)
    at.tube("Queue", c + Vector((0, 0.12, 0.0)), c + Vector((0, 0.17, -0.13)), 0.028, 0.012,
            "gris_poivre", T, seg=5, lisse=False)
    at.tore("Noeud", c + Vector((0, 0.13, -0.025)), 0.022, 0.007, "cuir_fonce", T, seg=8, seg2=3,
            rot=rotation(x=70))
    # Petit anneau de laiton à l'oreille gauche
    at.tore("Anneau", c + Vector((0.138, 0.0, -0.05)), 0.018, 0.005, "laiton", T, seg=8, seg2=3,
            rot=rotation(y=90))
    chapeau(at)


def chapeau(at):
    """Vieux tricorne de cuir, bord usé, repoussé en arrière sur le crâne."""
    debut = len(at.morceaux)
    _chapeau(at)
    m = (Matrix.Translation(TETE + Vector((0, 0.015, -0.022))) @ Matrix.Rotation(math.radians(-11), 4, "X")
         @ Matrix.Translation(-TETE))
    for o in at.morceaux[debut:]:
        o.data.transform(m)


def _chapeau(at):
    T = "Tete"
    z0 = TETE.z + 0.105
    k = 0.78
    at.tour("Calotte", [(0.175 * k, z0 - 0.01), (0.18 * k, z0 + 0.07), (0.155 * k, z0 + 0.125),
                        (0.0, z0 + 0.15)], "cuir_fonce", T, seg=12, lisse=False)
    seg = 30
    face = -math.pi / 2

    def anneaux_bord(dz=0.0, extra=0.0):
        rings = []
        for (kk, (ri, zi)) in enumerate([(0.17 * k, z0), (0.235 * k, z0 + 0.005), (None, None)]):
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                cc = max(0.0, math.cos(3 * (a - face)))
                if ri is None:
                    r = (0.27 + 0.06 * cc ** 3) * k + extra
                    z = z0 + 0.09 * (1 - cc) ** 1.5 + 0.012 + dz
                else:
                    r = ri + (extra if kk else 0)
                    z = zi + (dz if kk else 0)
                ring.append(Vector((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)
        return rings

    def nappe(nom, rings, couleur):
        bm = bmesh.new()
        vs = [[bm.verts.new(p) for p in ring] for ring in rings]
        for r0, r1 in zip(vs, vs[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return at._objet(nom, bm, couleur, T, lisse=False)

    bord = nappe("Bord", anneaux_bord(), "cuir_fonce")
    at.interieur(bord, "cuir_fonce", retrait=0.01)
    galon = nappe("Galon", [anneaux_bord()[2], anneaux_bord(dz=0.012, extra=0.003)[2]], "cuir")
    at.interieur(galon, "cuir", retrait=0.008)
    # Bandeau de cuir clair autour de la calotte
    at.tour("Bandeau", [(0.177 * k + 0.002, z0 + 0.005), (0.179 * k + 0.002, z0 + 0.03)], "cuir",
            T, seg=12, fermer_haut=False, fermer_bas=False, lisse=False)


# ---------------------------------------------------------------------------
# Perroquet gris du Gabon (gris, queue rouille)
# ---------------------------------------------------------------------------
def perroquet(at):
    P, PT = "Perroquet", "PerroquetTete"
    x = 0.27
    debut = len(at.morceaux)
    # Ara rouge, ailes bleues à bande jaune : la touche de couleur du perso
    at.sphere("PCorps", (x, 0.03, 1.2), (0.055, 0.06, 0.085), "perroquet_rouge", P,
              seg=8, anneaux=6, rot=rotation(x=-12), lisse=False)
    for s in (1, -1):
        at.sphere(f"PAile{s}", (x + 0.05 * s, 0.045, 1.19), (0.018, 0.055, 0.08),
                  "perroquet_bleu", P, seg=6, anneaux=5, rot=rotation(x=-25), lisse=False)
        at.sphere(f"PAileJ{s}", (x + 0.055 * s, 0.025, 1.215), (0.016, 0.03, 0.035),
                  "perroquet_jaune", P, seg=6, anneaux=4, lisse=False)
        at.sphere(f"PPatte{s}", (x + 0.022 * s, 0.01, 1.125), (0.014, 0.022, 0.012),
                  "pupille", P, seg=5, anneaux=3)
    at.tube("PQueue", (x, 0.07, 1.15), (x, 0.17, 0.97), 0.035, 0.012, "perroquet_bleu", P,
            seg=5, ecrase=0.35, lisse=False)
    at.tube("PQueue2", (x, 0.07, 1.15), (x, 0.13, 1.0), 0.03, 0.01, "perroquet_rouge", P,
            seg=5, ecrase=0.4, lisse=False)
    at.sphere("PTete", (x, 0.0, 1.31), (0.05, 0.052, 0.055), "perroquet_rouge", PT,
              seg=8, anneaux=6, lisse=False)
    at.sphere("PJoues", (x, -0.03, 1.305), (0.047, 0.03, 0.035), "blanc_sale", PT,
              seg=8, anneaux=5, lisse=False)
    at.tube("PBec", (x, -0.045, 1.315), (x, -0.095, 1.275), 0.028, 0.006, "bec", PT, seg=6,
            lisse=False)
    at.sphere("PBecBas", (x, -0.055, 1.29), (0.018, 0.02, 0.012), "pupille", PT, seg=5, anneaux=3)
    for s in (1, -1):
        at.sphere(f"POeil{s}", (x + 0.035 * s, -0.035, 1.325), (0.012, 0.012, 0.014), "pupille", PT,
                  seg=6, anneaux=4)
    at.cone("PHouppe", (x, 0.01, 1.355), (x, 0.04, 1.4), 0.018, "perroquet_jaune", PT, seg=5)
    for o in at.morceaux[debut:]:
        o.data.transform(MATRICE_PERROQUET)


# ---------------------------------------------------------------------------
# Arête de poisson tenue dans la main droite comme une baguette de prof
# ---------------------------------------------------------------------------
def arete_poisson(at):
    M = "Main.R"
    main = Vector((-BOUT_MAIN.x - 0.002, BOUT_MAIN.y - 0.005, BOUT_MAIN.z + 0.015))
    d = Vector((-0.02, -0.42, 0.16)).normalized()
    queue = main + d * 0.03
    tete = main + d * 0.55
    at.tube("Arete", queue - d * 0.05, tete, 0.014, 0.014, "os_sale", M, seg=5, lisse=False)
    haut = (Z - d * Z.dot(d)).normalized()
    cote = d.cross(haut)
    for i in range(5):
        p = queue + d * (0.14 + 0.075 * i)
        L = 0.1 - 0.012 * abs(i - 2)
        for s in (1, -1):
            bout = p + (haut * s * 0.95 - d * 0.35).normalized() * L
            at.tube(f"Cote{i}{s}", p, bout, 0.009, 0.005, "os_sale", M, seg=4, lisse=False)
    for s in (1, -1):
        at.cone(f"Nageoire{s}", queue - d * 0.03, queue - d * 0.13 + haut * s * 0.08, 0.028,
                "os_sale", M, seg=4)
    rot_tete = d.to_track_quat("-Y", "Z").to_matrix()
    at.sphere("TetePoisson", tete + d * 0.06, (0.045, 0.085, 0.06), "os_sale", M, seg=7,
              anneaux=5, rot=rot_tete, lisse=False)
    for s in (1, -1):
        at.sphere(f"OeilPoisson{s}", tete + d * 0.08 + haut * 0.018 + cote * 0.043 * s,
                  (0.014, 0.014, 0.014), "pupille", M, seg=5, anneaux=3)


# ---------------------------------------------------------------------------
def construire():
    pc.scene_vide()
    at = pc.Atelier()
    corps(at)
    bras(at)
    jambes(at)
    tete(at)
    perroquet(at)
    arete_poisson(at)
    maillage = at.fusionner(NOM)
    squelette = pc.creer_squelette(f"{NOM}_Squelette", OS)
    squelette.name = f"{NOM}_Squelette"
    pc.attacher(maillage, squelette)
    return maillage, squelette


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    maillage, squelette = construire()
    nb_tris = sum(len(p.vertices) - 2 for p in maillage.data.polygons)
    print(f"[{NOM}] triangles : {nb_tris}")
    import animations_prof
    animations_prof.creer(squelette, pc)
    if "--apercus" in args:
        dossier = args[args.index("--apercus") + 1]
        os.makedirs(dossier, exist_ok=True)
        pose = args[args.index("--pose") + 1] if "--pose" in args else None
        frame = int(args[args.index("--frame") + 1]) if "--frame" in args else 0
        for p in pc.rendre_apercus(dossier, NOM, squelette=squelette, action=pose, frame=frame):
            print("apercu:", p)
        # gros plan sur le visage
        for p in pc.rendre_apercus(dossier, NOM + "_visage", cible=(0, 0, 1.68), distance=1.3,
                                   vues={"face": -90, "trois_quarts": -62}, squelette=squelette,
                                   action=pose, frame=frame):
            print("apercu:", p)
    if "--planche" in args:
        dossier = args[args.index("--planche") + 1]
        os.makedirs(dossier, exist_ok=True)
        print("planche:", pc.rendre_planche(dossier, NOM, squelette))
    if "--export" in args:
        pc.exporter_fbx(SORTIE_FBX, [maillage, squelette])
        print("export:", SORTIE_FBX)
    if "--blend" in args:
        bpy.ops.wm.save_as_mainfile(filepath=args[args.index("--blend") + 1])


main()
