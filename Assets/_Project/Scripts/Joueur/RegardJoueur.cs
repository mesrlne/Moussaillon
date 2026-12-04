using UnityEngine;

// Gauche/droite : tourne le corps. Haut/bas : incline la tête.
[RequireComponent(typeof(ControlesJoueur))]
public class RegardJoueur : MonoBehaviour
{
    [SerializeField] Transform tete;
    [SerializeField] float sensibilite = 0.1f;
    [SerializeField] float angleMax = 80f;

    ControlesJoueur controles;
    float angleVertical;

    void Awake()
    {
        controles = GetComponent<ControlesJoueur>();
    }

    void Update()
    {
        Vector2 regard = controles.Regard * sensibilite;

        transform.Rotate(0f, regard.x, 0f);

        angleVertical = Mathf.Clamp(angleVertical - regard.y, -angleMax, angleMax);
        tete.localRotation = Quaternion.Euler(angleVertical, 0f, 0f);
    }
}
