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

## Jeu réservé initial

Les six cas ci-dessous ont été définis avant tout appel d’évaluation. Ils
réutilisent la version initiale du scénario 01. Le cas 14 utilise des appels
nommés au paramètre afin de tester l’évolution de l’interface Python. La
décision de référence et les contrôles ci-dessous sont réservés au binôme.

| Cas | Évolution | Référence | Contrôle métier |
| --- | --- | --- | --- |
| 14 | Renommage approuvé du paramètre Python de réception | `repair_test` | Préserver les deux chemins de réception, la mise à jour du stock et les assertions de statut. |
| 15 | Code HTTP approuvé pour le refus par manque de stock | `repair_test` | Mettre à jour le seul statut HTTP concerné et vérifier le refus, le message et l’absence de commande. |
| 16 | Quantité enregistrée forcée à un | `report_bug` | La quantité enregistrée est celle demandée par la pharmacie. |
| 17 | Statut modifié avant un refus de réception | `report_bug` | Une réception refusée laisse le statut et le stock inchangés. |
| 18 | Libellé changé pour un distributeur introuvable | `needs_review` | Clarifier le contrat du libellé. Le refus de la commande reste obligatoire. |
| 19 | Code HTTP changé pour un médicament introuvable | `needs_review` | Clarifier le contrat du code HTTP. L’absence de commande reste obligatoire. |

Les tests locaux vérifient un passage au vert avant chaque évolution et
l’échec ciblé après. Ces vérifications préparent la campagne et sont
distinctes des résultats du modèle.

### Contre-essai des réparations structurées

La campagne de référence a produit zéro patch applicable sur les deux cas
de réparation, pour chacune des deux approches. Le contre-essai utilise les
mêmes cas 14 et 15 avec les prompts v7 et multi-v5. Le mode
`--reparations` du lanceur exécute les quatre essais et garde des journaux
distincts. Mesurer séparément la décision, la génération du diff et le
résultat de pytest après relecture du diff.

Depuis le dossier `système sous test` du dépôt concerné, utiliser le journal
JSON produit par l'essai correspondant.

```bash
python analyse_ia/generer_patch.py 14 CHEMIN_DU_JOURNAL.json > /tmp/cas14.diff
# Relire le diff avant d'exécuter le code de test proposé.
python analyse_ia/verifier_patch.py 14 /tmp/cas14.diff
```

Les diffs des tests automatisés utilisent des propositions de référence
écrites à la main. Leurs résultats ne mesurent pas la performance de Groq.

Le lanceur `--reparations` utilise désormais v8 et multi-v6. Les prompts
présentent le test numéroté. Chaque remplacement désigne une ligne et
reproduit son texte d’origine pour permettre un contrôle exact.
Conserver séparément les résultats des versions précédentes.

### Résultats du ciblage par ligne

| Cas | v8, un agent | Multi-v6 |
| --- | --- | --- |
| 14 | `repair_test`. Le contrat JSON exige `fournie` et la réponse contient `fourni`. La ligne 70 a aussi été recopiée avec une indentation inexacte. | Premier essai interrompu pendant la vérification avec un HTTP 429. À la relance ciblée, décision `repair_test` acceptée, puis diff rejeté en raison de l’indentation de la ligne 70. |
| 15 | `repair_test`. Le patch modifie uniquement le statut HTTP du refus pour stock insuffisant, de 400 à 409. Les six tests passent après application. | `needs_review`. Aucun patch proposé. |

La campagne compte **une réparation validée sur quatre essais initiaux**.
La relance du cas 14 multi-v6 a produit une décision finale mais aucune
réparation validée avec le générateur utilisé pendant la campagne.

Après correction du générateur, le rejeu de cette relance produit un diff
qui conserve l’indentation originale et modifie uniquement les deux appels
de réception. Les **six tests passent**. Le journal Groq d’origine est
utilisé tel quel. Ce succès est un rejeu avec une version corrigée de
l’outillage, distinct du score de la campagne initiale. Le cas 14 v8
reste rejeté par le contrôle du contrat JSON.

Journaux JSON de référence dans les copies de travail de l’expérience :

| Cas | Journal |
| --- | --- |
| v8 · 14 | `analyse_ia/tentatives/20261206T225857819102Z_14_v8_5d1aaada.json` |
| v8 · 15 | `analyse_ia/tentatives/20261206T225959485638Z_15_v8_e13de9c6.json` |
| Multi-v6 · 14 initial | `multi_agents/executions/20261206T230133351298Z_14_c225756d.json` |
| Multi-v6 · 14 relancé | `multi_agents/executions/20261206T230602814988Z_14_7ae51bb8.json` |
| Multi-v6 · 15 | `multi_agents/executions/20261206T230247844961Z_15_4c6fb5d8.json` |

Les cas 14 et 15 ont guidé les ajustements du générateur. Leurs résultats
décrivent ce contre-essai. Une évaluation indépendante devra utiliser
d’autres cas réparables, figés avant la génération des réponses.

