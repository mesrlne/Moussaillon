using Unity.Netcode;
using UnityEngine;

// Une des cachettes de la carte. Elle "parle" avec une bulle, comme un PNJ,
// pour dire ce qu'on y trouve.
public class Cachette : Pnj
{
    [SerializeField] EpreuveTresor epreuve;
    [SerializeField, TextArea] string objetBidon = "Une vieille botte... rien d'autre.";
    [SerializeField] GameObject objet; // le parchemin 3D

    public string ObjetBidon => objetBidon;

    protected override void SurInteraction(ulong clientId)
    {
        epreuve.Fouiller(this);
    }

    // À appeler sur l'hôte : le parchemin disparaît chez les deux joueurs (la bulle reste)
    public void Ramasser()
    {
        RamasserRpc();
    }

    [Rpc(SendTo.Everyone)]
    void RamasserRpc()
    {
        if (objet != null) objet.SetActive(false);
        GetComponent<Collider>().enabled = false;
    }
}
