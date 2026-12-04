using System.IO;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

/// <summary>
/// Règle automatiquement l'import des personnages générés avec Blender
/// (Tools/Blender) et déposés dans Art/Modeles/Personnages :
///  - utilise le matériau de la map (même palette de couleurs que les décors) ;
///  - renomme les clips ("ProfEcole_Squelette|Idle" -> "Idle") et règle les boucles ;
///  - (re)construit l'Animator Controller à chaque import du FBX ;
///  - crée le prefab UNE SEULE FOIS : ensuite on n'y touche plus, tes ajouts sont conservés.
/// Menu : Moussaillon > Personnages > Mettre à jour les Animators.
/// </summary>
public class ImportPersonnages : AssetPostprocessor
{
    const string DossierModeles = "Assets/_Project/Art/Modeles/Personnages/";
    const string DossierPrefabs = "Assets/_Project/Prefabs/Personnages/";
    const string MateriauPalette = "Assets/ThirdParty/TropicalEnvironment/Materials/TropicalEnvironment_MAIN.mat";
    const string Marqueur = "moussaillon-perso-v1";

    // Clips qui tournent en boucle (Montrer se joue une fois puis revient à Idle)
    static readonly string[] ClipsEnBoucle = { "Idle", "Parler", "Engueuler", "Rire", "Perroquet",
                                               "Marcher", "Courir" };

    // Vitesses (m/s) pour lesquelles les cycles de marche / course ont été animés dans Blender
    const float VitesseMarche = 1.5f;
    const float VitesseCourse = 4f;

    // Clips joués pendant un dialogue : pilotés par le bool "Parle".
    // Tous les autres (sauf Idle et Perroquet) deviennent un trigger du même nom.
    static readonly string[] ClipsParole = { "Parler", "Engueuler" };

    static bool EstPerso(string chemin) =>
        chemin.StartsWith(DossierModeles) && chemin.EndsWith(".fbx", System.StringComparison.OrdinalIgnoreCase);

    // Décors générés avec Blender (ex. Panneau) : même matériau, mais ni squelette ni animation
    const string DossierDecor = "Assets/_Project/Art/Modeles/Decor/";

    static bool EstDecor(string chemin) =>
        chemin.StartsWith(DossierDecor) && chemin.EndsWith(".fbx", System.StringComparison.OrdinalIgnoreCase);

    // Pictogrammes des panneaux (Tools/Blender/pictogrammes.py) : importés en Sprite transparent
    const string DossierPictos = "Assets/_Project/Art/Textures/Panneaux/";

    // Badges des succès (Tools/badges.py) : pixel art 32 x 32, à garder net (pas de flou ni de compression)
    const string DossierBadges = "Assets/_Project/Art/Textures/Badges/";

    void OnPreprocessTexture()
    {
        if (assetPath.StartsWith(DossierBadges))
        {
            var badge = (TextureImporter)assetImporter;
            if (badge.userData == Marqueur) return;
            badge.textureType = TextureImporterType.Sprite;
            badge.spriteImportMode = SpriteImportMode.Single;
            badge.spritePixelsPerUnit = 32f;
            badge.alphaIsTransparency = true;
            badge.filterMode = FilterMode.Point;                         // pixels nets quand on agrandit
            badge.textureCompression = TextureImporterCompression.Uncompressed;
            badge.mipmapEnabled = false;
            badge.wrapMode = TextureWrapMode.Clamp;
            badge.userData = Marqueur;
            return;
        }
        if (!assetPath.StartsWith(DossierPictos)) return;
        var imp = (TextureImporter)assetImporter;
        if (imp.userData == Marqueur) return;
        imp.textureType = TextureImporterType.Sprite;
        imp.spriteImportMode = SpriteImportMode.Single;
        imp.spritePixelsPerUnit = 1000f;   // 512 px -> ~0,5 m : la bonne taille pour le panneau
        imp.alphaIsTransparency = true;
        imp.mipmapEnabled = true;          // reste net de loin
        imp.wrapMode = TextureWrapMode.Clamp;
        imp.maxTextureSize = 512;
        imp.userData = Marqueur;
    }

