using UnityEngine;

// Oriente l'objet (ex : bulle de dialogue) pour qu'il soit toujours face à la caméra.
public class FaceCamera : MonoBehaviour
{
    void LateUpdate()
    {
        if (Camera.main != null)
            transform.forward = Camera.main.transform.forward;
    }
}
