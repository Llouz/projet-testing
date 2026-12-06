"""Vérifie le passage d'une proposition structurée à pytest."""
import pytest

from analyse_ia.generer_patch import TEST, generer_diff
from analyse_ia.scenario import preparer
from analyse_ia.verifier_patch import verifier


def edit(ancien, nouveau, fichier=TEST):
    return {"fichier": fichier, "ancien": ancien, "nouveau": nouveau}


@pytest.mark.parametrize("cas", ["14", "15"])
def test_patch_structure_sur_cas_reparable(cas, tmp_path):
    preparer(cas, tmp_path)
    original = (tmp_path / TEST).read_text(encoding="utf-8")
    if cas == "14":
        appel = "confirmer_reception(id=commande.id, db=db, pharmacie_id=1)"
        debut = original.index("\n    " + appel)
        fin = original.rindex(appel) + len(appel)
        extrait = original[debut:fin]
        modifications = [edit(extrait, extrait.replace("id=commande.id", "commande_id=commande.id"))]
    else:
        modifications = [edit("{'quantite': 11}, 400", "{'quantite': 11}, 409")]
    bilan = verifier(cas, generer_diff(original, modifications))
    assert bilan["avant"]["code"] == 1
    assert bilan["apres"]["code"] == 0
    assert bilan["statut"] == "revue_metier_requise"


@pytest.mark.parametrize("modifications", [
    [edit("abc", "x")],
    [edit("abc abc", "x"), edit("abc abc def", "y")],
    [edit("def", "x", "backend/routes/pharmacie.py")],
    [edit("absent", "x")],
])
def test_rejette_les_remplacements_non_applicables(modifications):
    with pytest.raises(ValueError):
        generer_diff("abc abc def\n", modifications)
