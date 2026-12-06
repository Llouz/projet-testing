"""Chronomètre une réparation de test effectuée par une personne."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import time
from datetime import datetime, timezone

from cas_evaluation import CAS
from scenario import TEST, preparer
from verifier_patch import executer_tests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cas", choices=("20", "21", "22"))
    parser.add_argument("journal", type=Path, help="Nouveau fichier JSON de résultats")
    parser.add_argument("--editeur", default=os.environ.get("VISUAL") or os.environ.get("EDITOR") or "nano",
                        help="Éditeur qui attend la fermeture du fichier")
    args = parser.parse_args()
    if args.journal.exists():
        parser.error("Le journal existe déjà. Choisissez un nouveau fichier.")
    editeur = shlex.split(args.editeur)
    if not editeur:
        parser.error("Aucun éditeur indiqué.")

    with tempfile.TemporaryDirectory(prefix="s3-manuel-") as chemin:
        dossier = Path(chemin)
        preparer(args.cas, dossier)
        test = dossier / TEST
        # Git suit le fichier de test uniquement pour exporter son diff.
        subprocess.run(["git", "init", "-q"], cwd=dossier, check=True)
        subprocess.run(["git", "add", "--", TEST], cwd=dossier, check=True)
        avant = executer_tests(dossier)
        if avant["code"] != 1:
            parser.error("Le scénario préparé ne présente pas un échec pytest reproductible.")

        input("Appuyez sur Entrée pour découvrir le cas et démarrer le chronomètre. ")
        debut = time.perf_counter()
        print(CAS[args.cas][2], "\n", avant["sortie"], flush=True)
        essais = []
        while True:
            subprocess.run([*editeur, str(test)], cwd=dossier, check=True)
            resultat = executer_tests(dossier)
            essais.append(resultat)
            print(resultat["sortie"], flush=True)
            if resultat["code"] == 0:
                break
            if input("Réessayer ? [o/N] ").strip().lower() != "o":
                break
        duree = round(time.perf_counter() - debut, 3)
        diff = subprocess.check_output(["git", "diff", "--no-ext-diff", "--", TEST],
                                       cwd=dossier, text=True)

    journal = {
        "cas": args.cas,
        "methode": "manuelle",
        "date_utc": datetime.now(timezone.utc).isoformat(),
        "duree_secondes": duree,
        "avant": avant,
        "essais": essais,
        "diff": diff,
        "statut": "revue_metier_requise" if essais[-1]["code"] == 0 else "echec",
    }
    with args.journal.open("x", encoding="utf-8") as fichier:
        json.dump(journal, fichier, ensure_ascii=False, indent=2)
    print(f"{journal['statut']} après {duree:.3f} s. Journal : {args.journal}")


if __name__ == "__main__":
    main()
