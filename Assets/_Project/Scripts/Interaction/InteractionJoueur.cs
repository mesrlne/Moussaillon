using UnityEngine;

// Cherche l'objet interactif visé par la caméra et déclenche l'interaction.
[RequireComponent(typeof(ControlesJoueur))]
public class InteractionJoueur : MonoBehaviour
{
    [SerializeField] float portee = 4f;
    [SerializeField] float rayonVisee = 0.4f;

    public static InteractionJoueur Local { get; private set; }
    public Interactable Cible { get; private set; }

    ControlesJoueur controles;
    Transform cam;

    void Awake()
    {
        controles = GetComponent<ControlesJoueur>();
        cam = GetComponentInChildren<Camera>(true).transform;
    }

    void OnEnable()
    {
        Local = this;
    }

    void OnDisable()
    {
        if (Local == this) Local = null;
        Cible = null;
    }

    void Update()
    {
        Cible = null;
        if (controles.Bloque || controles.Attache) return;

        Cible = ChercherCible();

        if (controles.InteragirAppuye)
            Interagir();
    }

    Interactable ChercherCible()
    {
        // 1) Rayon fin, droit devant : si on vise pile l'objet, c'est lui
        float limite = portee;
        if (Physics.Raycast(cam.position, cam.forward, out RaycastHit impact, portee))
        {
            Interactable visee = impact.collider.GetComponentInParent<Interactable>();
            if (visee != null) return visee;

            // On ne cherchera pas plus loin que le premier obstacle (pas à travers les murs)
            limite = impact.distance + 0.5f;
        }

        // 2) Rayon épais : l'objet interactif le plus proche autour de la visée
        Interactable plusProche = null;
        float distanceMin = float.MaxValue;
        foreach (RaycastHit touche in Physics.SphereCastAll(cam.position, rayonVisee, cam.forward, limite))
        {
            Interactable objet = touche.collider.GetComponentInParent<Interactable>();
            if (objet != null && touche.distance < distanceMin)
            {
                plusProche = objet;
                distanceMin = touche.distance;
            }
        }
        return plusProche;
    }

    public void Interagir()
    {
        if (Cible != null)
            Cible.Interagir();
    }
}
