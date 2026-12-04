using UnityEngine;

// La liste des badges et leur sauvegarde sur le téléphone.
// PlayerPrefs : petit stockage clé/valeur de Unity, conservé même après avoir fermé le jeu.
public static class Badges
{
    public class Badge
    {
        public string Id;
        public string Nom;
        public string Description;

        public Badge(string id, string nom, string description)
        {
            Id = id;
            Nom = nom;
            Description = description;
        }
    }

    public const string PremierDeLaClasse = "premier_classe";
    public const string Athlete = "athlete";
    public const string OeilDeLynx = "oeil_lynx";
    public const string Moussaillon = "moussaillon";
    public const string VraiPirate = "vrai_pirate";
    public const string Rapide = "rapide";

    public static readonly Badge[] Liste =
    {
        new Badge(PremierDeLaClasse, "Premier de la classe", "Réussir le quiz sans aucune erreur"),
        new Badge(Athlete, "Athlète", "Terminer l'épreuve sportive"),
        new Badge(OeilDeLynx, "Œil de lynx", "Trouver le parchemin à la première cachette"),
        new Badge(Moussaillon, "Moussaillon", "Terminer le jeu"),
        new Badge(VraiPirate, "Vrai pirate", "Terminer le jeu en difficulté Pirate"),
        new Badge(Rapide, "Rapide comme le vent", "Terminer le jeu en moins de 10 minutes"),
    };

    public static Badge Trouver(string id)
    {
        foreach (Badge badge in Liste)
            if (badge.Id == id) return badge;
        return null;
    }

    public static bool EstDebloque(string id)
    {
        return PlayerPrefs.GetInt("badge_" + id, 0) == 1;
    }

    // Renvoie true si le badge vient d'être débloqué (false s'il l'était déjà)
    public static bool Debloquer(string id)
    {
        if (EstDebloque(id)) return false;

        PlayerPrefs.SetInt("badge_" + id, 1);
        PlayerPrefs.Save();
        return true;
    }

    public static int NombreDebloques()
    {
        int total = 0;
        foreach (Badge badge in Liste)
            if (EstDebloque(badge.Id)) total++;
        return total;
    }
}
