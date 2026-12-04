using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

// Bandeau en haut de l'écran quand un badge est débloqué : grande icône, nom, description.
// Si plusieurs badges arrivent en même temps (fin du jeu), ils s'affichent l'un après l'autre.
public class BandeauBadge : MonoBehaviour
{
    [SerializeField] GameObject bandeau;
    [SerializeField] Image icone;
    [SerializeField] TMP_Text texte;
    [SerializeField] Sprite[] icones; // même ordre que Badges.Liste
    [SerializeField] float duree = 3f;

    public static BandeauBadge Instance { get; private set; }

    readonly Queue<Badges.Badge> fileAttente = new Queue<Badges.Badge>();
    bool enCours;

    void Awake()
    {
        Instance = this;
        bandeau.SetActive(false);
    }

    void OnDestroy()
    {
        if (Instance == this) Instance = null;
    }

    public void Afficher(Badges.Badge badge)
    {
        if (badge == null) return;

        fileAttente.Enqueue(badge);
        if (!enCours) StartCoroutine(AfficherFile());
    }

    IEnumerator AfficherFile()
    {
        enCours = true;
        while (fileAttente.Count > 0)
        {
            Badges.Badge badge = fileAttente.Dequeue();
            icone.sprite = icones[System.Array.IndexOf(Badges.Liste, badge)];
            texte.text = $"<b>{badge.Nom}</b>\n<size=70%>{badge.Description}</size>";
            bandeau.SetActive(true);
            yield return new WaitForSeconds(duree);
            bandeau.SetActive(false);
            yield return new WaitForSeconds(0.3f);
        }
        enCours = false;
    }
}
