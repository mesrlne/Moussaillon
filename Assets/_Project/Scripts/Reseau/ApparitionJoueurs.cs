using Unity.Netcode;
using UnityEngine;

// Dans la scène de jeu : l'hôte crée un Joueur pour chaque client connecté
// (lui-même au chargement, puis l'autre joueur quand il arrive).
public class ApparitionJoueurs : MonoBehaviour
{
    [SerializeField] NetworkObject prefabJoueur;

    void Start()
    {
        NetworkManager reseau = NetworkManager.Singleton;
        if (reseau == null || !reseau.IsServer) return;

        foreach (ulong id in reseau.ConnectedClientsIds)
            FaireApparaitre(id);

        reseau.OnClientConnectedCallback += FaireApparaitre;
    }

    void OnDestroy()
    {
        if (NetworkManager.Singleton != null)
            NetworkManager.Singleton.OnClientConnectedCallback -= FaireApparaitre;
    }

    void FaireApparaitre(ulong clientId)
    {
        NetworkObject joueur = Instantiate(prefabJoueur);
        joueur.SpawnAsPlayerObject(clientId, true);
    }
}
