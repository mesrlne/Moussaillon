// Ce que toutes les épreuves savent dire : "suis-je terminée ?"
// Sert à bloquer l'ordre : un PNJ attend que l'épreuve précédente soit réussie.
public interface IEpreuve
{
    bool Terminee { get; }
}
