using System.IO;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;

// Style "parchemin et bois" de Moussaillon.
//  - Importe les images de Art/UI en Sprite 9-slice (les coins ne se déforment pas).
//  - Crée les polices TextMeshPro à partir des .ttf de Art/Polices.
//  - Menu Moussaillon > UI > Appliquer le style : polices, boutons et bulles de la scène ouverte.
// Tout passe par Undo : Cmd+Z annule.
public class StyleUI : AssetPostprocessor
{
    const string DossierUI = "Assets/_Project/Art/UI/";
    const string DossierPolices = "Assets/_Project/Art/Polices/";

    const float EchelleBulle = 0.5f;

    public static readonly Color Parchemin = Hex("F3E3C3");
    public static readonly Color Bois = Hex("5A3A22");
    public static readonly Color Or = Hex("E0B04A");
    public static readonly Color Encre = Hex("2B1A0E");

    static Color Hex(string hex)
    {
        ColorUtility.TryParseHtmlString("#" + hex, out Color c);
        return c;
    }

    // ---------- Import des images ----------

    void OnPreprocessTexture()
    {
        if (!assetPath.StartsWith(DossierUI)) return;

        var imp = (TextureImporter)assetImporter;
        imp.textureType = TextureImporterType.Sprite;
        imp.spriteImportMode = SpriteImportMode.Single;
        imp.spritePixelsPerUnit = 200f;
        imp.mipmapEnabled = false;
        imp.alphaIsTransparency = true;
        imp.wrapMode = TextureWrapMode.Clamp;
        imp.spriteBorder = new Vector4(48, 48, 48, 48); // 9-slice

        // Maillage rectangulaire : obligatoire pour étirer un SpriteRenderer en 9-slice
        var reglages = new TextureImporterSettings();
        imp.ReadTextureSettings(reglages);
        reglages.spriteMeshType = SpriteMeshType.FullRect;
        imp.SetTextureSettings(reglages);
    }

    // ---------- Ressources ----------

    static Sprite Image(string nom) => AssetDatabase.LoadAssetAtPath<Sprite>(DossierUI + nom + ".png");

    static TMP_FontAsset Police(string fichier)
    {
        string chemin = DossierPolices + Path.GetFileNameWithoutExtension(fichier) + " SDF.asset";
        var police = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(chemin);
        if (police != null) return police;

        var source = AssetDatabase.LoadAssetAtPath<Font>(DossierPolices + fichier);
        if (source == null)
        {
            Debug.LogError($"[Style] Police introuvable : {DossierPolices + fichier}");
            return null;
        }

        // Police "dynamique" : les caractères (accents compris) sont ajoutés à la volée
        police = TMP_FontAsset.CreateFontAsset(source);
        police.name = Path.GetFileNameWithoutExtension(chemin);
        AssetDatabase.CreateAsset(police, chemin);
        police.atlasTextures[0].name = police.name + " Atlas";
        AssetDatabase.AddObjectToAsset(police.atlasTextures[0], police);
        police.material.name = police.name + " Material";
        AssetDatabase.AddObjectToAsset(police.material, police);
        AssetDatabase.SaveAssets();
        Debug.Log($"[Style] Police créée : {chemin}");
        return police;
    }

    public static TMP_FontAsset PoliceTexte => Police("Baloo2.ttf");
    public static TMP_FontAsset PoliceTitre => Police("PirataOne-Regular.ttf");

    // ---------- Application ----------

