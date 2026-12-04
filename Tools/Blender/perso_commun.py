"""
Outils communs pour générer les personnages low-poly de Moussaillon dans Blender.

Principe : chaque personnage est construit à partir de formes simples (tubes,
sphères, tours), et chaque morceau pioche sa couleur dans la texture palette
de la map (TropicalEnvironment_Texture_01.png). Le perso utilise donc
exactement le même matériau que les décors.

Ce module ne se lance pas seul : il est importé par les scripts de perso
(ex. prof_ecole.py).
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

RACINE_PROJET = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEXTURE_PALETTE = os.path.join(
    RACINE_PROJET, "Assets", "ThirdParty", "TropicalEnvironment", "Textures",
    "TropicalEnvironment_Texture_01.png",
)
NOM_MATERIAU = "TropicalEnvironment_MAIN"
TAILLE_TEX = 1024


# --------------------------------------------------------------------------
# Palette : coordonnées en pixels (x, y depuis le haut) dans la texture.
# Une couleur "unie" = un point. Une couleur "dégradé" = (x, y_haut, y_bas) :
# le haut du morceau prend y_haut, le bas prend y_bas (comme les tentes de la map).
# --------------------------------------------------------------------------
def _case(col, ligne):
    """Case de la grille du bas (16 colonnes x 6 lignes de 64 px)."""
    y = [660, 724, 788, 852, 916, 986][ligne]
    return (col * 64 + 32, y)


def _degrade(col, ligne, haut=0.15, bas=0.85):
    """Bande de dégradé du haut (6 colonnes de 96 px, 2 lignes de ~210 px)."""
    y0 = [0, 210][ligne]
    return (col * 96 + 48, y0 + 210 * haut, y0 + 210 * bas)


PALETTE = {
    # Peau bronzée de vieux loup de mer
    "peau": _degrade(4, 1, 0.10, 0.55),
    "peau_fonce": _case(9, 4),
    "nez": _case(12, 2),            # nez rouge corail
    # Vêtements
    "manteau": _degrade(2, 0, 0.45, 0.95),
    "manteau_int": _case(11, 2),
    "or": _degrade(3, 0, 0.35, 0.60),
    "rayure_blanc": _case(14, 5),
    "rayure_bleu": _case(8, 0),
    "pantalon": _case(6, 0),
    "ceinture": _case(2, 5),
    "botte": _case(1, 4),
    "bois": _degrade(0, 1, 0.10, 0.90),
    "chapeau": _case(1, 5),
    # Tête
    "barbe": _degrade(4, 0, 0.30, 0.85),
    "blanc": _case(15, 5),
    "noir": _case(0, 5),
    "cache_oeil": _case(1, 5),
    # Perroquet
    "perroquet_rouge": _case(12, 2),
    "perroquet_bleu": _case(13, 2),
    "perroquet_jaune": _case(15, 2),
    "bec": _degrade(4, 0, 0.70, 1.0),
    # Os de poisson
    "os": _degrade(4, 0, 0.0, 0.45),

    # --- Tons "vrai pirate" : sourds, usés, terreux ---
    "peau_tannee": _degrade(3, 1, 0.05, 0.55),
    "nez_tanne": _degrade(5, 1, 0.05, 0.40),
    "lin": _case(12, 4),                         # lin sale
    "ardoise": _case(0, 2),                      # manteau gris-bleu délavé
    "ardoise_fonce": _case(1, 3),
    "ardoise_revers": _case(2, 3),
    "laiton": _case(7, 1),                       # laiton terni
    "cuir": _case(3, 4),
    "cuir_fonce": _case(1, 4),
    "cuir_clair": _case(5, 4),
    "toile": _case(6, 0),                        # pantalon de toile
    "botte_noire": _case(0, 3),
    "bois_use": _degrade(0, 1, 0.20, 0.95),
    "gris_poivre": _degrade(0, 0, 0.10, 0.70),   # barbe poivre et sel
    "gris_fonce": _case(2, 3),
    "blanc_sale": _case(13, 5),
    "pupille": _case(1, 5),
    "os_sale": _degrade(4, 0, 0.35, 0.95),
    # Garde du camp
    "peau_garde": _degrade(5, 1, 0.05, 0.55),
    "nez_garde": _degrade(5, 1, 0.35, 0.75),
    "cheveux_bruns": _case(0, 4),
    "bandana": _degrade(2, 0, 0.72, 0.95),
    "sable": _case(12, 4),
    "cicatrice": _case(11, 4),
    # Moussaillon (joueur)
    "bleu_delave": _case(9, 0),
    "bleu_delave_clair": _case(11, 0),
    "cheveux_blonds": _case(5, 1),
    "taches": _case(6, 4),
    "paille": _degrade(3, 0, 0.05, 0.3),
    "coup_soleil": _degrade(5, 1, 0.15, 0.45),
    # Perroquet gris du Gabon
    "p_gris": _case(10, 5),
    "p_gris_clair": _case(12, 5),
    "p_gris_fonce": _case(7, 5),
    "p_rouille": _case(11, 2),
}


def uv_de(x, y):
    return (x / TAILLE_TEX, 1.0 - y / TAILLE_TEX)


# --------------------------------------------------------------------------
# Scène
# --------------------------------------------------------------------------
def scene_vide():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.fps = 30
    scn.unit_settings.system = "METRIC"
    return scn


def materiau_uni(nom, couleur):
    """Matériau de couleur unie (que Unity pourra recolorer, ex. foulard par joueur)."""
    mat = bpy.data.materials.get(nom) or bpy.data.materials.new(nom)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = couleur
    mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    mat.diffuse_color = couleur
    return mat


def materiau_palette():
    mat = bpy.data.materials.get(NOM_MATERIAU)
    if mat:
        return mat
    mat = bpy.data.materials.new(NOM_MATERIAU)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(TEXTURE_PALETTE, check_existing=True)
    tex.interpolation = "Closest"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return mat


# --------------------------------------------------------------------------
# Construction des morceaux. Chaque morceau = un objet avec :
#   - une couleur de palette (UV)
#   - un os (groupe de sommets) qui le fera bouger
# --------------------------------------------------------------------------
class Atelier:
    def __init__(self):
        self.morceaux = []
        self.mat = materiau_palette()
        self.poids_fn = None  # fonction co -> {os: poids}, sinon un seul os
        self.mat_force = None  # autre matériau pour les morceaux créés (ex. foulard du joueur)

    # -- création bas niveau ------------------------------------------------
    def _objet(self, nom, bm, couleur, os_nom, lisse=True, angle_lissage=40):
        me = bpy.data.meshes.new(nom)
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(nom, me)
        bpy.context.scene.collection.objects.link(obj)
        me.materials.append(self.mat_force or self.mat)
        self._colorier(me, couleur)
        for p in me.polygons:
            p.use_smooth = lisse
        if lisse:
            me.set_sharp_from_angle(angle=math.radians(angle_lissage))
        if self.poids_fn:
            # poids progressifs (ex. ventre qui se plie sans faire de trou)
            groupes = {}
            for v in me.vertices:
                for os_n, w in self.poids_fn(v.co).items():
                    if w <= 0:
                        continue
                    if os_n not in groupes:
                        groupes[os_n] = obj.vertex_groups.new(name=os_n)
                    groupes[os_n].add([v.index], w, "REPLACE")
        else:
            vg = obj.vertex_groups.new(name=os_nom)
            vg.add(range(len(me.vertices)), 1.0, "REPLACE")
        self.morceaux.append(obj)
        return obj

    def _colorier(self, me, couleur):
        spec = PALETTE[couleur] if isinstance(couleur, str) else couleur
        uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        if len(spec) == 2:
            u, v = uv_de(*spec)
            for l in uv.data:
                l.uv = (u, v)
            return
        x, y_haut, y_bas = spec
        zs = [v.co.z for v in me.vertices]
        zmin, zmax = min(zs), max(zs)
        h = max(zmax - zmin, 1e-6)
        for poly in me.polygons:
            for li in poly.loop_indices:
                z = me.vertices[me.loops[li].vertex_index].co.z
                t = (zmax - z) / h
                l = uv.data[li]
                l.uv = uv_de(x, y_haut + (y_bas - y_haut) * t)

    # -- primitives ----------------------------------------------------------
    def sphere(self, nom, centre, rayons, couleur, os_nom, seg=10, anneaux=7,
               rot=None, lisse=True, deformer=None):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=anneaux, radius=1.0)
        for v in bm.verts:
            if deformer:
                v.co = Vector(deformer(v.co.copy()))
            v.co = Vector((v.co.x * rayons[0], v.co.y * rayons[1], v.co.z * rayons[2]))
            if rot:
                v.co = rot @ v.co
            v.co += Vector(centre)
        return self._objet(nom, bm, couleur, os_nom, lisse)

    def tour(self, nom, profil, couleur, os_nom, seg=10, centre=(0, 0, 0),
             echelle_y=1.0, rot=None, angle_debut=0.0, angle_fin=2 * math.pi,
             fermer_haut=True, fermer_bas=True, lisse=True, double_face=None,
             rayon_fn=None):
        """Objet de révolution autour de Z à partir d'un profil [(rayon, z), ...]
        (du bas vers le haut). Ouvert si angle_fin - angle_debut < 2*pi.
        double_face = nom de couleur pour l'intérieur (pour un manteau ouvert)."""
        bm = bmesh.new()
        plein = abs((angle_fin - angle_debut) - 2 * math.pi) < 1e-6
        n_ang = seg if plein else seg + 1
        anneaux = []
        for (r, z) in profil:
            anneau = []
            for i in range(n_ang):
                a = angle_debut + (angle_fin - angle_debut) * i / seg
                rr = rayon_fn(r, z, a) if rayon_fn else r
                co = Vector((rr * math.cos(a), rr * math.sin(a) * echelle_y, z))
                anneau.append(bm.verts.new(co))
            anneaux.append(anneau)
        for k in range(len(anneaux) - 1):
            a0, a1 = anneaux[k], anneaux[k + 1]
            for i in range(seg):
                j = (i + 1) % n_ang
                bm.faces.new((a0[i], a0[j], a1[j], a1[i]))
        if plein and fermer_bas and profil[0][0] > 1e-4:
            bm.faces.new(list(reversed(anneaux[0])))
        if plein and fermer_haut and profil[-1][0] > 1e-4:
            bm.faces.new(anneaux[-1])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for v in bm.verts:
            if rot:
                v.co = rot @ v.co
            v.co += Vector(centre)
        obj = self._objet(nom, bm, couleur, os_nom, lisse)
        if double_face:
            self.interieur(obj, double_face)
        return obj

    def interieur(self, obj, couleur, retrait=0.008):
        """Copie l'objet vers l'intérieur avec les normales inversées."""
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.normal_update()
        for v in bm.verts:
            v.co -= v.normal * retrait
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
        os_nom = obj.vertex_groups[0].name
        return self._objet(obj.name + "_int", bm, couleur, os_nom, lisse=True)

    def tube(self, nom, p0, p1, r0, r1, couleur, os_nom, seg=8, bouts=True,
             lisse=True, ecrase=1.0):
        """Cylindre (éventuellement conique) entre deux points."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        prof = [(r0, 0.0), (r1, d.length)]
        obj = self.tour(nom, prof, couleur, os_nom, seg=seg, echelle_y=ecrase,
                        fermer_haut=bouts, fermer_bas=bouts, lisse=lisse)
        obj.data.transform(Matrix.Translation(p0) @ rot)
        return obj

    def boite(self, nom, centre, taille, couleur, os_nom, rot=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * taille[0], v.co.y * taille[1], v.co.z * taille[2]))
            if rot:
                v.co = rot @ v.co
            v.co += Vector(centre)
        return self._objet(nom, bm, couleur, os_nom, lisse=False)

    def tore(self, nom, centre, rayon, epaisseur, couleur, os_nom, seg=12, seg2=5,
             rot=None, echelle_y=1.0):
        prof = []
        for i in range(seg2 + 1):
            a = 2 * math.pi * i / seg2
            prof.append((rayon + epaisseur * math.cos(a), epaisseur * math.sin(a)))
        obj = self.tour(nom, prof, couleur, os_nom, seg=seg, echelle_y=echelle_y,
                        fermer_haut=False, fermer_bas=False)
        m = Matrix.Translation(Vector(centre)) @ (rot.to_4x4() if rot else Matrix())
        obj.data.transform(m)
        return obj

    def cone(self, nom, base, pointe, rayon, couleur, os_nom, seg=6, lisse=False):
        return self.tube(nom, base, pointe, rayon, 0.0, couleur, os_nom, seg=seg,
                         lisse=lisse)

    def miroir(self, obj, nom, os_nom):
        """Copie symétrique (axe X) d'un morceau, rattachée à un autre os."""
        me = obj.data.copy()
        me.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        me.flip_normals()
        new = bpy.data.objects.new(nom, me)
        bpy.context.scene.collection.objects.link(new)
        new.vertex_groups.clear()  # la copie emporte les poids du côté d'origine
        new.vertex_groups.new(name=os_nom).add(range(len(me.vertices)), 1.0, "REPLACE")
        self.morceaux.append(new)
        return new

    # -- assemblage ----------------------------------------------------------
    def fusionner(self, nom):
        bpy.ops.object.select_all(action="DESELECT")
        for o in self.morceaux:
            o.select_set(True)
        bpy.context.view_layer.objects.active = self.morceaux[0]
        bpy.ops.object.join()
        obj = bpy.context.view_layer.objects.active
        obj.name = nom
        obj.data.name = nom
        return obj


