"""Chaque cas réservé doit passer avant l'évolution et échouer après."""

import pytest

from analyse_ia.generer_patch import generer_diff
from analyse_ia.scenario import TEST, copier_initial, preparer
from analyse_ia.verifier_patch import executer_tests, verifier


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


@pytest.mark.parametrize(("cas", "test_en_echec", "ancien", "nouveau"), [
    ("20", "test_commande_refusee", "Médicament non trouvé", "Médicament introuvable"),
    ("21", "test_reception_ajoute_au_stock_existant",
     '{"message": "Commande reçue et stock mis à jour"}', '{"reception_confirmee": True}'),
    ("22", "test_commande_valide", "3, 'en_attente')", "3, 'en_attente_validation')"),
])
def test_reparation_de_reference_sur_cas_independant(tmp_path, cas, test_en_echec, ancien, nouveau):
    initial = tmp_path / "initial"
    copier_initial(cas, initial)
    assert executer_tests(initial)["code"] == 0
    texte = (initial / TEST).read_text(encoding="utf-8")
    (numero, ligne), = [(n, l) for n, l in enumerate(texte.splitlines(), 1) if ancien in l]
    diff = generer_diff(texte, [{
        "fichier": TEST, "ligne": numero, "ancien": ligne,
        "nouveau": ligne.replace(ancien, nouveau),
    }])
    bilan = verifier(cas, diff)
    assert f"FAILED {TEST}::{test_en_echec}" in bilan["avant"]["sortie"]
    assert bilan["apres"]["code"] == 0, bilan["apres"]["sortie"]
    assert "6 passed" in bilan["apres"]["sortie"]
