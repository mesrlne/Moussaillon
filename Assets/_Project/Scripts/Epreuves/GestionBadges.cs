using Unity.Netcode;
using UnityEngine;

// Les épreuves (sur l'hôte) signalent les exploits ici.
// Le badge est envoyé aux deux joueurs : chacun le sauvegarde sur son téléphone.
public class GestionBadges : NetworkBehaviour
{
    const float TempsRapide = 600f; // 10 minutes

    static GestionBadges instance;
    float debutPartie; // utilisé seulement sur l'hôte

    public override void OnNetworkSpawn()
    {
        instance = this;
        debutPartie = Time.time;
    }

    public override void OnNetworkDespawn()
    {
        if (instance == this) instance = null;
    }

    // À appeler sur l'hôte
    public static void Attribuer(string id)
    {
        if (instance != null)
            instance.AttribuerRpc(id);
    }

    // À appeler sur l'hôte à la fin du jeu : badges de fin de partie
    public static void FinDePartie()
    {
        if (instance == null) return;

        Attribuer(Badges.Moussaillon);
        if (Difficulte.Niveau == NiveauDifficulte.Pirate)
            Attribuer(Badges.VraiPirate);
        if (Time.time - instance.debutPartie < TempsRapide)
            Attribuer(Badges.Rapide);
    }

    [Rpc(SendTo.Everyone)]
    void AttribuerRpc(string id)
    {
        // Déjà débloqué lors d'une partie précédente : pas de bandeau
        if (!Badges.Debloquer(id)) return;

        if (BandeauBadge.Instance != null)
            BandeauBadge.Instance.Afficher(Badges.Trouver(id));
    }
}
