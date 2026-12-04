"""
Scène de fin (pour le diapo) : chaque perso du jeu figé en train de faire « au revoir » de la main.

Pour chaque perso : on construit le modèle avec son propre script, on le pose, puis on « cuit »
la pose dans le maillage (plus de squelette). On obtient un simple modèle de décor à poser
dans la scène Unity, sans Animator ni mode Play.

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/poses_fin.py -- PERSO DOSSIER_SORTIE
  PERSO : ProfEcole | GardeCamp | MoussaillonRouge | MoussaillonBleu | Coach | Capitaine | Pirate
"""
import math
import os
import re
import sys

import bpy

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

# (script, variables d'environnement, main qui salue, inclinaison de la tête vers le côté du coucou)
PERSOS = {
    "ProfEcole": ("prof_ecole.py", {}, "R"),                 # agite son arête de poisson
    "GardeCamp": ("garde_camp.py", {}, "L"),                 # le mousquet reste dans la main droite
    "MoussaillonRouge": ("moussaillon.py", {}, "R"),
    "MoussaillonBleu": ("moussaillon.py", {}, "L"),
    "Coach": ("coach.py", {}, "R"),
    "Capitaine": ("capitaine.py", {"VARIANTE_CAPITAINE": "B"}, "R"),   # coucou du crochet
    "Pirate": ("capitaine.py", {"VARIANTE_CAPITAINE": "C"}, "R"),
}

BLEU = (0.1, 0.25, 0.6, 1.0)


def charger(script, env):
    """Exécute le script du perso sans son point d'entrée et renvoie son espace de noms."""
    os.environ.update(env)
    chemin = os.path.join(ICI, script)
    src = open(chemin, encoding="utf-8").read()
    src = re.sub(r"^pc\.lancer\(.*$", "", src, flags=re.M)        # scripts des persos récents
    src = re.sub(r"^main\(\)\s*$", "", src, flags=re.M)           # prof_ecole a son propre main()
    g = {"__file__": chemin, "__name__": "pose_fin"}
    exec(compile(src, script, "exec"), g)
    return g


def poser(pc, sq, cote):
    X, Y, Z = pc.X, pc.Y, pc.Z
    s = 1 if cote == "R" else -1                 # (Y, +a) lève le bras droit, (Y, -a) le gauche
    autre = "L" if cote == "R" else "R"
    poses = {
        f"Bras.{cote}": [(Y, 128 * s), (X, -14)],
        f"AvantBras.{cote}": [(Y, 42 * s)],
        f"Main.{cote}": [(Y, 8 * s)],
        f"Bras.{autre}": [(Y, 6 * s), (X, -4)],
        f"AvantBras.{autre}": [(X, -14)],
        "Tete": [(Y, -9 * s), (X, -4)],           # tête penchée vers le bras levé, menton un peu relevé
        "Torse": [(Y, -4 * s)],
    }
    for pb in sq.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
    for os_nom, rots in poses.items():
        if os_nom in sq.pose.bones:
            sq.pose.bones[os_nom].rotation_quaternion = pc._rot_locale(sq, os_nom, rots)
    bpy.context.view_layer.update()


def cuire(maillage, squelette):
    """Applique la pose au maillage puis supprime le squelette."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = maillage
    maillage.select_set(True)
    for mod in list(maillage.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    mw = maillage.matrix_world.copy()
    maillage.parent = None
    maillage.matrix_world = mw
    maillage.vertex_groups.clear()
    bpy.data.objects.remove(squelette, do_unlink=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    perso, dossier = args[0], args[1]
    script, env, cote = PERSOS[perso]
    g = charger(script, env)
    pc = g["pc"]
    maillage, squelette = g["construire"]()
    poser(pc, squelette, cote)
    cuire(maillage, squelette)
    nom = f"Fin_{perso}"
    maillage.name = maillage.data.name = nom
    if perso == "MoussaillonBleu":
        for i, mat in enumerate(maillage.data.materials):
            if mat and mat.name.startswith("MoussaillonTissu"):
                maillage.data.materials[i] = pc.materiau_uni("MoussaillonTissuBleu", BLEU)
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, f"{nom}.fbx")
    pc.exporter_fbx(chemin, [maillage])
    print("export:", chemin)


main()
