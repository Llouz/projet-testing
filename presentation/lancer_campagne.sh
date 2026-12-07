#!/usr/bin/env bash
set +x
set -euo pipefail

if [[ $# -ne 3 && $# -ne 4 ]]; then
    printf 'Usage : bash %s DEPOT_MAIN DEPOT_MULTI PYTHON [JOURNAUX_A_REPRENDRE|--reparations|--evaluation-independante|--demo-10-cas|--demo-agent-unique|--demo-multi-agents]\n' "$0" >&2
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

reparations=false
approches=(main multi)
cas_a_tester=(14 15 16 17 18 19)
if [[ ${4:-} == --reparations ]]; then
    reparations=true
    cas_a_tester=(14 15)
elif [[ ${4:-} == --evaluation-independante ]]; then
    reparations=true
    cas_a_tester=(20 21 22)
elif [[ ${4:-} == --demo-10-cas || ${4:-} == --demo-agent-unique || ${4:-} == --demo-multi-agents ]]; then
    reparations=true
    cas_a_tester=({13..22})
    case "${4:-}" in
        --demo-agent-unique) approches=(main) ;;
        --demo-multi-agents) approches=(multi) ;;
    esac
fi
cas_a_lancer=()
for approche in "${approches[@]}"; do
    for cas in "${cas_a_tester[@]}"; do
        if [[ $# -eq 4 && $reparations == false ]]; then
            journal="$4/$approche-$cas.log"
            if [[ ! -f "$journal" ]] || ! grep -Eq '^(Tentative [0-9]+ enregistrée|Journal :)' "$journal"; then
                printf 'Campagne initiale incomplète : %s\n' "$journal" >&2
                exit 2
            fi
            if ! grep -Eq '^Erreur API : .*Rate limit reached|^\{"type": "http", "code": 429,' "$journal"; then
                continue
            fi
        fi
        cas_a_lancer+=("$approche:$cas")
    done
done
if [[ ${#cas_a_lancer[@]} -eq 0 ]]; then
    printf 'Aucun cas bloqué par le quota dans ces journaux.\n'
    exit 0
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
if [[ $# -eq 4 && $reparations == false ]]; then
    cp -- "$4"/{main,multi}-{14,15,16,17,18,19}.log "$journaux/"
fi

for essai in "${cas_a_lancer[@]}"; do
    approche=${essai%:*}
    cas=${essai#*:}
    if [[ $# -eq 4 ]]; then
        printf 'Cas %s, %s : pause de 60 s pour le quota Groq.\n' "$cas" "$approche"
        sleep 60
    fi
    printf 'Cas %s, %s\n' "$cas" "$approche"
    if [[ "$approche" == main ]]; then
        depot=$principal
        version=v6
        if [[ $reparations == true ]]; then version=v8; fi
        commande=(analyse_ia/analyser.py "$cas" --fournisseur groq
                  --modele openai/gpt-oss-20b --prompt "$version")
    else
        depot=$multi
        commande=(multi_agents/orchestrateur.py "$cas" --modele openai/gpt-oss-20b)
        if [[ $reparations == true ]]; then commande+=(--lignes); fi
    fi
    if ! (cd "$depot" && "$python_s3" -B "${commande[@]}") \
        >"$journaux/$approche-$cas.log" 2>&1; then
        echecs=$((echecs + 1))
        printf 'Incident sur %s, cas %s. Voir le journal.\n' "$approche" "$cas"
    fi
done

unset GROQ_API_KEY
printf 'Campagne terminée avec %s exécution(s) en erreur. Journaux : %s\n' "$echecs" "$journaux"
(( echecs == 0 ))
