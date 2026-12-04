using UnityEngine;

// Épreuve 2 : les panneaux s'activent après l'intro du guide.
// Quand tous sont réussis, le guide indique la suite (logique exécutée sur l'hôte).
public class EpreuveSport : MonoBehaviour, IEpreuve
{
    [SerializeField] PanneauDefi[] panneaux;
    [SerializeField] Pnj guide;
    [SerializeField, TextArea] string messageFin = "Bravo ! Prochaine épreuve : ...";

    public bool Demarree { get; private set; }

    public bool Terminee
    {
        get
        {
            foreach (PanneauDefi panneau in panneaux)
                if (!panneau.Reussi) return false;
            return true;
        }
    }

    void Start()
    {
        if (guide != null && guide.AUnAccueil)
            guide.AccueilTermine += Demarrer;
        else
            Demarree = true;
    }

    void OnDestroy()
    {
        if (guide != null)
            guide.AccueilTermine -= Demarrer;
    }

    void Demarrer()
    {
        Demarree = true;
    }

    public void VerifierFin()
    {
        foreach (PanneauDefi panneau in panneaux)
            if (!panneau.Reussi) return;

        if (guide != null)
            guide.RemplacerRepliques(messageFin);

        GestionBadges.Attribuer(Badges.Athlete);
    }
}
