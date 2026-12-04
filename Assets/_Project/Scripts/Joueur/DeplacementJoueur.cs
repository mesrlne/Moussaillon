using UnityEngine;

[RequireComponent(typeof(CharacterController))]
[RequireComponent(typeof(ControlesJoueur))]
public class DeplacementJoueur : MonoBehaviour
{
    [SerializeField] float vitesse = 4f;
    [SerializeField] float gravite = -20f;

    CharacterController controleur;
    ControlesJoueur controles;
    float vitesseVerticale;

    void Awake()
    {
        controleur = GetComponent<CharacterController>();
        controles = GetComponent<ControlesJoueur>();
    }

    void Update()
    {
        Vector2 entree = Vector2.ClampMagnitude(controles.Deplacement, 1f);
        Vector3 mouvement = (transform.right * entree.x + transform.forward * entree.y) * vitesse;

        if (controleur.isGrounded && vitesseVerticale < 0f)
            vitesseVerticale = -2f; // reste collé au sol
        vitesseVerticale += gravite * Time.deltaTime;
        mouvement.y = vitesseVerticale;

        controleur.Move(mouvement * Time.deltaTime);
    }
}
