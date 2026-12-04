using UnityEngine;

// Affiche le joystick là où le doigt gauche s'est posé.
public class JoystickVisuel : MonoBehaviour
{
    [SerializeField] RectTransform fond;
    [SerializeField] RectTransform poignee;

    void Update()
    {
        ControlesJoueur controles = ControlesJoueur.Local;
        bool actif = controles != null && controles.JoystickActif;

        fond.gameObject.SetActive(actif);
        poignee.gameObject.SetActive(actif);
        if (!actif) return;

        fond.position = controles.JoystickCentre;
        poignee.position = controles.JoystickPoignee;
    }
}