# --------------------------------------------------------------------------
# Squelette
# --------------------------------------------------------------------------
def creer_squelette(nom, os_liste):
    """os_liste : [(nom, tete, queue, parent ou None), ...]"""
    arm = bpy.data.armatures.new(nom)
    obj = bpy.data.objects.new(nom, arm)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    for (n, t, q, parent) in os_liste:
        b = arm.edit_bones.new(n)
        b.head, b.tail = Vector(t), Vector(q)
        b.roll = 0.0
        if parent:
            b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return obj


def attacher(maillage, squelette):
    maillage.parent = squelette
    mod = maillage.modifiers.new("Squelette", "ARMATURE")
    mod.object = squelette


# --------------------------------------------------------------------------
# Animation : on décrit les rotations dans le repère du perso
# (X = sa gauche, -Y = devant lui, Z = haut), le module convertit.
# --------------------------------------------------------------------------
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def _rot_locale(squelette, os_nom, rotations):
    bone = squelette.data.bones[os_nom]
    repos = bone.matrix_local.to_3x3().to_quaternion()
    q = Quaternion()
    for (axe, deg) in rotations:
        q = Quaternion(axe, math.radians(deg)) @ q
    return repos.inverted() @ q @ repos


class Animation:
    def __init__(self, squelette, nom, duree, boucle=True):
        self.sq = squelette
        self.duree = duree
        self.action = bpy.data.actions.new(nom)
        self.action.use_fake_user = True
        self.boucle = boucle
        self.os_animes = set()
        squelette.animation_data_create()
        squelette.animation_data.action = self.action
        for pb in squelette.pose.bones:
            pb.rotation_quaternion = Quaternion()
            pb.location = Vector()
            pb.scale = Vector((1, 1, 1))

    def cle(self, frame, os_nom, rot=(), loc=None, echelle=None):
        pb = self.sq.pose.bones[os_nom]
        self.os_animes.add(os_nom)
        pb.rotation_quaternion = _rot_locale(self.sq, os_nom, rot)
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        if loc is not None:
            bone = self.sq.data.bones[os_nom]
            pb.location = bone.matrix_local.to_3x3().inverted() @ Vector(loc)
            pb.keyframe_insert("location", frame=frame)
        if echelle is not None:
            pb.scale = Vector(echelle)
            pb.keyframe_insert("scale", frame=frame)

    def piste(self, os_nom, cles):
        """cles : [(frame, rotations, loc ou None, echelle ou None), ...]
        (on peut omettre loc / echelle)."""
        for c in cles:
            f, rot = c[0], c[1]
            loc = c[2] if len(c) > 2 else None
            ech = c[3] if len(c) > 3 else None
            self.cle(f, os_nom, rot, loc, ech)

    def terminer(self):
        # les os non animés restent au repos (sinon l'export garde la pose d'avant)
        for pb in self.sq.pose.bones:
            if pb.name not in self.os_animes:
                pb.rotation_quaternion = Quaternion()
                pb.location = Vector()
                pb.scale = Vector((1, 1, 1))
                for f in (0, self.duree):
                    pb.keyframe_insert("rotation_quaternion", frame=f)
                    pb.keyframe_insert("location", frame=f)
                    pb.keyframe_insert("scale", frame=f)
        sc = bpy.context.scene
        sc.frame_start, sc.frame_end = 0, self.duree
        self.action.frame_range = (0, self.duree)
        self.action.use_frame_range = True
        self.action.use_cyclic = self.boucle
        # place l'action dans une piste NLA pour qu'elle soit exportée
        ad = self.sq.animation_data
        piste = ad.nla_tracks.new()
        piste.name = self.action.name
        piste.strips.new(self.action.name, 0, self.action)
        piste.mute = True
        ad.action = None


