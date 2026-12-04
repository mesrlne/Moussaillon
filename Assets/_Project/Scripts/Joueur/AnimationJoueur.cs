using Unity.Netcode;
using UnityEngine;
using UnityEngine.Rendering;

// Anime le modèle du moussaillon d'après le déplacement réel du joueur.
// La vitesse est mesurée à partir de la position : ça marche aussi pour l'autre
// joueur, qui est simplement déplacé par le NetworkTransform.
// - Notre propre modèle n'est pas affiché (vue FPS), seule son ombre reste.
// - La ceinture de tissu prend une couleur différente pour chaque joueur.
public class AnimationJoueur : NetworkBehaviour
{
    [SerializeField] Animator animator;
    [SerializeField] float lissage = 0.12f;
    [SerializeField] string nomMateriauFoulard = "MoussaillonTissu";
    [SerializeField] Color[] couleursFoulard =
    {
        new Color(0.62f, 0.14f, 0.10f), // hôte : rouge
        new Color(0.16f, 0.33f, 0.62f), // 2e joueur : bleu
    };

    static readonly int ParamVitesse = Animator.StringToHash("Vitesse");
    static readonly int ParamSens = Animator.StringToHash("Sens");
    static readonly int IdCouleur = Shader.PropertyToID("_BaseColor");

    Vector3 positionPrecedente;

    public override void OnNetworkSpawn()
    {
        positionPrecedente = transform.position;
        if (animator == null) return;

        foreach (var rendu in animator.GetComponentsInChildren<Renderer>(true))
        {
            // Vue FPS : on ne voit pas son propre corps, mais il garde son ombre
            if (IsOwner) rendu.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
            ColorierFoulard(rendu);
        }
    }

    void ColorierFoulard(Renderer rendu)
    {
        var materiaux = rendu.sharedMaterials;
        for (int i = 0; i < materiaux.Length; i++)
        {
            if (materiaux[i] == null || !materiaux[i].name.StartsWith(nomMateriauFoulard)) continue;
            var bloc = new MaterialPropertyBlock();
            rendu.GetPropertyBlock(bloc, i);
            bloc.SetColor(IdCouleur, couleursFoulard[(int)(OwnerClientId % (ulong)couleursFoulard.Length)]);
            rendu.SetPropertyBlock(bloc, i);
        }
    }

    void Update()
    {
        if (animator == null || Time.deltaTime <= 0f) return;

        Vector3 deplacement = transform.position - positionPrecedente;
        positionPrecedente = transform.position;
        deplacement.y = 0f;
        if (deplacement.sqrMagnitude > 4f) deplacement = Vector3.zero; // téléportation (spawn)

        Vector3 local = transform.InverseTransformDirection(deplacement / Time.deltaTime);
        float vitesse = local.magnitude;
        if (vitesse < 0.05f) vitesse = 0f;

        animator.SetFloat(ParamVitesse, vitesse, lissage, Time.deltaTime);
        animator.SetFloat(ParamSens, local.z < -0.1f ? -1f : 1f);
    }
}