    [MenuItem("Moussaillon/UI/Appliquer le style à la scène ouverte")]
    static void Appliquer()
    {
        var texte = PoliceTexte;
        var titre = PoliceTitre;
        var bouton = Image("UI_Bouton");
        var rond = Image("UI_Rond");
        var bulle = Image("UI_Bulle");
        if (texte == null || bouton == null || bulle == null)
        {
            Debug.LogError("[Style] Ressources manquantes (polices ou images de Art/UI).");
            return;
        }

        int nbTextes = 0, nbBoutons = 0, nbBulles = 0;

        // 1) Polices : tout en Baloo 2, sauf ce qui est déjà en Pirata One (titres)
        foreach (var t in Object.FindObjectsByType<TMP_Text>(FindObjectsInactive.Include, FindObjectsSortMode.None))
        {
            if (t.font == titre) continue;
            Undo.RecordObject(t, "Style UI");
            t.font = texte;
            nbTextes++;
        }

        // 2) Boutons : bois arrondi, texte parchemin. Le bouton d'interaction devient un rond doré.
        foreach (var b in Object.FindObjectsByType<Button>(FindObjectsInactive.Include, FindObjectsSortMode.None))
        {
            var img = b.GetComponent<Image>();
            if (img == null) continue;
            Undo.RecordObject(img, "Style UI");

            bool interaction = b.transform.parent != null && b.transform.parent.name == "BoutonInteraction";
            bool principal = b.name.Contains("Creer");

            img.sprite = interaction ? rond : bouton;
            img.type = interaction ? UnityEngine.UI.Image.Type.Simple : UnityEngine.UI.Image.Type.Sliced;
            img.color = interaction ? new Color(Or.r, Or.g, Or.b, 0.85f) : principal ? Or : Bois;

            foreach (var t in b.GetComponentsInChildren<TMP_Text>(true))
            {
                Undo.RecordObject(t, "Style UI");
                t.color = principal ? Encre : Parchemin;
                t.fontStyle = FontStyles.Bold;
            }
            nbBoutons++;
        }

        // 3) Bulles des PNJ : fond arrondi qui s'adapte au texte
        foreach (var pnj in Object.FindObjectsByType<Pnj>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            if (ConvertirBulle(pnj, bulle, texte)) nbBulles++;

        EditorSceneManager.MarkSceneDirty(UnityEngine.SceneManagement.SceneManager.GetActiveScene());
        Debug.Log($"[Style] {nbTextes} textes, {nbBoutons} boutons, {nbBulles} bulles mis à jour. Pense à Cmd+S.");
    }

    static bool ConvertirBulle(Pnj pnj, Sprite sprite, TMP_FontAsset police)
    {
        var so = new SerializedObject(pnj);
        var bulle = so.FindProperty("bulle").objectReferenceValue as GameObject;
        var texte = so.FindProperty("texteBulle").objectReferenceValue as TMP_Text;
        if (bulle == null || texte == null)
        {
            Debug.LogWarning($"[Style] {pnj.name} : bulle ou texte non branché, ignoré.", pnj);
            return false;
        }

        // Ancien fond (Quad blanc) : supprimé
        foreach (var rendu in bulle.GetComponentsInChildren<MeshRenderer>(true))
            if (rendu.GetComponentInParent<TMP_Text>(true) == null)
                Undo.DestroyObjectImmediate(rendu.gameObject);

        // Nouveau fond
        var fond = so.FindProperty("fondBulle").objectReferenceValue as SpriteRenderer;
        if (fond == null)
        {
            var go = new GameObject("Fond");
            Undo.RegisterCreatedObjectUndo(go, "Style UI");
            go.transform.SetParent(bulle.transform, false);
            go.transform.SetAsFirstSibling();
            fond = go.AddComponent<SpriteRenderer>();
        }
        Undo.RecordObject(fond, "Style UI");
        fond.sprite = sprite;
        fond.drawMode = SpriteDrawMode.Sliced;
        fond.size = new Vector2(4.2f, 1.6f);
        fond.sortingOrder = 0;
        fond.transform.localPosition = new Vector3(0f, 0f, 0.02f);

        // Bulle au-dessus de la tête, même taille pour tous (quelle que soit l'échelle du parent)
        Undo.RecordObject(bulle.transform, "Style UI");
        float echelleParent = bulle.transform.parent != null ? bulle.transform.parent.lossyScale.y : 1f;
        bulle.transform.localScale = Vector3.one * (EchelleBulle / echelleParent);
        var collider = pnj.GetComponent<Collider>();
        if (collider != null)
            bulle.transform.position = new Vector3(collider.bounds.center.x, collider.bounds.max.y + 0.25f, collider.bounds.center.z);

        // Texte : encre foncée, ancré en bas -> la bulle grandit vers le haut, jamais dans la tête
        Undo.RecordObject(texte, "Style UI");
        Undo.RecordObject(texte.rectTransform, "Style UI");
        texte.font = police;
        texte.color = Encre;
        texte.fontSize = 2.1f;
        texte.enableAutoSizing = false;
        texte.textWrappingMode = TextWrappingModes.Normal;
        texte.alignment = TextAlignmentOptions.Bottom;
        texte.rectTransform.pivot = new Vector2(0.5f, 0f);
        texte.rectTransform.localPosition = new Vector3(0f, 0.25f, 0f);
        texte.rectTransform.sizeDelta = new Vector2(3.4f, 0.5f);
        texte.overflowMode = TextOverflowModes.Overflow;
        texte.GetComponent<Renderer>().sortingOrder = 1;

        so.FindProperty("fondBulle").objectReferenceValue = fond;
        so.ApplyModifiedProperties();
        return true;
    }
}
