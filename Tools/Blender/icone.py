"""
Icône de l'app (1024 x 1024, opaque, coins carrés : iOS les arrondit lui-même).

Rendu des vrais modèles du jeu, sur un fond dégradé bleu lagon :
  solo : le moussaillon en gros plan, grand sourire et dent en or
  duo  : les deux moussaillons épaule contre épaule (ceinture rouge / ceinture bleue)

Lancer (depuis la racine du projet) :
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
      --python Tools/Blender/icone.py -- solo|duo FICHIER.png
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)

# Construit le moussaillon sans lancer son export (on exécute le script sans sa dernière ligne)
_src = open(os.path.join(ICI, "moussaillon.py"), encoding="utf-8").read()
_src = _src.replace("pc.lancer(NOM, construire, animations, cible_visage=(0, 0, 1.63))", "")
_g = {"__file__": os.path.join(ICI, "moussaillon.py"), "__name__": "moussaillon_icone"}
exec(compile(_src, "moussaillon.py", "exec"), _g)
_g["tatouage"] = lambda at: None     # pas de tatouage sur l'icône (illisible en petit)
pc = _g["pc"]
X, Y, Z = pc.X, pc.Y, pc.Z

ROUGE = (0.55, 0.12, 0.08, 1.0)
BLEU = (0.1, 0.25, 0.6, 1.0)


def poser(sq, poses):
    sq.animation_data_create()
    sq.animation_data.action = None
    for pb in sq.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    for os_nom, rots in poses.items():
        sq.pose.bones[os_nom].rotation_quaternion = pc._rot_locale(sq, os_nom, rots)
    bpy.context.view_layer.update()


def copier(maillage, squelette, couleur_tissu):
    """Deuxième moussaillon : copie du maillage et du squelette, ceinture d'une autre couleur."""
    sq2 = squelette.copy()
    bpy.context.scene.collection.objects.link(sq2)
    m2 = maillage.copy()
    m2.data = maillage.data.copy()
    bpy.context.scene.collection.objects.link(m2)
    m2.parent = sq2
    m2.modifiers["Squelette"].object = sq2
    for i, mat in enumerate(m2.data.materials):
        if mat and mat.name.startswith("MoussaillonTissu"):
            m2.data.materials[i] = pc.materiau_uni("MoussaillonTissuBleu", couleur_tissu)
    return m2, sq2


def fond(camera, couleur_centre, couleur_bord, distance=6.0):
    """Grand plan derrière les persos, face à la caméra, dégradé radial."""
    bpy.ops.mesh.primitive_plane_add(size=1)
    plan = bpy.context.active_object
    d = (camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))).normalized()
    plan.location = camera.location + d * distance
    plan.rotation_euler = camera.rotation_euler
    plan.scale = (distance * 1.2, distance * 1.2, 1)
    mat = bpy.data.materials.new("Fond")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    coords = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    # seul le centre du plan est visible : dégradé resserré, centré un peu au-dessus du milieu
    mapping.inputs["Scale"].default_value = (2.6, 2.6, 1)
    mapping.inputs["Location"].default_value = (-0.5 * 2.6, -0.55 * 2.6, 0)
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    rampe = nt.nodes.new("ShaderNodeValToRGB")
    rampe.color_ramp.elements[0].color = couleur_bord
    rampe.color_ramp.elements[1].color = couleur_centre
    rampe.color_ramp.elements[1].position = 0.75
    emis = nt.nodes.new("ShaderNodeEmission")
    sortie = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(coords.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(grad.outputs["Fac"], rampe.inputs["Fac"])
    nt.links.new(rampe.outputs["Color"], emis.inputs["Color"])
    nt.links.new(emis.outputs["Emission"], sortie.inputs["Surface"])
    plan.data.materials.append(mat)
    plan.visible_shadow = False
    return plan


def lumieres():
    sc = bpy.context.scene
    monde = bpy.data.worlds.new("Ciel")
    monde.use_nodes = True
    monde.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.7, 0.85, 1)
    monde.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    sc.world = monde
    for nom, energie, rot, coul in (("Soleil", 3.6, (50, 8, -40), (1.0, 0.95, 0.85)),
                                    ("Contre", 2.5, (60, 0, 150), (0.75, 0.9, 1.0))):
        l = bpy.data.lights.new(nom, "SUN")
        l.energy = energie
        l.color = coul
        o = bpy.data.objects.new(nom, l)
        o.rotation_euler = tuple(math.radians(a) for a in rot)
        sc.collection.objects.link(o)


