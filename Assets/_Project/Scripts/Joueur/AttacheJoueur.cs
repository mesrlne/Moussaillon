using Unity.Netcode;
using Unity.Netcode.Components;
using UnityEngine;

// Épreuve 3 : le joueur qui reçoit la carte est envoyé à la vigie.
// Il peut regarder autour de lui mais plus marcher, et tient la carte en main.
public class AttacheJoueur : NetworkBehaviour
{
    [SerializeField] GameObject carteEnMain;

    public override void OnNetworkSpawn()
    {
        carteEnMain.SetActive(false);
    }

    // À appeler sur l'hôte
    public void Attacher(Transform point)
    {
        DeplacerRpc(point.position, point.eulerAngles.y, true);
    }

    public void Liberer(Transform point)
    {
        DeplacerRpc(point.position, point.eulerAngles.y, false);
    }

    // Exécuté sur le téléphone du joueur concerné : c'est lui qui gère sa position
    [Rpc(SendTo.Owner)]
    void DeplacerRpc(Vector3 position, float angleY, bool attache)
    {
        CharacterController controleur = GetComponent<CharacterController>();

        controleur.enabled = false;
        GetComponent<NetworkTransform>().Teleport(position, Quaternion.Euler(0f, angleY, 0f), transform.localScale);
        Physics.SyncTransforms();
        controleur.enabled = !attache;

        // Plus de déplacement ni de gravité là-haut, mais le regard reste libre
        GetComponent<DeplacementJoueur>().enabled = !attache;
        GetComponent<ControlesJoueur>().Attache = attache;
        carteEnMain.SetActive(attache);
    }
}