    void OnPreprocessModel()
    {
        bool decor = EstDecor(assetPath);
        if (!EstPerso(assetPath) && !decor) return;
        var imp = (ModelImporter)assetImporter;
        if (imp.userData == Marqueur) return; // déjà réglé : on respecte les retouches faites à la main

        if (decor)
        {
            imp.animationType = ModelImporterAnimationType.None;
            imp.importAnimation = false;
            imp.addCollider = false;
        }
        imp.useFileScale = true;
        imp.globalScale = 1f;
        imp.bakeAxisConversion = true;
        imp.importCameras = false;
        imp.importLights = false;
        imp.importBlendShapes = false;
        imp.importNormals = ModelImporterNormals.Import;
        if (!decor) imp.animationType = ModelImporterAnimationType.Generic;
        imp.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;

        var mat = AssetDatabase.LoadAssetAtPath<Material>(MateriauPalette);
        if (mat != null)
            imp.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), mat.name), mat);
        else
            Debug.LogWarning($"[Personnages] Matériau introuvable : {MateriauPalette}");

        imp.userData = Marqueur;
    }

    void OnPreprocessAnimation()
    {
        if (!EstPerso(assetPath)) return;
        var imp = (ModelImporter)assetImporter;
        var clips = imp.defaultClipAnimations;
        foreach (var c in clips)
        {
            int i = c.name.LastIndexOf('|');
            if (i >= 0) c.name = c.name.Substring(i + 1);
            c.loopTime = System.Array.IndexOf(ClipsEnBoucle, c.name) >= 0;
        }
        imp.clipAnimations = clips;
    }

    static void OnPostprocessAllAssets(string[] importes, string[] supprimes, string[] deplaces, string[] anciens)
    {
        foreach (var chemin in importes)
        {
            if (!EstPerso(chemin)) continue;
            string c = chemin;
            EditorApplication.delayCall += () => MettreAJour(c);
        }
    }

    [MenuItem("Moussaillon/Personnages/Mettre à jour les Animators")]
    static void MettreAJourTout()
    {
        foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { DossierModeles.TrimEnd('/') }))
            MettreAJour(AssetDatabase.GUIDToAssetPath(guid));
    }

    static void MettreAJour(string cheminFbx)
    {
        string nom = Path.GetFileNameWithoutExtension(cheminFbx);
        var modele = AssetDatabase.LoadAssetAtPath<GameObject>(cheminFbx);
        if (modele == null) return;
        var ctrl = ConstruireAnimator(cheminFbx, modele, nom);
        string cheminPrefab = DossierPrefabs + nom + ".prefab";
        if (!File.Exists(cheminPrefab))
            CreerPrefab(modele, ctrl, nom, cheminPrefab);
        AssetDatabase.SaveAssets();
    }

    static AnimationClip Clip(string cheminFbx, string nomClip)
    {
        foreach (var o in AssetDatabase.LoadAllAssetsAtPath(cheminFbx))
            if (o is AnimationClip clip && clip.name == nomClip) return clip;
        return null;
    }

    /// <summary>
    /// Idle par défaut, Parler / Engueuler (bool "Parle"), chaque autre clip = un trigger
    /// du même nom (prof : "Montrer", "Rire" ; garde : "Presser"),
    /// + un calque "Perroquet" si le modèle a ce clip.
    /// Le fichier .controller est vidé et reconstruit sur place : son GUID ne change pas,
    /// donc le prefab et la scène gardent leur référence.
    /// </summary>
    static AnimatorController ConstruireAnimator(string cheminFbx, GameObject modele, string nom)
    {
        string chemin = DossierModeles + nom + ".controller";
        var ctrl = AssetDatabase.LoadAssetAtPath<AnimatorController>(chemin);
        if (ctrl == null)
        {
            ctrl = AnimatorController.CreateAnimatorControllerAtPath(chemin);
        }
        else
        {
            while (ctrl.layers.Length > 0) ctrl.RemoveLayer(0);
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(chemin))
                if (o is BlendTree) AssetDatabase.RemoveObjectFromAsset(o); // anciens arbres orphelins
            ctrl.parameters = new AnimatorControllerParameter[0];
            ctrl.AddLayer("Base Layer");
        }

        var sm = ctrl.layers[0].stateMachine;
        var clips = new System.Collections.Generic.List<AnimationClip>();
        foreach (var o in AssetDatabase.LoadAllAssetsAtPath(cheminFbx))
            if (o is AnimationClip c && !c.name.StartsWith("__preview")) clips.Add(c);

        var clipIdle = clips.Find(c => c.name == "Idle");
        if (clipIdle == null)
        {
            Debug.LogWarning($"[Personnages] {nom} : pas de clip Idle, Animator non configuré.");
            return ctrl;
        }
        AnimatorState idle;
        var clipMarcher = clips.Find(c => c.name == "Marcher");
        if (clipMarcher != null)
        {
            // Perso qui se déplace (joueur) : Idle / Marcher / Courir mélangés selon "Vitesse" (m/s).
            // "Sens" vaut -1 quand on recule : l'animation est alors jouée à l'envers.
            ctrl.AddParameter("Vitesse", AnimatorControllerParameterType.Float);
            ctrl.AddParameter(new AnimatorControllerParameter
                { name = "Sens", type = AnimatorControllerParameterType.Float, defaultFloat = 1f });
            idle = ctrl.CreateBlendTreeInController("Deplacement", out BlendTree arbre, 0);
            arbre.blendType = BlendTreeType.Simple1D;
            arbre.blendParameter = "Vitesse";
            arbre.useAutomaticThresholds = false;
            arbre.AddChild(clipIdle, 0f);
            arbre.AddChild(clipMarcher, VitesseMarche);
            var clipCourir = clips.Find(c => c.name == "Courir");
            if (clipCourir != null) arbre.AddChild(clipCourir, VitesseCourse);
            idle.speedParameterActive = true;
            idle.speedParameter = "Sens";
        }
        else
        {
            idle = sm.AddState("Idle");
            idle.motion = clipIdle;
        }
        sm.defaultState = idle;

        AnimatorState ecoute = null; // Idle "pendant le dialogue", après le geste du début
        foreach (var clip in clips)
        {
            if (clip.name == "Idle" || clip.name == "Perroquet" ||
                clip.name == "Marcher" || clip.name == "Courir") continue;
            var etat = sm.AddState(clip.name);
            etat.motion = clip;

            if (System.Array.IndexOf(ClipsParole, clip.name) >= 0)
            {
                // Parler / Engueuler : joué UNE fois quand le dialogue commence ("Parle" = vrai),
                // puis le perso reste calme (Idle) jusqu'à la fin du dialogue ("Parle" = faux).
                if (ecoute == null)
                {
                    ctrl.AddParameter("Parle", AnimatorControllerParameterType.Bool);
                    ecoute = sm.AddState("EnDialogue");
                    ecoute.motion = clipIdle;
                    var fin = ecoute.AddTransition(idle);
                    fin.AddCondition(AnimatorConditionMode.IfNot, 0, "Parle");
                    fin.hasExitTime = false; fin.duration = 0.25f;
                }
                var t = idle.AddTransition(etat);
                t.AddCondition(AnimatorConditionMode.If, 0, "Parle");
                t.hasExitTime = false; t.duration = 0.2f;
                t = etat.AddTransition(ecoute);            // geste terminé -> calme
                t.hasExitTime = true; t.exitTime = 0.92f; t.duration = 0.35f;
                t = etat.AddTransition(idle);              // dialogue coupé avant la fin du geste
                t.AddCondition(AnimatorConditionMode.IfNot, 0, "Parle");
                t.hasExitTime = false; t.duration = 0.25f;
            }
            else
            {
                // Les autres clips : un trigger du même nom, puis retour à Idle
                ctrl.AddParameter(clip.name, AnimatorControllerParameterType.Trigger);
                var t = sm.AddAnyStateTransition(etat);
                t.AddCondition(AnimatorConditionMode.If, 0, clip.name);
                t.hasExitTime = false; t.duration = 0.15f; t.canTransitionToSelf = false;
                var retour = etat.AddTransition(idle);
                retour.hasExitTime = true;
                retour.exitTime = clip.isLooping ? 2f : 0.95f; // une boucle se joue deux fois
                retour.duration = 0.25f;
            }
        }

        AjouterCalquePerroquet(ctrl, cheminFbx, modele, nom);
        EditorUtility.SetDirty(ctrl);
        Debug.Log($"[Personnages] Animator mis à jour : {chemin}");
        return ctrl;
    }

    /// <summary>
    /// Le perroquet vit sa vie sur son propre calque, qui ne touche que ses os :
    /// il bouge de temps en temps, quoi que fasse le perso.
    /// </summary>
    static void AjouterCalquePerroquet(AnimatorController ctrl, string cheminFbx, GameObject modele, string nom)
    {
        var clip = Clip(cheminFbx, "Perroquet");
        if (clip == null) return;

        string cheminMasque = DossierModeles + nom + "_Perroquet.mask";
        var masque = AssetDatabase.LoadAssetAtPath<AvatarMask>(cheminMasque);
        bool nouveau = masque == null;
        if (nouveau) masque = new AvatarMask();
        masque.transformCount = 0;
        masque.AddTransformPath(modele.transform, true);
        for (int i = 0; i < masque.transformCount; i++)
            masque.SetTransformActive(i, masque.GetTransformPath(i).Contains("Perroquet"));
        if (nouveau) AssetDatabase.CreateAsset(masque, cheminMasque);
        else EditorUtility.SetDirty(masque);

        ctrl.AddLayer("Perroquet");
        var calques = ctrl.layers;
        var calque = calques[calques.Length - 1];
        calque.defaultWeight = 1f;
        calque.avatarMask = masque;
        calque.blendingMode = AnimatorLayerBlendingMode.Override;
        ctrl.layers = calques;
        var etat = calque.stateMachine.AddState("Perroquet");
        etat.motion = clip;
        calque.stateMachine.defaultState = etat;
    }

    static void CreerPrefab(GameObject modele, AnimatorController ctrl, string nom, string cheminPrefab)
    {
        Directory.CreateDirectory(DossierPrefabs);
        // Instance temporaire hors scène : rien ne traîne dans la Hierarchy, même en cas d'erreur
        var instance = (GameObject)PrefabUtility.InstantiatePrefab(modele);
        try
        {
            instance.hideFlags = HideFlags.HideAndDontSave;
            instance.name = nom;
            // Attention : "??" ne marche pas avec les composants Unity (faux null)
            var anim = instance.GetComponent<Animator>();
            if (anim == null) anim = instance.AddComponent<Animator>();
            anim.runtimeAnimatorController = ctrl;
            anim.applyRootMotion = false;
            anim.cullingMode = AnimatorCullingMode.CullUpdateTransforms;
            instance.hideFlags = HideFlags.None;
            PrefabUtility.SaveAsPrefabAsset(instance, cheminPrefab);
        }
        finally
        {
            Object.DestroyImmediate(instance);
        }
        Debug.Log($"[Personnages] Prefab créé : {cheminPrefab}");
    }
}
