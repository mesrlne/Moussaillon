using System;
using TMPro;
using Unity.Collections;
using Unity.Netcode;
using UnityEngine;

// Épreuve 1 : les questions s'affichent sur le tableau, on répond avec les buzzers.
// Les questions viennent du serveur (DonneesServeur), sinon de la scène.
// L'hôte vérifie la réponse et diffuse le texte du tableau aux deux joueurs.
public class Quiz : NetworkBehaviour, IEpreuve
{
    [Serializable]
    public class Question
    {
        [TextArea] public string enonce;
        public int bonneReponse; // numéro du buzzer correct (0, 1, ...)
        [TextArea] public string explication; // dite par le professeur après une bonne réponse
    }

    [SerializeField] Question[] questions;
    [SerializeField] TMP_Text texteTableau;
    [SerializeField] TMP_Text texteResultat;
    [SerializeField] Pnj professeur;
    [SerializeField, TextArea] string texteRecommencer = "Faux ! On reprend depuis le début !";
    [SerializeField, TextArea] string messageFin = "Bravo ! Rendez-vous au terrain de sport pour l'épreuve suivante.";

    // NetworkVariable : seul l'hôte la modifie, tout le monde la lit
    readonly NetworkVariable<int> indexQuestion = new NetworkVariable<int>(0);
    readonly NetworkVariable<bool> demarre = new NetworkVariable<bool>(false);
    readonly NetworkVariable<int> nombreQuestions = new NetworkVariable<int>(0);
    readonly NetworkVariable<FixedString512Bytes> enonce = new NetworkVariable<FixedString512Bytes>();
    int erreurs; // utilisé seulement sur l'hôte (badge "Premier de la classe")

    public bool Terminee => indexQuestion.Value >= nombreQuestions.Value;

    public override void OnNetworkSpawn()
    {
        indexQuestion.OnValueChanged += QuestionChangee;
        demarre.OnValueChanged += DemarrageChange;
        enonce.OnValueChanged += EnonceChange;

        if (IsServer)
        {
            // Questions du serveur si on les a reçues, sinon celles de la scène
            if (DonneesServeur.Chargees)
                questions = DonneesServeur.Questions;
            nombreQuestions.Value = questions.Length;
            PublierEnonce();

            // Le quiz attend la fin de l'accueil du professeur, s'il y en a un
            if (professeur != null && professeur.AUnAccueil)
                professeur.AccueilTermine += Demarrer;
            else
                demarre.Value = true;
        }

        texteResultat.text = "";
        AfficherQuestion();
    }

    public override void OnNetworkDespawn()
    {
        indexQuestion.OnValueChanged -= QuestionChangee;
        demarre.OnValueChanged -= DemarrageChange;
        enonce.OnValueChanged -= EnonceChange;

        if (IsServer && professeur != null)
            professeur.AccueilTermine -= Demarrer;
    }

    // Appelé sur l'hôte par un Buzzer
    public void Repondre(int reponse)
    {
        if (!demarre.Value || Terminee) return;

        bool correct = reponse == questions[indexQuestion.Value].bonneReponse;
        AfficherResultatRpc(correct);

        if (!correct)
        {
            erreurs++;
            if (professeur != null) professeur.Animer("Rire");

            // Difficulté Pirate : une erreur et on recommence à la première question
            if (Difficulte.Niveau == NiveauDifficulte.Pirate && indexQuestion.Value > 0)
            {
                indexQuestion.Value = 0;
                PublierEnonce();
                if (professeur != null) professeur.Dire(texteRecommencer);
            }
            return;
        }

        if (professeur != null)
        {
            professeur.Dire(questions[indexQuestion.Value].explication);
            professeur.Animer("Montrer");
        }

        indexQuestion.Value++;
        PublierEnonce();

        if (Terminee && erreurs == 0)
            GestionBadges.Attribuer(Badges.PremierDeLaClasse);

        // Après la dernière question, le professeur indique l'épreuve suivante
        if (Terminee)
            Invoke(nameof(AnnoncerFin), 6f);
    }

    void AnnoncerFin()
    {
        if (professeur == null) return;

        professeur.RemplacerRepliques(messageFin);
        professeur.Dire(messageFin);
    }

    // RPC : envoyé par l'hôte, exécuté chez tout le monde
    [Rpc(SendTo.Everyone)]
    void AfficherResultatRpc(bool correct)
    {
        texteResultat.text = correct ? "Bonne réponse !" : "Mauvaise réponse...";
        texteResultat.color = correct ? Color.green : Color.red;

        CancelInvoke(nameof(EffacerResultat));
        Invoke(nameof(EffacerResultat), 2f);
    }

    void EffacerResultat()
    {
        texteResultat.text = "";
    }

    void Demarrer()
    {
        demarre.Value = true;
    }

    void DemarrageChange(bool ancien, bool nouveau)
    {
        AfficherQuestion();
    }

    void QuestionChangee(int ancien, int nouveau)
    {
        AfficherQuestion();
    }

    void EnonceChange(FixedString512Bytes ancien, FixedString512Bytes nouveau)
    {
        AfficherQuestion();
    }

    // Sur l'hôte : le texte de la question en cours est envoyé aux deux joueurs
    void PublierEnonce()
    {
        string texte = Terminee ? "" : questions[indexQuestion.Value].enonce;
        if (texte.Length > 250) texte = texte.Substring(0, 250); // limite de taille du FixedString
        enonce.Value = texte;
    }

    void AfficherQuestion()
    {
        if (!demarre.Value)
        {
            texteTableau.text = "";
            return;
        }

        texteTableau.text = Terminee
            ? "Bravo moussaillons !\nÉpreuve réussie."
            : enonce.Value.ToString();
    }
}
