using Unity.Netcode;
using UnityEngine;

public enum TypeDefi { Sauts, Secouer, Immobile }

// Panneau de l'épreuve 2 : le joueur qui clique reçoit le défi sur son téléphone.
// Quand il le réussit, l'hôte valide le panneau pour les deux joueurs.
public class PanneauDefi : Interactable
{
    [SerializeField] EpreuveSport epreuve;
    [SerializeField] TypeDefi type;
    [SerializeField] int[] objectifs = { 3, 5, 8 }; // Facile, Normal, Pirate
    [SerializeField, TextArea] string consigne = "Fais {0} sauts, moussaillon !"; // {0} = l'objectif
    [SerializeField] GameObject marqueReussi;

    [Header("Pictogramme peint sur le panneau (optionnel)")]
    [SerializeField] SpriteRenderer picto;
    [SerializeField] Sprite pictoAFaire;   // version rouge
    [SerializeField] Sprite pictoReussi;   // version verte

    readonly NetworkVariable<bool> reussi = new NetworkVariable<bool>(false);

    public TypeDefi Type => type;
    public string Consigne => consigne;
    public bool Reussi => reussi.Value;

    public override void OnNetworkSpawn()
    {
        reussi.OnValueChanged += ReussiChange;
        AfficherMarque();
    }

    public override void OnNetworkDespawn()
    {
        reussi.OnValueChanged -= ReussiChange;
    }

    protected override void SurInteraction(ulong clientId)
    {
        if (reussi.Value || !epreuve.Demarree) return;

        // L'hôte choisit l'objectif selon la difficulté, et l'envoie seulement au joueur qui a cliqué
        int objectif = objectifs[(int)Difficulte.Niveau];
        OuvrirDefiRpc(objectif, RpcTarget.Single(clientId, RpcTargetUse.Temp));
    }

    [Rpc(SendTo.SpecifiedInParams)]
    void OuvrirDefiRpc(int objectif, RpcParams rpcParams)
    {
        PopupDefi.Instance.Ouvrir(this, objectif);
    }

    // Appelé par la popup quand le joueur a réussi
    public void Valider()
    {
        ValiderRpc();
    }

    [Rpc(SendTo.Server)]
    void ValiderRpc()
    {
        if (reussi.Value) return;

        reussi.Value = true;
        epreuve.VerifierFin();
    }

    void ReussiChange(bool ancien, bool nouveau)
    {
        AfficherMarque();
    }

    void AfficherMarque()
    {
        if (marqueReussi != null)
            marqueReussi.SetActive(reussi.Value);

        // Rouge tant que le défi est à faire, vert une fois réussi (chez les deux joueurs)
        if (picto != null)
        {
            var sprite = reussi.Value ? pictoReussi : pictoAFaire;
            if (sprite != null) picto.sprite = sprite;
        }
    }
}
