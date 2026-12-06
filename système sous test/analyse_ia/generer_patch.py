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


CONSIGNE_LIGNES = (
    f'Pour repair_test, correction_test est un tableau non vide d’objets avec '
    f'les champs fichier (toujours "{TEST}"), ligne (numéro entier à partir de 1), '
    'ancien (contenu original sans numéro, indentation ni saut de ligne), '
    'nouveau (contenu de remplacement sans indentation). Le générateur reprend celle du fichier. '
    'Pour modifier plusieurs lignes, fournis un objet par ligne. '
    'Vérifie les tests en échec et la règle métier avant de choisir les lignes. '
    'Pour report_bug ou needs_review, correction_test vaut null.'
)


def modifications_valides(modifications, lignes=False):
    return isinstance(modifications, list) and bool(modifications) and all(
        isinstance(edit, dict)
        and edit.keys() - {"occurrences", "ligne"} == {"fichier", "ancien", "nouveau"}
        and (
            type(edit.get("ligne")) is int and edit["ligne"] > 0 and "occurrences" not in edit
            if lignes or "ligne" in edit else
            type(edit.get("occurrences", 1)) is int and edit.get("occurrences", 1) > 0
        )
        and edit["fichier"] == TEST
        and isinstance(edit["ancien"], str) and bool(edit["ancien"].strip())
        and isinstance(edit["nouveau"], str) and edit["ancien"] != edit["nouveau"]
        and ("ligne" not in edit or all("\n" not in edit[k] and "\r" not in edit[k]
                                       for k in ("ancien", "nouveau")))
        for edit in modifications
    )


def generer_diff(original, modifications):
    if not modifications_valides(modifications):
        raise ValueError("Modifications structurées invalides.")
    lignes_originales = original.splitlines(keepends=True)
    positions_lignes = [0]
    for ligne in lignes_originales:
        positions_lignes.append(positions_lignes[-1] + len(ligne))
    plages = []
    for edit in modifications:
        ancien = edit["ancien"]
        if "ligne" in edit:
            index = edit["ligne"] - 1
            if index >= len(lignes_originales):
                raise ValueError(f"Le texte original ne correspond pas à la ligne {index + 1}.")
            texte = lignes_originales[index].rstrip("\r\n")
            contenu = texte.lstrip(" \t")
            if contenu != ancien.lstrip(" \t"):
                raise ValueError(f"Le texte original ne correspond pas à la ligne {index + 1}.")
            # Remplacer le contenu en laissant le préfixe du fichier intact.
            debut = positions_lignes[index] + len(texte) - len(contenu)
            plages.append((debut, debut + len(contenu), edit["nouveau"].lstrip(" \t")))
            continue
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
