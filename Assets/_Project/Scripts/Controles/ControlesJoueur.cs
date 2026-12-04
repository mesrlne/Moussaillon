using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.EnhancedTouch;
using Touch = UnityEngine.InputSystem.EnhancedTouch.Touch;
using TouchPhase = UnityEngine.InputSystem.TouchPhase;

// Seul script qui sait d'où viennent les commandes (clavier/souris, tactile).
[DefaultExecutionOrder(-100)]
public class ControlesJoueur : MonoBehaviour
{
    [SerializeField] float tailleJoystick = 0.12f; // rayon, en proportion de la hauteur de l'écran
    [SerializeField] float sensibiliteTactile = 1f;

    // Le joueur local (static = une seule valeur partagée par tout le jeu)
    public static ControlesJoueur Local { get; private set; }

    public Vector2 Deplacement { get; private set; }
    public Vector2 Regard { get; private set; }
    public bool InteragirAppuye { get; private set; } // touche E (sur téléphone : bouton à l'écran)

    // Pour l'affichage du joystick (en pixels écran)
    public bool JoystickActif { get; private set; }
    public Vector2 JoystickCentre { get; private set; }
    public Vector2 JoystickPoignee { get; private set; }

    // Bloqué (popup ouverte) : plus de mouvement, et la souris est libérée pour cliquer
    public bool Bloque
    {
        get => bloque;
        set
        {
            bloque = value;
            if (!Application.isMobilePlatform)
                Cursor.lockState = value ? CursorLockMode.None : CursorLockMode.Locked;
        }
    }

    // Attaché (vigie) : peut regarder autour de lui, mais ni marcher ni interagir
    public bool Attache { get; set; }

    bool bloque;
    InputAction actionDeplacement;
    InputAction actionRegard;
    InputAction actionInteragir;
    int doigtGauche = -1; // -1 = aucun doigt
    int doigtDroit = -1;
    readonly List<RaycastResult> resultatsInterface = new List<RaycastResult>();

    void Awake()
    {
        actionDeplacement = InputSystem.actions.FindAction("Player/Move");
        actionRegard = InputSystem.actions.FindAction("Player/Look");
        actionInteragir = InputSystem.actions.FindAction("Player/Interact");
    }

    void OnEnable()
    {
        Local = this;
        EnhancedTouchSupport.Enable();
        if (!Application.isMobilePlatform)
            Cursor.lockState = CursorLockMode.Locked;
    }

    void OnDisable()
    {
        if (Local == this) Local = null;
        EnhancedTouchSupport.Disable();
        Cursor.lockState = CursorLockMode.None;
    }

    void Update()
    {
        if (bloque)
        {
            Deplacement = Vector2.zero;
            Regard = Vector2.zero;
            InteragirAppuye = false;
            JoystickActif = false;
            doigtGauche = -1;
            doigtDroit = -1;
            return;
        }

        InteragirAppuye = actionInteragir.WasPressedThisFrame();

        if (Touchscreen.current != null)
        {
            LireTactile();
        }
        else
        {
            Deplacement = actionDeplacement.ReadValue<Vector2>();
            Regard = actionRegard.ReadValue<Vector2>();
        }

        if (Attache)
        {
            Deplacement = Vector2.zero;
            JoystickActif = false;
            InteragirAppuye = false;
        }
    }

    void LireTactile()
    {
        Deplacement = Vector2.zero;
        Regard = Vector2.zero;
        JoystickActif = false;

        foreach (Touch doigt in Touch.activeTouches)
        {
            int id = doigt.finger.index;
            bool aGauche = doigt.startScreenPosition.x < Screen.width / 2f;
            bool fini = doigt.phase == TouchPhase.Ended || doigt.phase == TouchPhase.Canceled;

            // Un nouveau doigt prend le côté où il s'est posé, si ce côté est libre
            // (sauf s'il appuie sur un bouton : il ne doit pas faire bouger la vue)
            if (doigt.phase == TouchPhase.Began && !EstSurInterface(doigt.screenPosition))
            {
                if (aGauche && doigtGauche == -1) doigtGauche = id;
                if (!aGauche && doigtDroit == -1) doigtDroit = id;
            }

            if (id == doigtGauche)
            {
                if (fini) { doigtGauche = -1; continue; }

                float rayon = Screen.height * tailleJoystick;
                Vector2 ecart = doigt.screenPosition - doigt.startScreenPosition;
                Deplacement = Vector2.ClampMagnitude(ecart / rayon, 1f);

                JoystickActif = true;
                JoystickCentre = doigt.startScreenPosition;
                JoystickPoignee = JoystickCentre + Deplacement * rayon;
            }
            else if (id == doigtDroit)
            {
                if (fini) { doigtDroit = -1; continue; }

                // Ramené à un écran de 1080 px de haut : même ressenti sur tous les téléphones
                Regard = doigt.delta * (1080f / Screen.height) * sensibiliteTactile;
            }
        }
    }

    bool EstSurInterface(Vector2 positionEcran)
    {
        if (EventSystem.current == null) return false;

        PointerEventData pointeur = new PointerEventData(EventSystem.current) { position = positionEcran };
        EventSystem.current.RaycastAll(pointeur, resultatsInterface);
        return resultatsInterface.Count > 0;
    }
}
