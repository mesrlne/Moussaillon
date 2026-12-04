"""
Panneau en bois (décor) : une planche faite de 3 lattes clouées sur deux
traverses, posée sur un poteau. Style des props de la map : bois épais,
arêtes biseautées, rainures sombres entre les lattes.
La face avant (vers +Z dans Unity) est plate : on peut y poser un TextMeshPro.

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/panneau.py -- [--apercus DOSSIER] [--export]
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perso_commun as pc  # noqa: E402

NOM = "Panneau"
SORTIE_FBX = os.path.join(pc.RACINE_PROJET, "Assets", "_Project", "Art", "Modeles", "Decor", f"{NOM}.fbx")

LARGEUR = 1.1
HAUTEUR_LATTE = 0.19
JOINT = 0.014
EPAISSEUR = 0.055
BAS_PLANCHE = 0.95
POTEAU = 0.1

# Bois : lattes de teintes légèrement différentes, rainures et traverses plus sombres
BOIS_LATTES = [pc._case(5, 1), pc._case(6, 1), pc._case(4, 1)]
BOIS_POTEAU = pc._degrade(0, 1, 0.15, 0.9)
BOIS_SOMBRE = pc._case(2, 4)
CLOU = "gris_fonce"


def boite_biseau(at, nom, centre, taille, couleur, biseau=0.01, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * taille[0], v.co.y * taille[1], v.co.z * taille[2]))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=biseau, segments=1, affect="EDGES")
    m = Euler(tuple(math.radians(a) for a in rot)).to_matrix()
    for v in bm.verts:
        v.co = m @ v.co + Vector(centre)
    return at._objet(nom, bm, couleur, "Racine", lisse=False)


def construire():
    pc.scene_vide()
    random.seed(7)  # petites irrégularités, toujours les mêmes
    at = pc.Atelier()

    # Poteau, enfoncé dans le sol et qui monte derrière la planche
    boite_biseau(at, "Poteau", (0, 0.045, 0.62), (POTEAU, POTEAU, 1.24), BOIS_POTEAU, biseau=0.012)

    # Deux traverses verticales derrière les lattes
    haut_planche = BAS_PLANCHE + 3 * HAUTEUR_LATTE + 2 * JOINT
    hauteur_totale = haut_planche - BAS_PLANCHE
    for i, x in enumerate((-0.36, 0.36)):
        boite_biseau(at, f"Traverse{i}", (x, 0.04, BAS_PLANCHE + hauteur_totale / 2),
                     (0.08, 0.03, hauteur_totale - 0.02), BOIS_SOMBRE, biseau=0.008)

    # Fond sombre derrière les joints (on le voit dans les rainures)
    boite_biseau(at, "Fond", (0, 0.012, BAS_PLANCHE + hauteur_totale / 2),
                 (LARGEUR - 0.06, 0.012, hauteur_totale - 0.03), BOIS_SOMBRE, biseau=0.004)

    # Trois lattes, un peu de travers comme si elles étaient clouées à la main
    for i in range(3):
        z = BAS_PLANCHE + HAUTEUR_LATTE / 2 + i * (HAUTEUR_LATTE + JOINT)
        dx = random.uniform(-0.02, 0.02)
        rot_y = random.uniform(-1.2, 1.2)
        boite_biseau(at, f"Latte{i}", (dx, -0.005, z), (LARGEUR + random.uniform(-0.03, 0.03),
                     EPAISSEUR, HAUTEUR_LATTE), BOIS_LATTES[i], biseau=0.012, rot=(0, rot_y, 0))
        # Clous sur les traverses
        for x in (-0.36, 0.36):
            at.sphere(f"Clou{i}{x}", (x + dx, -0.005 - EPAISSEUR / 2 - 0.002, z + 0.05),
                      (0.011, 0.006, 0.011), CLOU, "Racine", seg=6, anneaux=3, lisse=False)
    return at.fusionner(NOM)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    maillage = construire()
    print(f"[{NOM}] triangles : {sum(len(p.vertices) - 2 for p in maillage.data.polygons)}")
    if "--apercus" in args:
        dossier = args[args.index("--apercus") + 1]
        os.makedirs(dossier, exist_ok=True)
        for p in pc.rendre_apercus(dossier, NOM, cible=(0, 0, 0.9), distance=3.4,
                                   vues={"face": -90, "trois_quarts": -50, "dos": 120}):
            print("apercu:", p)
    if "--export" in args:
        pc.exporter_fbx(SORTIE_FBX, [maillage])
        print("export:", SORTIE_FBX)


main()
