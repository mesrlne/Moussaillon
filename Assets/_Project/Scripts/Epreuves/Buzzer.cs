using UnityEngine;

// Buzzer du quiz : quand un joueur appuie, transmet sa réponse au Quiz (sur l'hôte).
public class Buzzer : Interactable
{
    [SerializeField] Quiz quiz;
    [SerializeField] int reponse; // 0 = Vrai, 1 = Faux, ...

    protected override void SurInteraction(ulong clientId)
    {
        quiz.Repondre(reponse);
    }
}
