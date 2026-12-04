"""
Parchemin roulé, noué par une ficelle (objet de quête).

Le papier est une vraie feuille enroulée en spirale : on voit les couches aux
deux bouts, les tours intérieurs dépassent un peu d'un côté, et le bord de la
feuille forme une levre le long du rouleau. Ficelle : deux tours, un nœud,
deux boucles et deux brins qui pendent.

Couché sur le sol, axe du rouleau = X (gauche/droite dans Unity).

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/parchemin.py -- [--apercus DOSSIER] [--export]
"""
import math
import os
import sys

import bmesh
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perso_commun as pc  # noqa: E402

NOM = "Parchemin"
SORTIE_FBX = os.path.join(pc.RACINE_PROJET, "Assets", "_Project", "Art", "Modeles", "Decor", f"{NOM}.fbx")

LONGUEUR = 0.34
RAYON = 0.04            # rayon extérieur du rouleau
RAYON_COEUR = 0.015     # trou au centre
EPAISSEUR = 0.003       # épaisseur exagérée pour qu'on voie les couches
PAS = 0.0042             # écart entre deux tours : enroulé serré
TOURS = (RAYON - EPAISSEUR / 2 - RAYON_COEUR) / PAS
PAR_TOUR = 12

PAPIER = pc._degrade(3, 0, 0.20, 0.60)      # crème dessus, bruni dessous
TRANCHE = pc._degrade(3, 0, 0.60, 0.90)     # bords brûlés / jaunis
FICELLE = pc._case(8, 4)
FICELLE_FONCE = pc._case(6, 4)


def spirale():
    """Points (a, rayon, t) de la feuille, du cœur vers l'extérieur, puis la levre."""
    n = int(TOURS * PAR_TOUR)
    amax = TOURS * 2 * math.pi
    pts = []
    for i in range(n + 1):
        t = i / n
        a = amax * t
        r = RAYON_COEUR + (RAYON - EPAISSEUR / 2 - RAYON_COEUR) * t
        r += max(0.0, (t - 0.985) / 0.015) ** 2 * 0.002     # le bord de la feuille se décolle un peu
        pts.append((a, r, t))
    return pts


def construire():
    pc.scene_vide()
    at = pc.Atelier()
    cz = RAYON                                   # posé sur le sol

    pts = spirale()

    def bouts(t):
        # les tours intérieurs dépassent à gauche, un peu moins à droite
        g = -LONGUEUR / 2 - 0.012 * (1 - t) ** 1.4
        d = LONGUEUR / 2 + 0.004 * (1 - t) ** 2
        return g, d

    def yz(a, r):
        # angle 0 = en bas ; la spirale tourne pour que la levre finisse devant, un peu au-dessus du sol
        a = a + math.radians(70) - TOURS * 2 * math.pi
        return (-math.sin(a) * r, cz - math.cos(a) * r)

    # contours extérieur / intérieur de la feuille dans le plan (Y, Z)
    ext, inte, ts = [], [], []
    for a, r, t in pts:
        ext.append(yz(a, r + EPAISSEUR / 2))
        inte.append(yz(a, r - EPAISSEUR / 2))
        ts.append(t)

    bm_face = bmesh.new()      # dessus et dessous de la feuille
    bm_tranche = bmesh.new()   # les deux bouts du rouleau (on y voit la spirale)
    n = len(ext)

    def sommets(bm):
        vs = {}
        for i in range(n):
            g, d = bouts(ts[i])
            for cote, x in (("g", g), ("d", d)):
                vs[("e", cote, i)] = bm.verts.new((x, ext[i][0], ext[i][1]))
                vs[("i", cote, i)] = bm.verts.new((x, inte[i][0], inte[i][1]))
        return vs

    vf = sommets(bm_face)
    for i in range(n - 1):
        j = i + 1
        bm_face.faces.new((vf["e", "g", i], vf["e", "g", j], vf["e", "d", j], vf["e", "d", i]))
        bm_face.faces.new((vf["i", "g", i], vf["i", "d", i], vf["i", "d", j], vf["i", "g", j]))
    for i in (0, n - 1):        # bords de la feuille (au cœur et au bout de la levre)
        bm_face.faces.new((vf["e", "g", i], vf["e", "d", i], vf["i", "d", i], vf["i", "g", i]))

    vt = sommets(bm_tranche)
    for i in range(n - 1):
        j = i + 1
        bm_tranche.faces.new((vt["e", "g", i], vt["i", "g", i], vt["i", "g", j], vt["e", "g", j]))
        bm_tranche.faces.new((vt["e", "d", i], vt["e", "d", j], vt["i", "d", j], vt["i", "d", i]))
    for bm in (bm_face, bm_tranche):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    at._objet("Feuille", bm_face, PAPIER, "Racine", lisse=False)
    at._objet("Tranches", bm_tranche, TRANCHE, "Racine", lisse=False)

    # --- ficelle -------------------------------------------------------------
    rot_x = Euler((0, math.radians(90), 0)).to_matrix()          # tore autour de l'axe X
    for k, x in enumerate((-0.006, 0.005)):
        at.tore(f"Tour{k}", (x, 0, cz), RAYON + 0.003, 0.0036, FICELLE, "Racine", seg=14, seg2=4, rot=rot_x)
    haut = 2 * RAYON + 0.004
    at.sphere("Noeud", (0, -0.004, haut), (0.010, 0.009, 0.0075), FICELLE_FONCE, "Racine", seg=7, anneaux=4,
              lisse=False)
    # deux boucles, un peu couchées, de part et d'autre du nœud
    for s, ang in ((1, 28), (-1, -24)):
        rot = Euler((math.radians(70), 0, math.radians(ang))).to_matrix()
        at.tore(f"Boucle{s}", (s * 0.021, -0.008, haut + 0.004), 0.016, 0.0032, FICELLE, "Racine",
                seg=10, seg2=4, rot=rot, echelle_y=0.5)
    # deux brins qui pendent sur le devant du rouleau
    for s, (dx, lg) in ((1, (0.016, 1.0)), (-1, (-0.01, 0.8))):
        p0 = Vector((0.0, -0.01, haut - 0.002))
        p1 = Vector((dx * 0.6, -RAYON * 0.75, cz + RAYON * 0.7))
        p2 = Vector((dx, -RAYON - 0.004, cz + RAYON * (0.05 - 0.25 * lg)))
        at.tube(f"Brin{s}a", p0, p1, 0.0034, 0.0032, FICELLE, "Racine", seg=5)
        at.tube(f"Brin{s}b", p1, p2, 0.0032, 0.0026, FICELLE, "Racine", seg=5)
        # bout effiloché
        at.cone(f"Brin{s}c", p2, p2 + (p2 - p1).normalized() * 0.008, 0.0032, FICELLE, "Racine", seg=5)
    return at.fusionner(NOM)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    maillage = construire()
    print(f"[{NOM}] triangles : {sum(len(p.vertices) - 2 for p in maillage.data.polygons)}")
    if "--apercus" in args:
        dossier = args[args.index("--apercus") + 1]
        os.makedirs(dossier, exist_ok=True)
        for p in pc.rendre_apercus(dossier, NOM, cible=(0, 0, 0.03), distance=0.62,
                                   vues={"trois_quarts": -60, "face": -90, "bout": 180, "dessus": -120}):
            print("apercu:", p)
    if "--export" in args:
        pc.exporter_fbx(SORTIE_FBX, [maillage])
        print("export:", SORTIE_FBX)


main()