def camera(position, cible, focale):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = focale
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = Vector(position)
    cam.rotation_euler = (Vector(cible) - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    bpy.context.view_layer.update()
    return cam


# --- accessoires pirates (seulement pour l'icône) ---------------------------
TETE = _g["TETE"]
COU = _g["COU"]
ECHELLE_TETE = _g["ECHELLE_TETE"]


def _sur_la_tete(at, debut, squelette, nom):
    """Met les morceaux créés à l'échelle de la tête puis les accroche à l'os Tete."""
    m = Matrix.Translation(COU) @ Matrix.Scale(ECHELLE_TETE, 4) @ Matrix.Translation(-COU)
    for o in at.morceaux[debut:]:
        o.data.transform(m)
    obj = at.fusionner(nom)
    pc.attacher(obj, squelette)
    return obj


def tricorne(squelette):
    at = pc.Atelier()
    T, c = "Tete", TETE
    zb = c.z + 0.06

    def triangle(r, z, a):
        return r * (1 + 0.16 * math.cos(3 * (a + math.pi / 2)))

    at.sphere("Calotte", (0, 0.01, zb), (0.096, 0.104, 0.085), "botte_noire", T, seg=12, anneaux=6, lisse=False,
              deformer=lambda v: Vector((v.x, v.y, max(v.z, 0.0))))
    bord = at.tour("Bord", [(0.088, zb - 0.005), (0.13, zb + 0.005), (0.148, zb + 0.065)], "botte_noire", T,
                   seg=18, centre=(0, 0.01, 0), rayon_fn=triangle, lisse=False)
    # les trois pointes plongent, les trois côtés remontent : la silhouette du tricorne
    for v in bord.data.vertices:
        a = math.atan2(v.co.y - 0.01, v.co.x)
        k = (1 + math.cos(3 * (a + math.pi / 2))) / 2          # 1 sur une pointe, 0 au milieu d'un côté
        v.co.z += (v.co.z - zb) * (0.35 - 0.6 * k)
    at.interieur(bord, "botte_noire", retrait=0.006)
    at.tour("Galon", [(0.135, zb + 0.058), (0.137, zb + 0.07)], "or", T, seg=18, centre=(0, 0.01, 0),
            rayon_fn=triangle, fermer_haut=False, fermer_bas=False, lisse=False)
    at.sphere("Plume", (0.1, 0.07, zb + 0.1), (0.018, 0.075, 0.025), "bandana", T, seg=6, anneaux=5, lisse=False,
              rot=Euler((math.radians(35), 0, math.radians(-25))).to_matrix())
    return _sur_la_tete(at, 0, squelette, "Tricorne")


def bandana(squelette):
    at = pc.Atelier()
    T, c = "Tete", TETE
    at.sphere("Foulard", c + Vector((0, 0.004, 0.012)), (0.1, 0.108, 0.112), "bandana", T, seg=12, anneaux=7,
              lisse=False, deformer=lambda v: Vector((v.x, v.y, max(v.z, 0.42 - 0.75 * max(v.y, 0)))))   # bord au ras des sourcils devant
    n = c + Vector((0.0, 0.105, 0.0))
    at.sphere("Noeud", n, (0.03, 0.022, 0.026), "bandana", T, seg=6, anneaux=4, lisse=False)
    for s in (1, -1):
        at.tube(f"Pan{s}", n, n + Vector((0.05 * s, 0.05, -0.12)), 0.026, 0.016, "bandana", T, seg=4,
                ecrase=0.3, lisse=False)
    return _sur_la_tete(at, 0, squelette, "Bandana")


def sabres_croises(centre):
    """Deux sabres croisés derrière les têtes, poignées en haut : l'emblème pirate."""
    at = pc.Atelier()
    c = Vector(centre)
    lame = pc._case(12, 5)
    for s in (1, -1):
        a = math.radians(42 * s)
        u = Vector((math.sin(a), 0, math.cos(a)))        # vers le haut et l'extérieur (côté poignée)
        perp = Vector((math.cos(a), 0, -math.sin(a)))
        garde = c + u * 0.17
        pointe = c - u * 0.5
        pts = []
        for i in range(7):                               # lame courbe, large près de la garde
            t = i / 6
            pts.append(pointe + (garde - pointe) * t + perp * (0.05 * math.sin(math.pi * t) * s))
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            largeur = 0.014 + 0.026 * i / 6              # la lame s'élargit vers la garde
            at.tube(f"Lame{s}_{i}", p0, p1, 0.006, 0.006, lame, "Racine", seg=4, ecrase=largeur / 0.006,
                    lisse=False)
        at.sphere(f"Coquille{s}", garde + u * 0.012, (0.042, 0.014, 0.042), "or", "Racine", seg=8, anneaux=5,
                  lisse=False)
        at.tube(f"Garde{s}", garde + perp * 0.07, garde - perp * 0.07, 0.011, 0.011, "or", "Racine", seg=5,
                lisse=False)
        at.tube(f"Poignee{s}", garde, garde + u * 0.12, 0.017, 0.017, "cuir_fonce", "Racine", seg=6, lisse=False)
        at.sphere(f"Pommeau{s}", garde + u * 0.135, (0.022, 0.022, 0.022), "or", "Racine", seg=6, anneaux=4,
                  lisse=False)
    return at.fusionner("Sabres")


SOURIRE = {"Tete": [(Y, -9), (Z, 12), (X, -3)], "Torse": [(Z, 8)]}
COUCOU = {"Bras.R": [(Y, 150), (X, -10)], "AvantBras.R": [(Y, 22)], "Tete": [(Y, -8), (Z, -6)],
          "Torse": [(Y, -4)]}
HANCHES = {"Bras.L": [(Y, -42), (X, 12)], "AvantBras.L": [(Y, 95), (X, -20)],
           "Bras.R": [(Y, 42), (X, 12)], "AvantBras.R": [(Y, -95), (X, -20)],
           "Tete": [(Y, 7), (Z, -22)]}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    mode, sortie = args[0], os.path.abspath(args[1])
    maillage, squelette = _g["construire"]()
    lumieres()

    if mode == "solo":
        poser(squelette, SOURIRE)
        squelette.rotation_euler = (0, 0, math.radians(-22))
        cam = camera((0.12, -0.78, 1.68), (0.0, 0.0, 1.62), 50)
    else:
        m2, sq2 = copier(maillage, squelette, BLEU)
        tricorne(squelette)
        bandana(sq2)
        # têtes penchées l'une vers l'autre, regard vers nous
        poser(squelette, {"Tete": [(Y, 9), (Z, -14), (X, -3)], "Torse": [(Y, 3)]})
        poser(sq2, {"Tete": [(Y, -8), (Z, 12), (X, -3)], "Torse": [(Y, -3)]})
        squelette.location = (-0.21, 0, 0)
        squelette.rotation_euler = (0, 0, math.radians(-16))
        sq2.location = (0.21, 0.04, 0)
        sq2.rotation_euler = (0, 0, math.radians(16))
        sabres_croises((0.0, 0.35, 1.86))
        cam = camera((0.0, -1.3, 1.82), (0.0, 0.0, 1.65), 50)
    fond(cam, (0.42, 0.85, 0.88, 1), (0.04, 0.22, 0.42, 1))

    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = 1024
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"          # pas de canal alpha
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = sortie
    bpy.ops.render.render(write_still=True)
    print("icone:", sortie)


main()
