"""Convertit une proposition JSON en diff Git à relire."""
import argparse
import difflib
import json
from pathlib import Path
import tempfile

if __package__:
    from .scenario import NOMS, TEST, preparer
else:
    from scenario import NOMS, TEST, preparer

CONSIGNE = (
    f'Pour repair_test, correction_test est un tableau non vide d’objets '
    f'avec quatre champs : fichier (toujours "{TEST}"), '
    'ancien (extrait exact du test), nouveau (son remplacement), occurrences (entier positif). '
    'Toutes les occurrences exactes sont remplacées si leur nombre correspond à occurrences. '
    'Si une seule occurrence doit changer, inclure assez de contexte pour la rendre unique et indiquer 1. '
    'Tous les extraits proviennent du test original et ne se chevauchent pas. '
    'Pour report_bug ou needs_review, correction_test vaut null.'
)


def modifications_valides(modifications):
    return isinstance(modifications, list) and bool(modifications) and all(
        isinstance(edit, dict)
        and edit.keys() - {"occurrences"} == {"fichier", "ancien", "nouveau"}
        and type(edit.get("occurrences", 1)) is int and edit.get("occurrences", 1) > 0
        and edit["fichier"] == TEST
        and isinstance(edit["ancien"], str) and bool(edit["ancien"].strip())
        and isinstance(edit["nouveau"], str) and edit["ancien"] != edit["nouveau"]
        for edit in modifications
    )


def generer_diff(original, modifications):
    if not modifications_valides(modifications):
        raise ValueError("Modifications structurées invalides.")
    plages = []
    for edit in modifications:
        ancien = edit["ancien"]
        positions = []
        position = original.find(ancien)
        while position >= 0:
            positions.append(position)
            position = original.find(ancien, position + 1)
        attendu = edit.get("occurrences", 1)
        if len(positions) != attendu:
            raise ValueError(
                f"Nombre d’occurrences inattendu : {len(positions)} trouvé(s), {attendu} attendu(s)."
            )
        plages.extend((position, position + len(ancien), edit["nouveau"]) for position in positions)
    plages.sort()
    fragments = []
    curseur = 0
    for debut, fin, nouveau in plages:
        if debut < curseur:
            raise ValueError("Deux modifications se chevauchent.")
        fragments.extend((original[curseur:debut], nouveau))
        curseur = fin
    fragments.append(original[curseur:])
    modifie = "".join(fragments)
    if modifie == original:
        raise ValueError("Les modifications ne changent pas le test.")
    lignes = difflib.unified_diff(
        original.splitlines(keepends=True), modifie.splitlines(keepends=True),
        fromfile=f"a/{TEST}", tofile=f"b/{TEST}",
    )
    return "".join(ligne if ligne.endswith("\n") else ligne + "\n\\ No newline at end of file\n"
                   for ligne in lignes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cas", choices=NOMS)
    parser.add_argument("journal", type=Path)
    args = parser.parse_args()
    try:
        journal = json.loads(args.journal.read_text(encoding="utf-8"))
        if journal.get("scenario") != args.cas:
            raise ValueError("Le journal ne correspond pas au scénario demandé.")
        if "agents" in journal:
            if (journal.get("decision_finale") or {}).get("decision_effective") != "repair_test":
                raise ValueError("La décision multi-agents finale ne propose pas de réparation.")
            reponse = next(a["reponse"] for a in journal["agents"] if a["role"] == "decision")
        else:
            if not journal.get("structure_valide"):
                raise ValueError("La réponse enregistrée est invalide.")
            reponse = journal["reponse"]
        if reponse.get("decision") != "repair_test":
            raise ValueError("La réponse ne propose pas de réparation.")
        with tempfile.TemporaryDirectory(prefix="diff_s3_") as chemin:
            dossier = Path(chemin)
            preparer(args.cas, dossier)
            patch = generer_diff((dossier / TEST).read_text(encoding="utf-8"), reponse["correction_test"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration) as erreur:
        parser.error(str(erreur) or "Journal incomplet.")
    print(patch, end="")


if __name__ == "__main__":
    main()
