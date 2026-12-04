using Unity.Netcode;
using UnityEngine;

// Base de tout objet avec lequel on peut interagir (buzzer, PNJ...).
// Le joueur appelle Interagir(), la demande part à l'hôte,
// et c'est l'hôte qui exécute SurInteraction().
public abstract class Interactable : NetworkBehaviour
{
    [SerializeField] string texteAction = "Interagir";

    public string TexteAction => texteAction;

    public void Interagir()
    {
        InteragirRpc();
    }

    // RPC : appelé sur un téléphone, exécuté sur l'hôte
    [Rpc(SendTo.Server)]
    void InteragirRpc(RpcParams rpcParams = default)
    {
        SurInteraction(rpcParams.Receive.SenderClientId);
    }

    // Ce que fait l'objet (exécuté sur l'hôte uniquement)
    protected abstract void SurInteraction(ulong clientId);
}
