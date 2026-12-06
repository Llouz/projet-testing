"""Rejoue un patch de test relu dans une copie du scénario."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

if __package__:
    from .scenario import NOMS, TEST, preparer
else:
    from scenario import NOMS, TEST, preparer


def executer_tests(dossier):
    resultat = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", TEST, "-q", "-p", "no:cacheprovider"],
        cwd=dossier, capture_output=True, text=True, timeout=60,
    )
    return {"code": resultat.returncode, "sortie": resultat.stdout + resultat.stderr}


def verifier(cas, patch):
    debut = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="verification_s3_") as chemin:
        dossier = Path(chemin)
        preparer(cas, dossier)
        avant = executer_tests(dossier)
        renommage = cas in ("01", "03") and "ImportError: cannot import name" in avant["sortie"]
        if avant["code"] != 1 and not (avant["code"] == 2 and renommage):
            raise ValueError("Échec de test attendu absent ou environnement invalide.")
        # Vérifier les chemins interprétés par Git, y compris les fichiers ajoutés ou supprimés.
        # Un dépôt temporaire évite de dépendre de la configuration du dépôt utilisateur.
        subprocess.run(["git", "init", "-q"], cwd=dossier, check=True, capture_output=True)
        commande = ["git", "apply"]
        details = subprocess.run(
            commande + ["--numstat", "-z"], input=patch, text=True,
            cwd=dossier, capture_output=True, check=True,
        ).stdout
        champs = details.rstrip("\0").split("\t")
        if len(champs) != 3 or champs[2] != TEST or not all(x.isdecimal() for x in champs[:2]):
            raise ValueError(f"Le patch doit modifier uniquement {TEST}.")
        test = dossier / TEST
        original = test.read_bytes()
        subprocess.run(commande + ["--check"], input=patch, text=True, cwd=dossier,
                       capture_output=True, check=True)
        subprocess.run(commande, input=patch, text=True, cwd=dossier,
                       capture_output=True, check=True)
        if not test.is_file() or test.is_symlink() or test.read_bytes() == original:
            raise ValueError("Le patch doit modifier le contenu du fichier de test existant.")
        apres = executer_tests(dossier)
    return {
        "scenario": cas,
        "avant": avant,
        "apres": apres,
        "statut": "revue_metier_requise" if apres["code"] == 0 else "echec_apres_patch",
        "duree_secondes": round(time.perf_counter() - debut, 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cas", choices=NOMS)
    parser.add_argument("patch", type=Path, help="Diff unifié dont le code a été relu")
    args = parser.parse_args()
    try:
        bilan = verifier(args.cas, args.patch.read_text(encoding="utf-8"))
    except (OSError, ValueError, subprocess.SubprocessError) as erreur:
        print(json.dumps({"statut": "verification_impossible",
                          "detail": getattr(erreur, "stderr", None) or str(erreur)},
                         ensure_ascii=False))
        return 2
    print(json.dumps(bilan, ensure_ascii=False, indent=2))
    return int(bilan["apres"]["code"] != 0)


if __name__ == "__main__":
    sys.exit(main())
