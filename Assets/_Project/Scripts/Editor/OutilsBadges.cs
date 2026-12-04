using UnityEditor;
using UnityEngine;

// Pour tester : remet tous les badges à zéro sur ce Mac.
public static class OutilsBadges
{
    [MenuItem("Moussaillon/Badges/Réinitialiser les badges")]
    static void Reinitialiser()
    {
        foreach (Badges.Badge badge in Badges.Liste)
            PlayerPrefs.DeleteKey("badge_" + badge.Id);
        PlayerPrefs.Save();
        Debug.Log("[Badges] Tous les badges ont été réinitialisés.");
    }
}
