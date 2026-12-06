"""Régressions du rejeu des corrections sur les scénarios S3."""
from difflib import unified_diff

import pytest

from analyse_ia import scenario, verifier_patch


def creer_patch(cas, ancien, nouveau, chemin=scenario.TEST):
    source = (scenario.RACINE / "scenarios" / scenario.NOMS[cas] /
              "version_initiale" / chemin).read_text(encoding="utf-8")
    assert ancien in source
    return "".join(unified_diff(
        source.splitlines(keepends=True),
        source.replace(ancien, nouveau).splitlines(keepends=True),
        fromfile=f"a/{chemin}", tofile=f"b/{chemin}",
    ))


@pytest.mark.parametrize(("cas", "ancien", "nouveau"), [
    ("01", "commander", "passer_commande"),
    ("02", "assert commande.statut == 'reçue'", "assert commande.statut == 'en_attente'"),
])
def test_suite_verte_demande_une_revue_metier(cas, ancien, nouveau):
    bilan = verifier_patch.verifier(cas, creer_patch(cas, ancien, nouveau))
    assert bilan["avant"]["code"] != 0
    assert bilan["apres"]["code"] == 0
    assert bilan["statut"] == "revue_metier_requise"


def test_rejette_une_modification_du_backend():
    patch = creer_patch("02", "def commander(", "def changer(",
                        "backend/routes/pharmacie.py")
    with pytest.raises(ValueError, match="modifier uniquement"):
        verifier_patch.verifier("02", patch)
