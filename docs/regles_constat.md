# Règles métier du constat de dégâts auto

> **Cadre d'utilisation** : Ce système fournit une **aide au constat** automatisée. Il ne prend **jamais de décision d'assurance** définitive.

## Décision ACCEPTE (dossier simple)
Le statut `ACCEPTE` est attribué uniquement lorsque toutes les conditions suivantes sont réunies :
1. L'image représente bien un véhicule automobile (`est_voiture = true`).
2. La confiance du modèle est supérieure ou égale au seuil configuré (`SEUIL_CONFIANCE = 0.70` par défaut).
3. La gravité calculée par les règles métier est `leger` ou `moyen` (jamais `grave`).
4. Le coût estimé total est inférieur ou égal à `1000` TND.

## Décision EXPERT_HUMAIN (expertise obligatoire)
Le statut `EXPERT_HUMAIN` est imposé par le code métier (indépendamment de l'avis du modèle) dès qu'une des conditions suivantes est vraie (si l'image est une voiture et la confiance >= seuil) :
- La gravité calculée vaut `grave` (pièce cassée/arrachée, vitre ou phare brisé, roue/châssis touché).
- OU le coût estimé total dépasse strictement `1000` TND (`cout_estime > 1000`).

## Décision REVUE_HUMAINE (doute du modèle)
Le statut `REVUE_HUMAINE` est déclenché lorsque l'image est bien une voiture (`est_voiture = true`), mais que le score de confiance est strictement inférieur au seuil retenu (`confiance < SEUIL_CONFIANCE`, soit `0.70`).
Les cas typiques sont : photo floue, reflets importants, véhicule très sale ou dégât à peine visible.
Le choix du seuil `0.70` est justifié dans `resultats/` et `fiche.md` par l'analyse compromis erreurs / revues sur les seuils 0.5, 0.6, 0.7 et 0.8.

## Décision REFUSE (image hors sujet)
Le statut `REFUSE` est renvoyé avec une raison explicite lorsque l'image envoyée ne montre pas une voiture (ex. vélo, paysage, document papier, animal, intérieur d'appartement) ou lorsque le modèle détecte une image inexploitable hors périmètre automobile.

## Validation technique des fichiers image
Avant tout appel au modèle de vision, l'API vérifie le contenu binaire réel (octets magiques) :
- Seuls les formats JPEG (`FF D8 FF`) et PNG (`89 50 4E 47 0D 0A 1A 0A`) sont acceptés ; sinon erreur HTTP `415 Unsupported Media Type`.
- La taille maximale est limitée à 5 Mo (`5 242 880` octets) ; sinon erreur HTTP `413 Content Too Large`.
- La validation ne se fie jamais à l'extension du nom de fichier.
