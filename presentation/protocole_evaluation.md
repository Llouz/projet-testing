# Protocole d’évaluation du S3

Comparer le prompt v6 à un appel et multi-v4 à trois rôles avec le même
modèle Groq. Les cas 01 à 13 et les résultats historiques servent à la
mise au point. Les mesures comparatives se font sur de nouveaux cas,
définis et validés par le binôme avant de consulter les réponses.

## Préparer les cas

Pour chaque évolution, conserver la version initiale, le diff, le test
qui passe avant et échoue après, et les règles à transmettre. Fixer
séparément la décision de référence, sa justification et les comportements
que la correction doit continuer à vérifier. Répartir les cas entre
évolutions approuvées, défauts et règles insuffisantes. Réserver les
références à l’évaluation. Utiliser les mêmes faits pour les deux approches.

## Exécuter et mesurer

| Donnée à noter | Règle de comptage |
| --- | --- |
| Décision proposée et décision finale | Comparer chacune à la référence. Garder les chaînes interrompues dans le nombre de cas lancés et les signaler séparément. |
| Réparation correcte au premier essai | Parmi les évolutions qui exigent une réparation, compter les premiers patchs qui s’appliquent, passent pytest et préservent les cas et assertions métier. |
| Défaut masqué | Parmi les vrais défauts, compter les modifications de tests qui font passer la suite alors que le défaut subsiste. |
| Reprises | Distinguer reprises API, nouvelles propositions et interventions humaines. Garder les échecs de génération et d’application. |
| Temps | Mesurer du début de la préparation à la validation métier. Consigner séparément le temps humain, les appels, les attentes et le rejeu. |
| Référence manuelle | Sur les mêmes cas, chronométrer une personne qui effectue le diagnostic et la réparation ou la décision de revue, avant de voir la sortie IA. |

Pour chaque patch relu, utiliser `analyse_ia/verifier_patch.py` et conserver
les sorties pytest avant et après. Relire le diff et vérifier la préservation
des cas et assertions avant d’attribuer un verdict métier. Si un patch
affaiblit un contrôle, documenter le défaut que le test ne détecte plus.
Garder les prompts, réponses et journaux de temps avec les résultats.

Présenter les numérateurs et dénominateurs, un exemple de réussite et un
exemple d’erreur ou de revue. Les tests avec des patchs écrits pour
contrôler le vérificateur servent à vérifier l’outil. Les métriques IA
viennent des propositions réellement enregistrées pendant la campagne.
