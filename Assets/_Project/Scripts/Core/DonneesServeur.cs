using System;
using System.Threading.Tasks;
using Unity.Services.RemoteConfig;
using UnityEngine;

// Données d'apprentissage stockées sur le serveur (Unity Remote Config).
// On les modifie depuis le dashboard Unity Cloud, sans refaire de build.
// Si le serveur ne répond pas, le jeu garde les questions écrites dans la scène.
public static class DonneesServeur
{
    const string CleQuiz = "quiz";

    // Remote Config permet de cibler des joueurs selon des attributs : on n'en a pas besoin
    struct AttributsJoueur { }
    struct AttributsApp { }

    [Serializable]
    class DonneesQuiz
    {
        public Quiz.Question[] questions;
    }

    public static Quiz.Question[] Questions { get; private set; }
    public static bool Chargees => Questions != null && Questions.Length > 0;

    // À appeler une fois connecté aux services Unity (après l'authentification)
    public static async Task Charger()
    {
        try
        {
            await RemoteConfigService.Instance.FetchConfigsAsync(new AttributsJoueur(), new AttributsApp());

            string json = RemoteConfigService.Instance.appConfig.GetJson(CleQuiz, "");
            if (string.IsNullOrEmpty(json)) return;

            DonneesQuiz donnees = JsonUtility.FromJson<DonneesQuiz>(json);
            if (donnees != null && donnees.questions != null && donnees.questions.Length > 0)
            {
                Questions = donnees.questions;
                Debug.Log($"[Serveur] {Questions.Length} questions reçues depuis Remote Config");
            }
        }
        catch (Exception e)
        {
            Debug.LogWarning("[Serveur] Questions non reçues, on garde celles de la scène : " + e.Message);
        }
    }
}
