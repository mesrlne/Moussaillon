using System.Collections;
using Unity.Netcode;
using UnityEngine;

// Fin du jeu : quand l'épreuve 3 est réussie, on embarque.
// Chez les deux joueurs : une caméra suit le bateau qui part au large, puis l'écran de fin.
public class FinDuJeu : Interactable
{
    [SerializeField] EpreuveTresor epreuve;
    [SerializeField] Pnj capitaine;
    [SerializeField, TextArea] string textePasPret = "Pas si vite ! Il me faut d'abord le mot de passe.";

    [Header("Cinématique")]
    [SerializeField] Transform bateau;
    [SerializeField] Transform destinationBateau;
    [SerializeField] GameObject figurants;
    [SerializeField] Camera cameraFin;
    [SerializeField] Transform cameraDepart;
    [SerializeField] Transform cameraArrivee;
    [SerializeField] float duree = 12f;

    [Header("Interface")]
    [SerializeField] GameObject[] interfaceACacher;
    [SerializeField] GameObject ecranFin;

    bool lancee; // utilisé seulement sur l'hôte

    public override void OnNetworkSpawn()
    {
        figurants.SetActive(false);
        cameraFin.gameObject.SetActive(false);
        ecranFin.SetActive(false);
    }

    protected override void SurInteraction(ulong clientId)
    {
        if (lancee) return;

        if (!epreuve.Terminee)
        {
            capitaine.Dire(textePasPret);
            return;
        }

        lancee = true;
        LancerFinRpc();
        GestionBadges.FinDePartie();
    }

    [Rpc(SendTo.Everyone)]
    void LancerFinRpc()
    {
        SurveillanceConnexion.FinDuJeu = true;
        StartCoroutine(Cinematique());
    }

    IEnumerator Cinematique()
    {
        // Plus de contrôles ni d'interface de jeu
        if (ControlesJoueur.Local != null) ControlesJoueur.Local.Bloque = true;
        foreach (GameObject element in interfaceACacher)
            element.SetActive(false);

        // Les vrais joueurs disparaissent, les figurants apparaissent sur le pont
        foreach (AnimationJoueur joueur in FindObjectsByType<AnimationJoueur>(FindObjectsSortMode.None))
            foreach (Renderer rendu in joueur.GetComponentsInChildren<Renderer>())
                rendu.enabled = false;
        figurants.SetActive(true);
        cameraFin.gameObject.SetActive(true);

        // Chaque joueur anime le bateau de son côté : même départ, même trajet, même durée
        Vector3 departBateau = bateau.position;
        float temps = 0f;
        while (temps < duree)
        {
            temps += Time.deltaTime;
            float avancement = Mathf.SmoothStep(0f, 1f, temps / duree);

            bateau.position = Vector3.Lerp(departBateau, destinationBateau.position, avancement);
            cameraFin.transform.position = Vector3.Lerp(cameraDepart.position, cameraArrivee.position, avancement);
            cameraFin.transform.LookAt(bateau);
            yield return null;
        }

        ecranFin.SetActive(true);
    }

    // Bouton "Retour au menu" (On Click)
    public void RetourMenu()
    {
        NetworkManager.Singleton.Shutdown();
    }
}
