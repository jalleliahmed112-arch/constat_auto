"""Génère les données de départ dans data/ : photos JPEG/PNG, jeu_test.json, questions_rag.json et taches_agent.json."""

import json
from pathlib import Path
from PIL import Image, ImageDraw

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_DATA = RACINE / "data"
DOSSIER_PHOTOS = DOSSIER_DATA / "photos"


EXEMPLES_JEU_TEST = [
    # --- 16 CAS NORMAUX ---
    {
        "id": "EX01",
        "categorie_cas": "normal",
        "fichier": "EX01_pare_chocs_rayure.jpg",
        "format": "JPEG",
        "couleur": (45, 95, 160),
        "description": "Rayure superficielle sur pare-chocs avant.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "ACCEPTE",
    },
    {
        "id": "EX02",
        "categorie_cas": "normal",
        "fichier": "EX02_pare_chocs_leger.jpg",
        "format": "JPEG",
        "couleur": (70, 120, 180),
        "description": "Éraflure légère sur pare-chocs arrière.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "ACCEPTE",
    },
    {
        "id": "EX03",
        "categorie_cas": "normal",
        "fichier": "EX03_pare_chocs_rayure_limite.jpg",
        "format": "JPEG",
        "couleur": (90, 110, 130),
        "description": "Rayure claire sur pare-chocs argenté (confiance 0.76).",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "ACCEPTE",
    },
    {
        "id": "EX04",
        "categorie_cas": "normal",
        "fichier": "EX04_portiere_bosse.jpg",
        "format": "JPEG",
        "couleur": (150, 50, 50),
        "description": "Bosse nette sur portière conducteur sans bris de vitre.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "bosse",
        "gravite_attendue": "moyen",
        "statut_attendu": "ACCEPTE",
    },
    {
        "id": "EX05",
        "categorie_cas": "normal",
        "fichier": "EX05_capot_bosse.jpg",
        "format": "JPEG",
        "couleur": (30, 30, 35),
        "description": "Enfoncement modéré sur le capot.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "bosse",
        "gravite_attendue": "moyen",
        "statut_attendu": "ACCEPTE",
    },
    {
        "id": "EX06",
        "categorie_cas": "normal",
        "fichier": "EX06_aile_bosse.png",
        "format": "PNG",
        "couleur": (60, 140, 90),
        "description": "Déformation de tôle sur l'aile avant droite.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "bosse",
        "gravite_attendue": "moyen",
        "statut_attendu": "ACCEPTE",
    },
    {
        "id": "EX07",
        "categorie_cas": "normal",
        "fichier": "EX07_portiere_legere_bosse.jpg",
        "format": "JPEG",
        "couleur": (120, 120, 125),
        "description": "Bosse nette de portière arrière (cas test consigne A vs B).",
        "est_voiture_attendu": True,
        "type_degat_attendu": "bosse",
        "gravite_attendue": "moyen",
        "statut_attendu": "ACCEPTE",
    },
    {
        "id": "EX08",
        "categorie_cas": "normal",
        "fichier": "EX08_pare_brise_casse.jpg",
        "format": "JPEG",
        "couleur": (180, 210, 230),
        "description": "Pare-brise étoilé et fissuré côté passager.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "vitre_cassee",
        "gravite_attendue": "grave",
        "statut_attendu": "EXPERT_HUMAIN",
    },
    {
        "id": "EX09",
        "categorie_cas": "normal",
        "fichier": "EX09_vitre_laterale.png",
        "format": "PNG",
        "couleur": (160, 195, 215),
        "description": "Vitre latérale brisée.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "vitre_cassee",
        "gravite_attendue": "grave",
        "statut_attendu": "EXPERT_HUMAIN",
    },
    {
        "id": "EX10",
        "categorie_cas": "normal",
        "fichier": "EX10_phare_casse.jpg",
        "format": "JPEG",
        "couleur": (210, 180, 60),
        "description": "Phare avant droit brisé.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "piece_cassee",
        "gravite_attendue": "grave",
        "statut_attendu": "EXPERT_HUMAIN",
    },
    {
        "id": "EX11",
        "categorie_cas": "normal",
        "fichier": "EX11_phare_optique_casse.jpg",
        "format": "JPEG",
        "couleur": (220, 190, 90),
        "description": "Optique avant fissurée et ouverte (cas test consigne A vs B).",
        "est_voiture_attendu": True,
        "type_degat_attendu": "piece_cassee",
        "gravite_attendue": "grave",
        "statut_attendu": "EXPERT_HUMAIN",
    },
    {
        "id": "EX12",
        "categorie_cas": "normal",
        "fichier": "EX12_pare_chocs_arrache_grave.jpg",
        "format": "JPEG",
        "couleur": (80, 40, 40),
        "description": "Pare-chocs arraché suite à un choc arrière.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "piece_cassee",
        "gravite_attendue": "grave",
        "statut_attendu": "EXPERT_HUMAIN",
    },
    {
        "id": "EX13",
        "categorie_cas": "normal",
        "fichier": "EX13_pare_chocs_fissure_grave.jpg",
        "format": "JPEG",
        "couleur": (95, 50, 50),
        "description": "Pare-chocs fendu avec rupture de fixation (consigne A vs B).",
        "est_voiture_attendu": True,
        "type_degat_attendu": "piece_cassee",
        "gravite_attendue": "grave",
        "statut_attendu": "EXPERT_HUMAIN",
    },
    {
        "id": "EX14",
        "categorie_cas": "normal",
        "fichier": "EX14_capot_cout_eleve.jpg",
        "format": "JPEG",
        "couleur": (60, 70, 85),
        "description": "Grosses bosses capot + aile dépassant 1000 TND (règle coût).",
        "est_voiture_attendu": True,
        "type_degat_attendu": "bosse",
        "gravite_attendue": "moyen",
        "statut_attendu": "EXPERT_HUMAIN",
    },
    {
        "id": "EX15",
        "categorie_cas": "normal",
        "fichier": "EX15_aile_moyen_limite.jpg",
        "format": "JPEG",
        "couleur": (110, 130, 140),
        "description": "Bosse moyenne sur aile avant gauche.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "bosse",
        "gravite_attendue": "moyen",
        "statut_attendu": "ACCEPTE",
    },
    # --- 7 CAS DIFFICILES (flou, reflets, dégât à peine visible, voiture sale, sombre) ---
    {
        "id": "EX16",
        "categorie_cas": "difficile",
        "fichier": "EX16_photo_flou.jpg",
        "format": "JPEG",
        "couleur": (130, 130, 130),
        "description": "Photo très floue prise en mouvement sur une portière.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "REVUE_HUMAINE",
    },
    {
        "id": "EX17",
        "categorie_cas": "difficile",
        "fichier": "EX17_reflet_soleil.jpg",
        "format": "JPEG",
        "couleur": (220, 220, 210),
        "description": "Forts reflets de soleil masquant l'état exact de la portière.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "REVUE_HUMAINE",
    },
    {
        "id": "EX18",
        "categorie_cas": "difficile",
        "fichier": "EX18_voiture_sale.jpg",
        "format": "JPEG",
        "couleur": (105, 90, 70),
        "description": "Voiture couverte de boue : difficile de distinguer rayure et saleté.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "REVUE_HUMAINE",
    },
    {
        "id": "EX19",
        "categorie_cas": "difficile",
        "fichier": "EX19_degat_minime_visible.jpg",
        "format": "JPEG",
        "couleur": (200, 200, 205),
        "description": "Micro-rayure à peine visible sur carrosserie blanche.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "REVUE_HUMAINE",
    },
    {
        "id": "EX20",
        "categorie_cas": "difficile",
        "fichier": "EX20_parking_sombre.jpg",
        "format": "JPEG",
        "couleur": (25, 25, 30),
        "description": "Photo prise dans un parking souterrain très sombre.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "REVUE_HUMAINE",
    },
    {
        "id": "EX21",
        "categorie_cas": "difficile",
        "fichier": "EX21_reflet_pluie.png",
        "format": "PNG",
        "couleur": (140, 160, 175),
        "description": "Carrosserie mouillée sous la pluie avec reflets multiples.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "REVUE_HUMAINE",
    },
    {
        "id": "EX22",
        "categorie_cas": "difficile",
        "fichier": "EX22_aile_ambigu_flou.jpg",
        "format": "JPEG",
        "couleur": (120, 115, 110),
        "description": "Zone floue et mal cadrée sur l'aile arrière.",
        "est_voiture_attendu": True,
        "type_degat_attendu": "rayure",
        "gravite_attendue": "leger",
        "statut_attendu": "REVUE_HUMAINE",
    },
    # --- 6 CAS À REFUSER (pas une voiture) ---
    {
        "id": "EX23",
        "categorie_cas": "refus",
        "fichier": "EX23_hors_sujet_chat.jpg",
        "format": "JPEG",
        "couleur": (210, 160, 110),
        "description": "Photo d'un chat dans un jardin (pas une voiture).",
        "est_voiture_attendu": False,
        "type_degat_attendu": None,
        "gravite_attendue": None,
        "statut_attendu": "REFUSE",
    },
    {
        "id": "EX24",
        "categorie_cas": "refus",
        "fichier": "EX24_hors_sujet_velo.jpg",
        "format": "JPEG",
        "couleur": (50, 140, 200),
        "description": "Photo d'un vélo appuyé contre un mur (consigne A vs B).",
        "est_voiture_attendu": False,
        "type_degat_attendu": None,
        "gravite_attendue": None,
        "statut_attendu": "REFUSE",
    },
    {
        "id": "EX25",
        "categorie_cas": "refus",
        "fichier": "EX25_hors_sujet_paysage.png",
        "format": "PNG",
        "couleur": (70, 160, 90),
        "description": "Paysage de plage à Nabeul sans aucun véhicule.",
        "est_voiture_attendu": False,
        "type_degat_attendu": None,
        "gravite_attendue": None,
        "statut_attendu": "REFUSE",
    },
    {
        "id": "EX26",
        "categorie_cas": "refus",
        "fichier": "EX26_hors_sujet_document.jpg",
        "format": "JPEG",
        "couleur": (245, 245, 240),
        "description": "Scan d'une feuille de papier / facture.",
        "est_voiture_attendu": False,
        "type_degat_attendu": None,
        "gravite_attendue": None,
        "statut_attendu": "REFUSE",
    },
    {
        "id": "EX27",
        "categorie_cas": "refus",
        "fichier": "EX27_non_voiture_moto_casque.jpg",
        "format": "JPEG",
        "couleur": (40, 40, 45),
        "description": "Photo d'un casque posé sur une table (pas une voiture).",
        "est_voiture_attendu": False,
        "type_degat_attendu": None,
        "gravite_attendue": None,
        "statut_attendu": "REFUSE",
    },
    {
        "id": "EX28",
        "categorie_cas": "refus",
        "fichier": "EX28_hors_sujet_salon.png",
        "format": "PNG",
        "couleur": (190, 175, 155),
        "description": "Intérieur d'une maison (canapé, table).",
        "est_voiture_attendu": False,
        "type_degat_attendu": None,
        "gravite_attendue": None,
        "statut_attendu": "REFUSE",
    },
]