# --------------------------------------------------------------------------
# Export / aperçus
# --------------------------------------------------------------------------
def exporter_fbx(chemin, objets):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objets:
        o.select_set(True)
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    bpy.ops.export_scene.fbx(
        filepath=chemin,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_UNITS",
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_bones=True,
        bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True,
        bake_anim_force_startend_keying=True,
        bake_anim_simplify_factor=0.5,
        mesh_smooth_type="OFF",
        use_tspace=False,
        path_mode="STRIP",
        embed_textures=False,
    )


def rendre_apercus(dossier, nom, cible=(0, 0, 1.0), distance=4.4, vues=None,
                   resolution=900, squelette=None, action=None, frame=0):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = resolution
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    monde = bpy.data.worlds.new("Ciel")
    monde.use_nodes = True
    monde.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.55, 0.72, 1)
    monde.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sc.world = monde

    if not bpy.data.objects.get("Soleil"):
        sun = bpy.data.lights.new("Soleil", "SUN")
        sun.energy = 3.2
        so = bpy.data.objects.new("Soleil", sun)
        so.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
        sc.collection.objects.link(so)
        sol_me = bpy.data.meshes.new("Sol")
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=4)
        bm.to_mesh(sol_me)
        sol = bpy.data.objects.new("Sol", sol_me)
        mat = bpy.data.materials.new("Sable")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.68, 0.52, 1)
        sol_me.materials.append(mat)
        sc.collection.objects.link(sol)

    if squelette and action:
        squelette.animation_data.action = bpy.data.actions[action]
    sc.frame_set(frame)

    cam_data = bpy.data.cameras.get("Cam") or bpy.data.cameras.new("Cam")
    cam_data.lens = 50
    cam = bpy.data.objects.get("Cam") or bpy.data.objects.new("Cam", cam_data)
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam
    vues = vues or {"face": -90, "trois_quarts": -55, "profil": 0, "dos": 90}
    chemins = []
    for vnom, ang in vues.items():
        a = math.radians(ang)
        cam.location = Vector(cible) + Vector((math.cos(a) * distance, math.sin(a) * distance, 0.35))
        d = Vector(cible) - cam.location
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(dossier, f"{nom}_{vnom}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        chemins.append(p)
    if squelette and squelette.animation_data:
        squelette.animation_data.action = None
    return chemins


def rendre_planche(dossier, nom, squelette, n_images=5, angle=-60, resolution=420):
    """Une ligne d'images par animation, pour vérifier les poses d'un coup d'œil."""
    import numpy as np
    sc = bpy.context.scene
    lignes = []
    actions = [a for a in bpy.data.actions]
    for act in actions:
        debut, fin = act.frame_range
        frames = [int(debut + (fin - debut) * i / (n_images - 1)) for i in range(n_images)]
        imgs = []
        for f in frames:
            p = rendre_apercus(dossier, f"_tmp_{act.name}_{f}", vues={"v": angle},
                               resolution=resolution, squelette=squelette,
                               action=act.name, frame=f)[0]
            im = bpy.data.images.load(p)
            arr = np.array(im.pixels[:]).reshape(resolution, resolution, 4)
            imgs.append(arr)
            bpy.data.images.remove(im)
            os.remove(p)
        lignes.append(np.concatenate(imgs, axis=1))
    planche = np.concatenate(lignes[::-1], axis=0)  # pixels Blender : bas en premier
    h, w = planche.shape[:2]
    out = bpy.data.images.new("planche", w, h)
    out.pixels = planche.ravel()
    chemin = os.path.join(dossier, f"{nom}_planche.png")
    out.filepath_raw = chemin
    out.file_format = "PNG"
    out.save()
    print("ordre des lignes :", [a.name for a in actions])
    return chemin


# --------------------------------------------------------------------------
# Point d'entrée commun des scripts de perso
# --------------------------------------------------------------------------
def sortie_fbx(nom):
    return os.path.join(RACINE_PROJET, "Assets", "_Project", "Art", "Modeles", "Personnages",
                        f"{nom}.fbx")


def lancer(nom, construire, creer_animations, cible_visage=(0, 0, 1.7)):
    """Options après "--" : --apercus DOSSIER [--pose Anim --frame N],
    --planche DOSSIER, --export, --blend FICHIER"""
    import sys
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    maillage, squelette = construire()
    nb_tris = sum(len(p.vertices) - 2 for p in maillage.data.polygons)
    print(f"[{nom}] triangles : {nb_tris}")
    creer_animations(squelette)
    if "--apercus" in args:
        dossier = args[args.index("--apercus") + 1]
        os.makedirs(dossier, exist_ok=True)
        pose = args[args.index("--pose") + 1] if "--pose" in args else None
        frame = int(args[args.index("--frame") + 1]) if "--frame" in args else 0
        for p in rendre_apercus(dossier, nom, squelette=squelette, action=pose, frame=frame):
            print("apercu:", p)
        for p in rendre_apercus(dossier, nom + "_visage", cible=cible_visage, distance=1.3,
                                vues={"face": -90, "trois_quarts": -62}, squelette=squelette,
                                action=pose, frame=frame):
            print("apercu:", p)
    if "--planche" in args:
        dossier = args[args.index("--planche") + 1]
        os.makedirs(dossier, exist_ok=True)
        print("planche:", rendre_planche(dossier, nom, squelette))
    if "--export" in args:
        chemin = sortie_fbx(nom)
        exporter_fbx(chemin, [maillage, squelette])
        print("export:", chemin)
    if "--blend" in args:
        bpy.ops.wm.save_as_mainfile(filepath=args[args.index("--blend") + 1])
