using TMPro;
using Unity.Netcode;
using UnityEngine;

// Affiche le code de la partie chez l'hôte, pour le dicter à l'autre joueur.
[RequireComponent(typeof(TMP_Text))]
public class AffichageCodePartie : MonoBehaviour
{
    void Start()
    {
        bool estHote = NetworkManager.Singleton != null && NetworkManager.Singleton.IsHost;
        GetComponent<TMP_Text>().text = estHote ? "Code : " + MenuReseau.CodePartie : "";
    }
}