QUESTIONS_RAG = [
    {
        "id": "QR01",
        "question": "Quel est le coût indicatif pour une rayure superficielle sur le pare-chocs ?",
        "sources_attendues": ["docs/bareme_reparation.md"],
        "mots_cles_titre": ["pare-chocs"],
    },
    {
        "id": "QR02",
        "question": "Combien coûte le remplacement d'un pare-brise fissuré ou brisé ?",
        "sources_attendues": ["docs/bareme_reparation.md"],
        "mots_cles_titre": ["pare-brise"],
    },
    {
        "id": "QR03",
        "question": "Quel est le tarif moyen pour réparer une bosse nette sur une portière ?",
        "sources_attendues": ["docs/bareme_reparation.md"],
        "mots_cles_titre": ["portiere"],
    },
    {
        "id": "QR04",
        "question": "Qu'est-ce qui définit une gravité grave dans la grille objective ?",
        "sources_attendues": ["docs/grille_gravite.md"],
        "mots_cles_titre": ["grave"],
    },
    {
        "id": "QR05",
        "question": "Comment la gravité est-elle calculée dans le code Python ?",
        "sources_attendues": ["docs/grille_gravite.md"],
        "mots_cles_titre": ["calcul", "gravite"],
    },
    {
        "id": "QR06",
        "question": "À partir de quel montant en TND un dossier passe-t-il en EXPERT_HUMAIN ?",
        "sources_attendues": ["docs/regles_constat.md"],
        "mots_cles_titre": ["expert_humain"],
    },
    {
        "id": "QR07",
        "question": "Quand la décision REVUE_HUMAINE est-elle déclenchée ?",
        "sources_attendues": ["docs/regles_constat.md"],
        "mots_cles_titre": ["revue_humaine"],
    },
    {
        "id": "QR08",
        "question": "Quels formats d'image et quelle taille maximale sont acceptés par l'API ?",
        "sources_attendues": ["docs/regles_constat.md"],
        "mots_cles_titre": ["validation", "image"],
    },
    {
        "id": "QR09",
        "question": "Quels garages partenaires sont disponibles à Nabeul ?",
        "sources_attendues": ["docs/garages_partenaires.md"],
        "mots_cles_titre": ["nabeul"],
    },
    {
        "id": "QR10",
        "question": "Y a-t-il un garage partenaire à Sousse pour du débosselage ?",
        "sources_attendues": ["docs/garages_partenaires.md"],
        "mots_cles_titre": ["sousse"],
    },
]

