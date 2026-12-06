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
        modifications = [{
            **edit(appel, appel.replace("id=commande.id", "commande_id=commande.id")),
            "occurrences": 2,
        }]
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


def test_rejette_un_nombre_d_occurrences_incorrect():
    with pytest.raises(ValueError, match="3 attendu"):
        generer_diff("abc abc\n", [{**edit("abc", "x"), "occurrences": 3}])


def test_cible_les_deux_appels_identiques_par_numero(tmp_path):
    preparer("14", tmp_path)
    original = (tmp_path / TEST).read_text(encoding="utf-8")
    modifications = [
        {**edit(texte.lstrip(), texte.lstrip().replace("id=commande.id", "commande_id=commande.id")),
         "ligne": numero}
        for numero, texte in enumerate(original.splitlines(), 1)
        if "confirmer_reception(id=commande.id" in texte
    ]
    assert len(modifications) == 2
    assert verifier("14", generer_diff(original, modifications))["apres"]["code"] == 0


def test_rejette_une_ligne_dont_le_texte_differe():
    with pytest.raises(ValueError, match="ligne 2"):
        generer_diff("abc\ndef\n", [{**edit("abc", "x"), "ligne": 2}])

def test_indentation_d_origine_prime_sur_celle_de_la_proposition():
    diff = generer_diff("        appel()\n", [{**edit("    appel()", "    nouvel_appel()"), "ligne": 1}])
    assert "+        nouvel_appel()\n" in diff
