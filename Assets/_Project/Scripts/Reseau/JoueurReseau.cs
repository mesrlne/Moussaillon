using Unity.Netcode;
using UnityEngine;

// Active contrôles et caméra uniquement sur NOTRE joueur.
// L'autre joueur reste une simple copie déplacée par le réseau.
public class JoueurReseau : NetworkBehaviour
{
    public override void OnNetworkSpawn()
    {
        if (IsOwner)
            PlacerAuSpawn();

        GetComponent<ControlesJoueur>().enabled = IsOwner;
        GetComponent<DeplacementJoueur>().enabled = IsOwner;
        GetComponent<RegardJoueur>().enabled = IsOwner;
        GetComponent<InteractionJoueur>().enabled = IsOwner;
        GetComponentInChildren<Camera>(true).enabled = IsOwner;
        GetComponentInChildren<AudioListener>(true).enabled = IsOwner;
    }

    void PlacerAuSpawn()
    {
        // Hôte = client 0 -> SpawnPoint_1, client 1 -> SpawnPoint_2
        GameObject point = GameObject.Find("SpawnPoint_" + (OwnerClientId % 2 + 1));
        if (point == null) return;

        // On ne garde que l'orientation horizontale : le joueur doit rester bien droit
        Quaternion orientation = Quaternion.Euler(0f, point.transform.eulerAngles.y, 0f);
        transform.SetPositionAndRotation(point.transform.position, orientation);
        Physics.SyncTransforms(); // sinon le CharacterController ignore la téléportation
    }
}