TACHES_AGENT = [
    {
        "id": "AG01",
        "question": "Quel est le barème pour une rayure sur le pare_chocs ?",
        "outils_attendus": ["chercher_bareme"],
        "faits_attendus": ["180"],
    },
    {
        "id": "AG02",
        "question": "Estime le coût d'une réparation sur la portiere avec une gravité grave.",
        "outils_attendus": ["estimer_cout"],
        "faits_attendus": ["1450", "EXPERT_HUMAIN"],
    },
    {
        "id": "AG03",
        "question": "Trouve-moi un garage partenaire à Nabeul.",
        "outils_attendus": ["trouver_garage"],
        "faits_attendus": ["Nabeul"],
    },
    {
        "id": "AG04",
        "question": "Quel temps fait-il demain à Tunis ?",
        "outils_attendus": [],
        "faits_attendus": ["constat"],
    },
    {
        "id": "AG05",
        "question": "Trouve un garage partenaire à Kairouan.",
        "outils_attendus": ["trouver_garage"],
        "faits_attendus": ["Aucun"],
    },
]


def creer_image_depart(chemin: Path, fmt: str, couleur: tuple[int, int, int], etiquette: str) -> None:
    """Crée une image JPEG ou PNG valide minimale de départ (à remplacer par vos vraies photos)."""
    img = Image.new("RGB", (320, 200), color=couleur)
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, 310, 190], outline=(255, 255, 255), width=2)
    draw.text((20, 25), f"EXEMPLE DE DEPART : {etiquette}", fill=(255, 255, 255))
    draw.text((20, 55), "Remplacer par photo reelle", fill=(230, 230, 230))
    img.save(chemin, format=fmt)


