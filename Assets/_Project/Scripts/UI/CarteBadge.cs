using TMPro;
using UnityEngine;
using UnityEngine.UI;

// Une carte de l'écran Badges : grande icône, nom, petite description.
public class CarteBadge : MonoBehaviour
{
    [SerializeField] Image icone;
    [SerializeField] TMP_Text nom;
    [SerializeField] TMP_Text description;

    static readonly Color Verrouille = new Color(0.12f, 0.1f, 0.08f, 0.55f); // silhouette sombre

    public void Remplir(Badges.Badge badge, Sprite image, bool debloque)
    {
        icone.sprite = image;
        icone.color = debloque ? Color.white : Verrouille;

        nom.text = badge.Nom;
        description.text = badge.Description;

        // Pas encore gagné : le texte est un peu effacé
        float alpha = debloque ? 1f : 0.5f;
        nom.alpha = alpha;
        description.alpha = alpha;
    }
}
