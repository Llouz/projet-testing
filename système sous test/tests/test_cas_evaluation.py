"""Chaque cas réservé doit passer avant l'évolution et échouer après."""

import pytest

from analyse_ia.scenario import copier_initial, preparer
from analyse_ia.verifier_patch import executer_tests


@pytest.mark.parametrize(("cas", "test_en_echec"), [
    ("14", "test_reception_ajoute_au_stock_existant"),
    ("15", "400-Stock insuffisant"),
    ("16", "test_commande_valide"),
    ("17", "test_reception_refusee_si_non_validee"),
    ("18", "404-Distributeur non trouv"),
    ("19", "404-M"),
])
def test_evolution_declenche_un_echec_cible(tmp_path, cas, test_en_echec):
    initial = tmp_path / "initial"
    copier_initial(cas, initial)
    assert executer_tests(initial)["code"] == 0

    evolution = tmp_path / "evolution"
    preparer(cas, evolution)
    resultat = executer_tests(evolution)
    assert resultat["code"] == 1, resultat["sortie"]
    assert any(
        ligne.startswith("FAILED ") and test_en_echec in ligne
        for ligne in resultat["sortie"].splitlines()
    ), resultat["sortie"]