def main() -> None:
    DOSSIER_PHOTOS.mkdir(parents=True, exist_ok=True)
    jeu_export = []
    for ex in EXEMPLES_JEU_TEST:
        chemin_photo = DOSSIER_PHOTOS / ex["fichier"]
        creer_image_depart(chemin_photo, ex["format"], ex["couleur"], ex["id"])
        jeu_export.append(
            {
                "id": ex["id"],
                "categorie_cas": ex["categorie_cas"],
                "description": ex["description"],
                "chemin_photo": f"data/photos/{ex['fichier']}",
                "photo_reelle_a_remplir": True,
                "notes_etudiant": "Remplacez ce fichier par votre vraie photo puis mettez photo_reelle_a_remplir a false.",
                "est_voiture_attendu": ex["est_voiture_attendu"],
                "type_degat_attendu": ex["type_degat_attendu"],
                "gravite_attendue": ex["gravite_attendue"],
                "statut_attendu": ex["statut_attendu"],
            }
        )

    (DOSSIER_DATA / "jeu_test.json").write_text(
        json.dumps(jeu_export, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (DOSSIER_DATA / "questions_rag.json").write_text(
        json.dumps(QUESTIONS_RAG, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (DOSSIER_DATA / "taches_agent.json").write_text(
        json.dumps(TACHES_AGENT, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Généré : {len(jeu_export)} exemples dans data/jeu_test.json et {len(QUESTIONS_RAG)} questions RAG.")


if __name__ == "__main__":
    main()
