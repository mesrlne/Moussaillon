using TMPro;
using UnityEngine;

// Fenêtre affichée pendant un défi : consigne + compteur.
// Le joueur ne peut plus bouger tant qu'elle est ouverte.
public class PopupDefi : MonoBehaviour
{
    [SerializeField] GameObject fenetre;
    [SerializeField] TMP_Text texteConsigne;
    [SerializeField] TMP_Text texteProgression;
    [SerializeField] DetecteurMouvement detecteur = new DetecteurMouvement();

    public static PopupDefi Instance { get; private set; }

    PanneauDefi panneau;
    int objectif;
    bool envoye;
    bool termine;

    void Awake()
    {
        Instance = this;
        fenetre.SetActive(false);
    }

    void OnDestroy()
    {
        if (Instance == this) Instance = null;
        detecteur.Arreter();
    }

    public void Ouvrir(PanneauDefi nouveauPanneau, int nouvelObjectif)
    {
        panneau = nouveauPanneau;
        objectif = nouvelObjectif;
        envoye = false;
        termine = false;

        texteConsigne.text = string.Format(panneau.Consigne, objectif);
        detecteur.Demarrer();
        fenetre.SetActive(true);
        BloquerJoueur(true);
    }

    // Bouton "Abandonner" (On Click)
    public void Fermer()
    {
        CancelInvoke();
        detecteur.Arreter();
        fenetre.SetActive(false);
        panneau = null;
        BloquerJoueur(false);
    }

    void Update()
    {
        if (panneau == null || termine) return;

        // Réussi par nous ou par l'autre joueur
        if (panneau.Reussi)
        {
            termine = true;
            texteProgression.text = "Réussi !";
            Invoke(nameof(Fermer), 1.5f);
            return;
        }

        detecteur.MettreAJour();

        float progres = panneau.Type switch
        {
            TypeDefi.Sauts => detecteur.Sauts,
            TypeDefi.Secouer => detecteur.Secousses,
            _ => detecteur.TempsImmobile,
        };

        texteProgression.text = panneau.Type == TypeDefi.Immobile
            ? $"{progres:0.0} / {objectif} s"
            : $"{progres} / {objectif}";

        if (progres >= objectif && !envoye)
        {
            envoye = true;
            panneau.Valider();
        }
    }

    void BloquerJoueur(bool bloque)
    {
        if (ControlesJoueur.Local != null)
            ControlesJoueur.Local.Bloque = bloque;
    }
}
