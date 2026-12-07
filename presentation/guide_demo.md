# Guide de démonstration — Sujet 3

## Lancer la démonstration hors ligne

Depuis le dossier `comparaison-s3`, avec l’environnement Python du projet :

```bash
bash presentation/rejouer_demo.sh ../venv/bin/python
```

Le script rejoue des réponses réellement enregistrées. Les extraits JSON
dans `presentation/rejeu/` conservent les champs nécessaires au générateur
et le nom du journal source. Le rejeu ne fait aucun appel API.

## Déroulé en trois minutes

1. **Objectif.** Une évolution approuvée peut rendre un test obsolète. Présenter
   les trois décisions attendues : réparer le test, signaler un bug ou demander
   une revue.
2. **Cas 21.** Lire le diff produit à partir des réponses des deux approches.
   La réception renvoie désormais un booléen. Les assertions sur le stock et
   le statut demeurent dans le test. Chaque suite passe de cinq réussites et
   un échec à six réussites. Le statut automatique `revue_metier_requise`
   rappelle que la validation implique aussi la lecture du diff.
3. **Cas 22.** Le modèle désigne la ligne 39 mais omet `assert` dans le texte
   original. Le générateur refuse le changement avant de produire un patch.
4. **Bilan.** Sur trois scénarios de réparation, un agent valide un cas et
   l’approche multi-agents en valide deux. Le cas 22 multi-agents a aussi rencontré
   un quota. Les durées API s’élèvent à 3,411 s et 10,548 s respectivement.
   Trois cas et des durées limitées à l’API permettent de décrire la campagne.

Pour détailler les règles de comptage et les journaux, ouvrir le
[protocole d’évaluation](protocole_evaluation.md).
