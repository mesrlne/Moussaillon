public enum NiveauDifficulte { Facile, Normal, Pirate }

// Difficulté choisie par l'hôte dans le menu.
// Seul l'hôte s'en sert : c'est lui qui calcule les objectifs et valide les épreuves.
public static class Difficulte
{
    public static NiveauDifficulte Niveau { get; set; } = NiveauDifficulte.Normal;

    public static void Suivante()
    {
        Niveau = (NiveauDifficulte)(((int)Niveau + 1) % 3);
    }
}
