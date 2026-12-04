using System;
using System.Collections;
using TMPro;
using Unity.Netcode;
using UnityEngine;

// Personnage qui parle via une bulle au-dessus de sa tête.
// Quand on interagit, il dit sa réplique suivante. D'autres scripts (ex : Quiz)
// peuvent aussi le faire parler avec Dire(). Les deux joueurs voient la même bulle.
public class Pnj : Interactable
{
    [SerializeField] GameObject bulle;
    [SerializeField] TMP_Text texteBulle;
    [SerializeField] SpriteRenderer fondBulle; // fond arrondi qui s'adapte au texte
    [SerializeField, TextArea] string[] repliques;
    [SerializeField] float rayonAccueil = 0f; // distance qui déclenche l'accueil (0 = pas d'accueil)
    [SerializeField] Animator animator;

    [Header("Ordre des épreuves (optionnel)")]
    [SerializeField] GameObject epreuveRequise; // l'objet qui porte le Quiz, l'EpreuveSport...
    [SerializeField, TextArea] string texteTropTot = "Pas si vite ! Terminez d'abord l'épreuve précédente.";

    // Prévient sur l'hôte que l'accueil est fini (ou interrompu)
    public event Action AccueilTermine;
    public bool AUnAccueil => rayonAccueil > 0f;

    int prochaineReplique; // utilisé seulement sur l'hôte
    bool accueilEnCours;   // utilisé seulement sur l'hôte
    bool accueilFait;      // utilisé seulement sur l'hôte

    public override void OnNetworkSpawn()
    {
        bulle.SetActive(false);
    }

    // L'hôte surveille la distance des joueurs : le premier qui s'approche déclenche l'accueil
    void Update()
    {
        if (!IsServer || accueilFait || rayonAccueil <= 0f || !EpreuveRequiseTerminee) return;

        foreach (NetworkClient client in NetworkManager.ConnectedClientsList)
        {
            if (client.PlayerObject == null) continue;

            float distance = Vector3.Distance(transform.position, client.PlayerObject.transform.position);
            if (distance <= rayonAccueil)
            {
                accueilFait = true;
                accueilEnCours = true;
                StartCoroutine(DireAccueil());
                return;
            }
        }
    }

    // Dit toutes les répliques à la suite
    IEnumerator DireAccueil()
    {
        foreach (string replique in repliques)
        {
            DireRpc(replique);
            yield return new WaitForSeconds(DureeAffichage(replique));
        }

        TerminerAccueil();
    }

    void TerminerAccueil()
    {
        accueilEnCours = false;
        AccueilTermine?.Invoke();
    }

    public float DureeAffichage(string texte)
    {
        return 3f + texte.Length * 0.05f;
    }

    bool EpreuveRequiseTerminee
    {
        get
        {
            if (epreuveRequise == null) return true;
            IEpreuve epreuve = epreuveRequise.GetComponent<IEpreuve>();
            return epreuve == null || epreuve.Terminee;
        }
    }

    // À appeler sur l'hôte : si l'épreuve précédente n'est pas finie, le PNJ le dit et refuse
    protected bool VerifierOrdre()
    {
        if (EpreuveRequiseTerminee) return true;

        Dire(texteTropTot);
        return false;
    }

    protected override void SurInteraction(ulong clientId)
    {
        if (!VerifierOrdre() || repliques.Length == 0) return;

        Dire(repliques[prochaineReplique]);
        prochaineReplique = (prochaineReplique + 1) % repliques.Length;
    }

    // À appeler sur l'hôte : le PNJ ne répétera plus que cette réplique
    public void RemplacerRepliques(string replique)
    {
        repliques = new[] { replique };
        prochaineReplique = 0;
    }

    // À appeler sur l'hôte
    public void Dire(string texte)
    {
        if (string.IsNullOrEmpty(texte)) return;

        // Une autre réplique interrompt l'accueil
        if (accueilEnCours)
        {
            StopAllCoroutines();
            TerminerAccueil();
        }

        DireRpc(texte);
    }

    [Rpc(SendTo.Everyone)]
    void DireRpc(string texte)
    {
        texteBulle.text = texte;
        bulle.SetActive(true);
        AjusterFond();
        if (animator != null) animator.SetBool("Parle", true);

        // Temps d'affichage selon la longueur du texte
        CancelInvoke(nameof(CacherBulle));
        Invoke(nameof(CacherBulle), DureeAffichage(texte));
    }

    // Le fond prend la taille du texte, plus une marge
    void AjusterFond()
    {
        if (fondBulle == null) return;

        texteBulle.ForceMeshUpdate();
        Bounds zone = texteBulle.textBounds;
        fondBulle.size = new Vector2(zone.size.x + 0.5f, zone.size.y + 0.4f);
        fondBulle.transform.localPosition = texteBulle.transform.localPosition + new Vector3(zone.center.x, zone.center.y, 0.02f);
    }

    void CacherBulle()
    {
        bulle.SetActive(false);
        if (animator != null) animator.SetBool("Parle", false);
    }

    // À appeler sur l'hôte : joue une animation (trigger de l'Animator) chez tout le monde
    public void Animer(string trigger)
    {
        AnimerRpc(trigger);
    }

    [Rpc(SendTo.Everyone)]
    void AnimerRpc(string trigger)
    {
        if (animator != null) animator.SetTrigger(trigger);
    }
}
