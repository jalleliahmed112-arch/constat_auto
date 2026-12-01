# Grille de gravité objective — Constat de dégâts auto

> **Note importante** : Cet outil fournit une **aide au constat** et ne constitue **jamais une décision d'assurance**. La gravité finale est calculée de manière déterministe par notre code Python à partir des types de dégâts détectés, et non décidée librement par le modèle.

## Niveau léger (leger)
Rayure superficielle ou petite bosse, sans pièce cassée, sans déformation de la tôle.
Correspond typiquement au type de dégât `rayure` (sans atteinte à un phare, un pare-brise ou une pièce structurelle).
Le coût estimé reste en général modéré (sous 1 000 TND), ce qui permet une orientation vers `ACCEPTE` (dossier simple) si la confiance est suffisante.

## Niveau moyen (moyen)
Bosse nette ou déformation de la tôle, sans pièce cassée ni vitre touchée.
Correspond typiquement au type de dégât `bosse` sur une pièce de carrosserie (pare-chocs, portière, capot, aile) sans bris d'optique ni de vitrage.
Si le coût estimé dépasse 1 000 TND, le dossier est automatiquement orienté vers `EXPERT_HUMAIN`.

## Niveau grave (grave)
Pièce cassée ou arrachée, vitre ou phare brisé, ou roue/châssis touché.
Correspond aux types de dégâts `piece_cassee` ou `vitre_cassee`, ainsi qu'à toute atteinte d'un élément critique (`pare_brise` ou `phare` brisé).
Un dégât `grave` déclenche obligatoirement la décision `EXPERT_HUMAIN`, quel que soit le coût estimé.

## Calcul déterministe de la gravité dans le code
La fonction métier `calculer_gravite(degats)` applique la règle suivante :
1. Si au moins un dégât est de type `piece_cassee` ou `vitre_cassee` -> `grave`.
2. Sinon, si au moins un dégât touche `pare_brise` ou `phare` avec un dommage autre qu'une rayure superficielle -> `grave`.
3. Sinon, si au moins un dégât est de type `bosse` -> `moyen`.
4. Sinon (uniquement `rayure`) -> `leger`.
