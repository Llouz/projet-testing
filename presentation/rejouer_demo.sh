#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
    printf 'Usage : bash %s CHEMIN_PYTHON\n' "$0" >&2
    exit 2
fi
python_s3=$(realpath -s "$1")
presentation=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
temporaire=$(mktemp -d)
trap 'rm -rf -- "$temporaire"' EXIT
cd "$presentation/../système sous test"

for exemple in main-21 multi-21; do
    printf '\n=== %s : correction de la réponse de réception ===\n' "$exemple"
    patch="$temporaire/$exemple.diff"
    "$python_s3" -B analyse_ia/generer_patch.py 21 "$presentation/rejeu/$exemple.json" > "$patch"
    cat "$patch"
    "$python_s3" -B analyse_ia/verifier_patch.py 21 "$patch" |
        "$python_s3" -c 'import json, sys; r=json.load(sys.stdin); print("Avant :", r["avant"]["sortie"].splitlines()[-1]); print("Après :", r["apres"]["sortie"].splitlines()[-1]); print("Verdict :", r["statut"])'
done

printf '\n=== main-22 : rejet du texte original incomplet ===\n'
if "$python_s3" -B analyse_ia/generer_patch.py 22 "$presentation/rejeu/main-22.json" \
    > "$temporaire/main-22.diff" 2> "$temporaire/main-22.err"; then
    printf 'Le générateur a accepté une modification qui devait être rejetée.\n' >&2
    exit 1
fi
grep -F 'Le texte original ne correspond pas à la ligne 39.' "$temporaire/main-22.err"
