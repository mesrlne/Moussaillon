using TMPro;
using UnityEngine;

// Écran "Badges" du menu : une carte par badge, recréées à chaque ouverture du panneau.
public class ListeBadges : MonoBehaviour
{
    [SerializeField] Transform grille;         // l'objet avec le Grid Layout Group
    [SerializeField] CarteBadge modeleCarte;   // carte désactivée qui sert de modèle
    [SerializeField] Sprite[] icones;          // même ordre que Badges.Liste
    [SerializeField] TMP_Text texteCompteur;

    void OnEnable()
    {
        // On enlève les cartes de la fois précédente (sauf le modèle)
        foreach (Transform enfant in grille)
            if (enfant != modeleCarte.transform)
                Destroy(enfant.gameObject);

        for (int i = 0; i < Badges.Liste.Length; i++)
        {
            Badges.Badge badge = Badges.Liste[i];

            CarteBadge carte = Instantiate(modeleCarte, grille);
            carte.gameObject.SetActive(true);
            carte.Remplir(badge, icones[i], Badges.EstDebloque(badge.Id));
        }

        texteCompteur.text = $"{Badges.NombreDebloques()} / {Badges.Liste.Length} badges";
    }
}
