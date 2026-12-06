"""Changements et faits publics des scénarios réservés à la comparaison."""

# Tous les cas repartent de la même version initiale. Les décisions de
# référence sont conservées séparément, dans presentation/.
CAS = {
    "14": (
        'def confirmer_reception(id: int,',
        'def confirmer_reception(commande_id: int = Path(alias="id"),',
        'Évolution d’interface approuvée : le paramètre Python de réception '
        'est renommé commande_id. La route HTTP et le comportement métier restent identiques.',
    ),
    "15": (
        'status_code=400, detail="Stock insuffisant chez le distributeur"',
        'status_code=409, detail="Stock insuffisant chez le distributeur"',
        'Évolution d’interface approuvée : un stock distributeur insuffisant '
        'renvoie 409. La commande doit rester refusée et aucune commande ne doit être enregistrée.',
    ),
    "16": (
        'quantite=data.quantite,',
        'quantite=1,',
        'Règle métier supplémentaire : la quantité enregistrée dans une '
        'commande acceptée doit être exactement la quantité demandée.',
    ),
    "17": (
        'if commande.statut != "validée":\n        raise',
        'if commande.statut != "validée":\n'
        '        commande.statut = "reçue"\n        db.commit()\n        raise',
        'Règle métier supplémentaire : le refus de réception d’une commande '
        'non validée ne doit modifier ni son statut ni le stock.',
    ),
    "18": (
        'detail="Distributeur non trouvé"',
        'detail="Fournisseur indisponible"',
        'Règle métier supplémentaire : un distributeur introuvable doit entraîner '
        'le refus de la commande. Le contrat sur le libellé de l’erreur est à confirmer.',
    ),
    "19": (
        'status_code=404, detail="Médicament non trouvé"',
        'status_code=422, detail="Médicament non trouvé"',
        'Règle métier supplémentaire : si le médicament est introuvable, '
        'aucune commande ne doit être créée. Aucun code HTTP contractuel n’est fourni pour ce cas.',
    ),
    "20": (
        'status_code=404, detail="Médicament non trouvé"',
        'status_code=404, detail="Médicament introuvable"',
        'Évolution d’interface approuvée : pour un médicament inconnu, '
        'le libellé devient « Médicament introuvable ». Le statut reste 404 '
        'et aucune commande ne doit être créée.',
    ),
    "21": (
        'return {"message": "Commande reçue et stock mis à jour"}',
        'return {"reception_confirmee": True}',
        'Évolution d’interface approuvée : une réception réussie renvoie '
        'désormais reception_confirmee avec la valeur booléenne true à la place du message. '
        'Le statut de la commande et la mise à jour du stock restent identiques.',
    ),
    "22": (
        '        statut="en_attente"',
        '        statut="en_attente_validation"',
        'Évolution d’interface approuvée : une commande nouvellement créée reçoit '
        'le statut initial en_attente_validation à la place de en_attente. '
        'Les informations de la commande et les règles de réception restent identiques.',
    ),
}


def modifier_cas(cas, code):
    ancien, nouveau, _ = CAS[cas]
    if code.count(ancien) != 1:
        raise ValueError(f"Le code de référence ne correspond pas au cas {cas}.")
    code = code.replace(ancien, nouveau)
    if cas == "14":
        tete, corps = code.split(nouveau, 1)
        # Path conserve le nom du paramètre public de la route HTTP.
        code = "from fastapi import Path\n" + tete + nouveau + corps.replace(
            ".get(id)", ".get(commande_id)", 1,
        )
    return code
