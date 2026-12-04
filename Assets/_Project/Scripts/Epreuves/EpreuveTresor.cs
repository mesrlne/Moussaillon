using System.Collections;
using Unity.Netcode;
using UnityEngine;

// Épreuve 3 (logique exécutée sur l'hôte) : le capitaine envoie un joueur à la vigie
// avec la carte, l'autre fouille les cachettes. Le parchemin est dans une cachette tirée au hasard.
public class EpreuveTresor : MonoBehaviour, IEpreuve
{
    enum Etape { Attente, Recherche, Trouve, Rapporte }

    [SerializeField] Capitaine capitaine;
    [SerializeField] Cachette[] cachettes;
    [SerializeField] Transform vigie;
    [SerializeField] Transform pontonRetour;

    [Header("Répliques")]
    [SerializeField, TextArea] string texteSeul = "Il me faut deux moussaillons pour ça !";
    [SerializeField, TextArea] string texteDepart = "Toi, monte à la vigie avec ma carte et guide ton camarade !";
    [SerializeField, TextArea] string texteRecherche = "Alors, ce parchemin ? J'attends !";
    [SerializeField, TextArea] string texteTrouve = "Le parchemin ! Vite, rapportez-le au capitaine !";
    [SerializeField, TextArea] string texteRapporte = "Le mot de passe, « Rhum et tempête » ! Je fais descendre ton camarade.";
    [SerializeField, TextArea] string texteFin = "Bien joué ! Montez à bord, on lève l'ancre !";
    [SerializeField, TextArea] string texteVide = "Rien d'intéressant ici.";

    Etape etape = Etape.Attente;
    Cachette bonneCachette;
    ulong porteur;
    int nbFouilles; // badge "Œil de lynx" : trouvé dès la première fouille

    public bool Terminee => etape == Etape.Rapporte;

    public void ParlerAuCapitaine(ulong clientId)
    {
        switch (etape)
        {
            case Etape.Attente:
                if (NetworkManager.Singleton.ConnectedClientsIds.Count < 2)
                {
                    capitaine.Dire(texteSeul);
                    return;
                }

                porteur = clientId;
                bonneCachette = cachettes[Random.Range(0, cachettes.Length)];
                etape = Etape.Recherche;
                capitaine.Dire(texteDepart);
                StartCoroutine(AttacherApresDiscours());
                break;

            case Etape.Recherche:
                capitaine.Dire(texteRecherche);
                break;

            case Etape.Trouve:
                // Seul celui qui a fouillé peut rapporter le parchemin (l'autre est à la vigie)
                if (clientId == porteur) return;

                etape = Etape.Rapporte;
                capitaine.Dire(texteRapporte);
                Joueur(porteur).Liberer(pontonRetour);
                break;

            case Etape.Rapporte:
                capitaine.Dire(texteFin);
                break;
        }
    }

    public void Fouiller(Cachette cachette)
    {
        if (etape != Etape.Recherche)
        {
            cachette.Dire(texteVide);
            return;
        }

        nbFouilles++;

        if (cachette != bonneCachette)
        {
            cachette.Dire(cachette.ObjetBidon);
            return;
        }

        etape = Etape.Trouve;
        cachette.Dire(texteTrouve);
        cachette.Ramasser();

        if (nbFouilles == 1)
            GestionBadges.Attribuer(Badges.OeilDeLynx);
    }

    // Le joueur monte à la vigie une fois que le capitaine a fini de parler
    IEnumerator AttacherApresDiscours()
    {
        yield return new WaitForSeconds(capitaine.DureeAffichage(texteDepart));

        // Le parchemin a déjà été trouvé pendant le discours : inutile de monter
        if (etape == Etape.Recherche)
            Joueur(porteur).Attacher(vigie);
    }

    AttacheJoueur Joueur(ulong clientId)
    {
        return NetworkManager.Singleton.ConnectedClients[clientId].PlayerObject.GetComponent<AttacheJoueur>();
    }
}
