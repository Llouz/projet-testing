#!/usr/bin/env bash
set +x
set -euo pipefail

if [[ $# -ne 3 ]]; then
    printf 'Usage : bash %s DEPOT_MAIN DEPOT_MULTI PYTHON\n' "$0" >&2
    exit 2
fi

principal=$(realpath "$1")/"système sous test"
multi=$(realpath "$2")/"système sous test"
python_s3=$(realpath -s "$3")

if [[ ! -f "$principal/analyse_ia/analyser.py" ||
      ! -f "$multi/multi_agents/orchestrateur.py" ||
      ! -x "$python_s3" ]]; then
    printf 'Vérifie les deux chemins de dépôt et celui du Python du projet.\n' >&2
    exit 2
fi

# Un statut HTTP prouve que le serveur est joignable avant toute authentification.
if ! curl --silent --show-error --max-time 15 --output /dev/null \
    https://api.groq.com/openai/v1/models; then
    printf 'Groq est inaccessible depuis ce terminal. Aucun appel authentifié.\n' >&2
    exit 2
fi

if [[ -z ${GROQ_API_KEY:-} ]]; then
    read -rsp 'Clé Groq : ' GROQ_API_KEY
    printf '\n'
fi
if [[ -z "$GROQ_API_KEY" ]]; then
    printf 'Clé Groq absente.\n' >&2
    exit 2
fi
export GROQ_API_KEY

journaux=$(mktemp -d "${TMPDIR:-/tmp}/s3-campagne.XXXXXXXX")
printf 'Journaux de la campagne : %s\n' "$journaux"
echecs=0

for cas in 14 15 16 17 18 19; do
    printf 'Cas %s, un appel\n' "$cas"
    if ! (cd "$principal" && "$python_s3" -B analyse_ia/analyser.py "$cas" \
        --fournisseur groq --modele openai/gpt-oss-20b --prompt v6) \
        >"$journaux/main-$cas.log" 2>&1; then
        echecs=$((echecs + 1))
        printf 'Incident sur main, cas %s. Voir le journal.\n' "$cas"
    fi
done

for cas in 14 15 16 17 18 19; do
    printf 'Cas %s, multi-agents\n' "$cas"
    if ! (cd "$multi" && "$python_s3" -B multi_agents/orchestrateur.py "$cas" \
        --modele openai/gpt-oss-20b) >"$journaux/multi-$cas.log" 2>&1; then
        echecs=$((echecs + 1))
        printf 'Incident sur multi-agents, cas %s. Voir le journal.\n' "$cas"
    fi
done

unset GROQ_API_KEY
printf 'Campagne terminée avec %s exécution(s) en erreur. Journaux : %s\n' "$echecs" "$journaux"
(( echecs == 0 ))
