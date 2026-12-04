using UnityEngine;

// PNJ du port : garde l'accueil et la bulle de Pnj,
// mais quand on lui parle, c'est l'épreuve qui décide de ce qu'il répond.
public class Capitaine : Pnj
{
    [SerializeField] EpreuveTresor epreuve;

    protected override void SurInteraction(ulong clientId)
    {
        if (!VerifierOrdre()) return;

        epreuve.ParlerAuCapitaine(clientId);
    }
}
