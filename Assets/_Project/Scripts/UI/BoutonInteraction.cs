using TMPro;
using UnityEngine;

// Quand le joueur vise un objet interactif : un texte près du viseur
// et un bouton rond pour interagir (sur téléphone).
public class BoutonInteraction : MonoBehaviour
{
    [SerializeField] GameObject bouton;
    [SerializeField] TMP_Text texte;

    void Update()
    {
        InteractionJoueur joueur = InteractionJoueur.Local;
        Interactable cible = joueur != null ? joueur.Cible : null;

        bouton.SetActive(cible != null);
        texte.gameObject.SetActive(cible != null);
        if (cible != null)
            texte.text = cible.TexteAction;
    }

    // Bouton (On Click)
    public void Appuyer()
    {
        if (InteractionJoueur.Local != null)
            InteractionJoueur.Local.Interagir();
    }
}
