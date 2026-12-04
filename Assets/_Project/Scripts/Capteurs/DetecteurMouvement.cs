using System;
using UnityEngine;
using UnityEngine.InputSystem;

// Reconnaît des gestes avec l'accéléromètre du téléphone.
// Valeurs en g : téléphone immobile = 1, en l'air pendant un saut = presque 0.
// Sans accéléromètre (Mac), la touche Espace simule le geste.
[Serializable]
public class DetecteurMouvement
{
    [SerializeField] float seuilChute = 0.5f;
    [SerializeField] float seuilAtterrissage = 1.8f;
    [SerializeField] float seuilSecousse = 2.2f;
    [SerializeField] float toleranceImmobile = 0.08f;

    public int Sauts { get; private set; }
    public int Secousses { get; private set; }
    public float TempsImmobile { get; private set; }

    float derniereChute = -10f;
    float dernierSaut = -10f;
    float derniereSecousse = -10f;
    Vector3 reference;

    Accelerometer Capteur => Accelerometer.current;

    public void Demarrer()
    {
        Sauts = 0;
        Secousses = 0;
        TempsImmobile = 0f;

        if (Capteur != null)
        {
            InputSystem.EnableDevice(Capteur);
            reference = Capteur.acceleration.ReadValue();
        }
    }

    public void Arreter()
    {
        if (Capteur != null)
            InputSystem.DisableDevice(Capteur);
    }

    public void MettreAJour()
    {
        if (Capteur == null)
        {
            Simuler();
            return;
        }

        Vector3 acceleration = Capteur.acceleration.ReadValue();
        float force = acceleration.magnitude;
        float t = Time.time;

        // Saut : un moment en l'air (force presque nulle), puis le choc de l'atterrissage
        if (force < seuilChute)
            derniereChute = t;
        if (force > seuilAtterrissage && t - derniereChute < 0.5f && t - dernierSaut > 0.5f)
        {
            Sauts++;
            dernierSaut = t;
        }

        // Secousse : un pic de force
        if (force > seuilSecousse && t - derniereSecousse > 0.25f)
        {
            Secousses++;
            derniereSecousse = t;
        }

        // Immobile : l'accélération ne bouge presque pas
        if (Vector3.Distance(acceleration, reference) < toleranceImmobile)
        {
            TempsImmobile += Time.deltaTime;
        }
        else
        {
            TempsImmobile = 0f;
            reference = acceleration;
        }
    }

    void Simuler()
    {
        Keyboard clavier = Keyboard.current;
        if (clavier == null) return;

        if (clavier.spaceKey.wasPressedThisFrame)
        {
            Sauts++;
            Secousses++;
        }

        TempsImmobile = clavier.spaceKey.isPressed ? TempsImmobile + Time.deltaTime : 0f;
    }
}
