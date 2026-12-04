using System;
using TMPro;
using Unity.Netcode;
using Unity.Services.Authentication;
using Unity.Services.Core;
using Unity.Services.Multiplayer;
using UnityEngine;
using UnityEngine.SceneManagement;

// Menu de connexion : créer une partie (génère un code) ou rejoindre avec un code.
// Le Relay de Unity relie les deux téléphones, même sur des réseaux différents.
public class MenuReseau : MonoBehaviour
{
    const string SceneJeu = "02_Ile";

    // static : reste accessible depuis la scène de jeu pour afficher le code
    public static string CodePartie { get; private set; }

    [SerializeField] GameObject panneauAccueil;   // Créer / Rejoindre une partie
    [SerializeField] GameObject panneauRejoindre; // champ du code / Rejoindre la partie / Retour
    [SerializeField] GameObject panneauCredits;
    [SerializeField] GameObject panneauBadges;
    [SerializeField] TMP_InputField champCode;
    [SerializeField] TMP_Text texteStatut;
    [SerializeField] TMP_Text texteDifficulte; // texte du bouton de difficulté

    async void Start()
    {
        AfficherPanneau(panneauAccueil);
        AfficherDifficulte();
        texteStatut.text = "Connexion aux services...";

        try
        {
            if (UnityServices.State == ServicesInitializationState.Uninitialized)
            {
                var options = new InitializationOptions();
#if UNITY_EDITOR
                // Chaque fenêtre de l'éditeur doit être un joueur différent
                options.SetProfile("Editeur" + UnityEngine.Random.Range(0, 100000));
#endif
                await UnityServices.InitializeAsync(options);
            }

            if (!AuthenticationService.Instance.IsSignedIn)
                await AuthenticationService.Instance.SignInAnonymouslyAsync();

            // Données d'apprentissage (questions du quiz) depuis le serveur
            await DonneesServeur.Charger();

            // Message éventuel après une déconnexion
            texteStatut.text = SurveillanceConnexion.Message ?? "";
            SurveillanceConnexion.Message = null;
        }
        catch (Exception e)
        {
            texteStatut.text = "Erreur : " + e.Message;
        }
    }

    // Bouton "Créer une partie"
    public async void CreerPartie()
    {
        texteStatut.text = "Création de la partie...";

        try
        {
            var options = new SessionOptions { MaxPlayers = 2 }.WithRelayNetwork();
            ISession session = await MultiplayerService.Instance.CreateSessionAsync(options);
            CodePartie = session.Code;

            // L'hôte charge l'île ; le client la chargera automatiquement en rejoignant
            NetworkManager.Singleton.SceneManager.LoadScene(SceneJeu, LoadSceneMode.Single);
        }
        catch (Exception e)
        {
            texteStatut.text = "Erreur : " + e.Message;
        }
    }

    // Bouton "Rejoindre une partie"
    public void AfficherRejoindre()
    {
        AfficherPanneau(panneauRejoindre);
    }

    // Bouton de difficulté : Facile -> Normal -> Pirate -> Facile...
    public void ChangerDifficulte()
    {
        Difficulte.Suivante();
        AfficherDifficulte();
    }

    void AfficherDifficulte()
    {
        if (texteDifficulte != null)
            texteDifficulte.text = "Difficulté : " + Difficulte.Niveau;
    }

    // Bouton "Badges"
    public void AfficherBadges()
    {
        AfficherPanneau(panneauBadges);
    }

    // Bouton "Crédits"
    public void AfficherCredits()
    {
        AfficherPanneau(panneauCredits);
    }

    // Bouton "Retour"
    public void Retour()
    {
        AfficherPanneau(panneauAccueil);
    }

    void AfficherPanneau(GameObject panneau)
    {
        panneauAccueil.SetActive(panneau == panneauAccueil);
        panneauRejoindre.SetActive(panneau == panneauRejoindre);
        if (panneauCredits != null) panneauCredits.SetActive(panneau == panneauCredits);
        if (panneauBadges != null) panneauBadges.SetActive(panneau == panneauBadges);
        texteStatut.text = "";
    }

    // Bouton "Rejoindre la partie"
    public async void Rejoindre()
    {
        string code = champCode.text.Trim().ToUpper();
        if (code == "") return;

        texteStatut.text = "Connexion...";

        try
        {
            await MultiplayerService.Instance.JoinSessionByCodeAsync(code);
            CodePartie = code;
        }
        catch (Exception e)
        {
            texteStatut.text = "Erreur : " + e.Message;
        }
    }
}