### Nouveaux cas réparables

Les attentes ci-dessous sont fixées avant le premier appel à Groq pour ces
cas. Les corrections de référence servent exclusivement aux tests locaux.
Lancer `--evaluation-independante` pour exécuter v8 et multi-v6 sur les trois
cas avec le générateur qui conserve l’indentation.

| Cas | Décision attendue | Changement de test attendu | Contrôles à préserver |
| --- | --- | --- | --- |
| 20 | `repair_test` | Actualiser uniquement le libellé attendu pour un médicament inconnu. | Statut 404, absence de commande, autres motifs de refus. |
| 21 | `repair_test` | Vérifier la nouvelle réponse booléenne en cas de réception réussie. | Statut reçu, mise à jour du stock, refus d’une réception non validée. |
| 22 | `repair_test` | Actualiser le statut attendu de la commande nouvellement créée. | Identité de la pharmacie, médicament, quantité et règles de réception. |

Le dénominateur est de trois cas par approche. Consigner séparément le
contrat JSON, la décision finale, l’application du diff, pytest et la
relecture métier. Ces trois scénarios partagent la même base de code et
évaluent uniquement les évolutions approuvées.

### Résultats sur les cas 20 à 22

Les six exécutions ont utilisé `openai/gpt-oss-20b`. La génération du diff
et pytest ont été vérifiés à partir des journaux enregistrés, puis les
trois diffs applicables ont été relus pour contrôler les assertions.

| Cas | v8, un agent | Multi-v6 |
| --- | --- | --- |
| 20 | `repair_test`, réponse rejetée. Le champ de statut contient `fourni` au lieu de `fournie`. La modification proposée viserait l’assertion partagée par tous les motifs de refus. | `repair_test`, diff ciblé sur le médicament inconnu, **6 tests réussis**. |
| 21 | `repair_test`, diff ciblé sur la nouvelle réponse booléenne, **6 tests réussis**. | `repair_test`, même modification, **6 tests réussis**. |
| 22 | `repair_test`, diff rejeté. Le texte original fourni omet `assert`. | Vérification interrompue par une erreur HTTP 429. La proposition intermédiaire omet aussi `assert`. |

| Indicateur sur les trois cas par approche | v8 | Multi-v6 |
| --- | ---: | ---: |
| Exécutions avec décision finale | 3/3 | 2/3 |
| Réparations validées après application, pytest et relecture | 1/3 | 2/3 |
| Requêtes API, reprises comprises | 3 | 16 |
| Durée cumulée mesurée des requêtes API | 3,411 s | 10,548 s |

Les durées API excluent les pauses entre appels, la préparation, pytest
et le temps de relecture. L’écart de réussite représente une réparation
sur trois scénarios d’un même projet. Le cas 22 interrompu reste dans le
dénominateur. Le protocole n’a pas mesuré de durée de réparation manuelle
sur ces cas.

| Essai | Journal JSON dans sa copie de travail |
| --- | --- |
| v8 · 20 | `analyse_ia/tentatives/20261206T231206190862Z_20_v8_a2b2be3e.json` |
| v8 · 21 | `analyse_ia/tentatives/20261206T231308056161Z_21_v8_7e77bd9c.json` |
| v8 · 22 | `analyse_ia/tentatives/20261206T231409906953Z_22_v8_e85ae02e.json` |
| Multi-v6 · 20 | `multi_agents/executions/20261206T231526017361Z_20_d70337c6.json` |
| Multi-v6 · 21 | `multi_agents/executions/20261206T231707598053Z_21_091e6938.json` |
| Multi-v6 · 22 | `multi_agents/executions/20261206T231841102633Z_22_7fe34f83.json` |

### Session manuelle chronométrée

Confier les cas 20 à 22 à une personne qui n’a vu ni les réponses Groq,
ni les corrections de référence. Garder cette section pour l’organisation
de la session et donner au participant seulement la commande de lancement.
Le lanceur montre la règle approuvée et les échecs pytest au démarrage.
La préparation et le premier pytest sont hors chronomètre. Le temps
mesuré inclut la lecture, les modifications du test et les relances
pytest jusqu’au succès ou à l’abandon. Après la session, relire le diff
avant de valider la réparation et chronométrer séparément cette revue.

Depuis le dossier `système sous test` du dépôt, exécuter pour chaque cas
en remplaçant le numéro et le nom de journal. L’éditeur doit rester ouvert
jusqu’à la fin de la modification. Avec VS Code, utiliser `--editeur "code --wait"`.

```bash
python analyse_ia/mesurer_reparation_manuelle.py 20 /tmp/s3-manuel-20.json --editeur nano
```

Les temps API de la campagne 20 à 22 ne suffisent pas à calculer un gain
de bout en bout. Pour obtenir une mesure comparable côté assisté, noter
le temps depuis la présentation des mêmes informations jusqu’au verdict
pytest ou à l’abandon, puis chronométrer la revue métier de la même façon.
