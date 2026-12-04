using System.Linq;
using Unity.Netcode;
using Unity.Services.Multiplayer;
using UnityEngine;
using UnityEngine.SceneManagement;

// À placer sur le NetworkManager.
// Si la partie s'arrête (hôte parti, réseau coupé), on quitte la session
// et on revient proprement au menu avec un message.
public class SurveillanceConnexion : MonoBehaviour
{
    public static string Message { get; set; }
    public static bool FinDuJeu { get; set; } // partie terminée normalement

    bool fermeture;

    void Start()
    {
        // L'écran ne se met pas en veille pendant la partie (sinon le téléphone se déconnecte)
        Screen.sleepTimeout = SleepTimeout.NeverSleep;
        NetworkManager.Singleton.OnClientStopped += PartieArretee;
    }

    void OnApplicationQuit()
    {
        fermeture = true;
    }

    async void PartieArretee(bool etaitHote)
    {
        if (fermeture || !Application.isPlaying) return;

        Message = FinDuJeu ? "Merci d'avoir joué, moussaillons !" : "Connexion perdue.";
        FinDuJeu = false;

        // Quitter la session, sinon on reste "déjà inscrit" dedans
        foreach (ISession session in MultiplayerService.Instance.Sessions.Values.ToList())
        {
            try { await session.LeaveAsync(); }
            catch { /* session déjà fermée */ }
        }

        // On a arrêté le Play dans l'éditeur pendant l'attente : rien à charger
        if (!Application.isPlaying) return;

        // Le menu contient un NetworkManager neuf : on détruit l'ancien
        SceneManager.LoadScene("01_Menu");
        Destroy(gameObject);
    }
}
