"""Préparation commune des scénarios S3."""
from pathlib import Path
import shutil

if __package__:
    from .cas_evaluation import CAS, modifier_cas
else:
    from cas_evaluation import CAS, modifier_cas

RACINE = Path(__file__).resolve().parent.parent
TEST = "tests/test_commandes_pharmacie.py"
NOMS = {'01': '01_renommage', '02': '02_bug_reception', '03': '03_renommage_reception', '04': '04_bug_stock', '05': '05_changement_donnee', '06': '06_bug_acces', '07': '07_statut_ambigu', '08': '08_changement_reponse', '09': '09_bug_stock_reception', '10': '10_quantite_ambigue', '11': '11_champ_distributeur', '12': '12_bug_confidentialite', '13': '13_limite_ambigue'}

NOMS.update(dict.fromkeys(CAS, NOMS["01"]))


def copier_initial(cas, dossier, racine=RACINE):
    source = racine / "scenarios" / NOMS[cas] / "version_initiale"
    shutil.copytree(source, dossier, dirs_exist_ok=True)
    if cas == "14":
        test = dossier / TEST
        texte = test.read_text(encoding="utf-8")
        test.write_text(texte.replace(
            "confirmer_reception(commande.id, db, pharmacie_id=1)",
            "confirmer_reception(id=commande.id, db=db, pharmacie_id=1)",
        ), encoding="utf-8")

    if cas == "21":
        test = dossier / TEST
        texte = test.read_text(encoding="utf-8")
        appel = "\n    confirmer_reception(commande.id, db, pharmacie_id=1)\n"
        if texte.count(appel) != 1:
            raise ValueError("Le test initial de réception ne correspond pas au cas 21.")
        test.write_text(texte.replace(
            appel,
            "\n    resultat = confirmer_reception(commande.id, db, pharmacie_id=1)\n"
            '    assert resultat == {"message": "Commande reçue et stock mis à jour"}\n',
        ), encoding="utf-8")


def preparer(cas, dossier, racine=RACINE):
    copier_initial(cas, dossier, racine)
    code_path = dossier / 'backend/routes/pharmacie.py'
    ancien = code_path.read_text(encoding='utf-8')
    if cas in CAS:
        nouveau = modifier_cas(cas, ancien)
        code_path.write_text(nouveau, encoding="utf-8")
        return ancien, nouveau
    changements = {'01': ('def commander(', 'def passer_commande('), '02': ('commande.statut = "reçue"', 'commande.statut = "en_attente"'), '03': ('def confirmer_reception(', 'def enregistrer_reception('), '04': ('stock.quantite < data.quantite', 'stock.quantite > data.quantite')}
    changements['05'] = ('    quantite: int\n    distributeur_id: int', '    quantite_commandee: int\n    distributeur_id: int')
    changements['06'] = ('if not commande or commande.pharmacie_id != pharmacie_id:', 'if not commande:')
    changements['07'] = ('statut="en_attente"', 'statut="validée"')
    changements['08'] = ('return {"message": "Commande envoyée au distributeur", "commande": commande}', 'return {"confirmation": "Commande envoyée au distributeur", "commande": commande}')
    changements['09'] = ('stock.quantite += commande.quantite', 'stock.quantite -= commande.quantite')
    changements['10'] = ('stock.quantite += commande.quantite', 'stock.quantite += 2 * commande.quantite')
    changements['11'] = ('    distributeur_id: int\n', '    fournisseur_id: int\n')
    changements['12'] = ('return db.query(models.CommandePharmacie).filter_by(pharmacie_id=pharmacie_id).all()', 'return db.query(models.CommandePharmacie).all()')
    changements['13'] = ('stock.quantite < data.quantite', 'stock.quantite <= data.quantite')
    avant, apres = changements[cas]
    if ancien.count(avant) != 1:
        raise ValueError('Le scénario ne correspond pas à sa version de référence.')
    nouveau = ancien.replace(avant, apres)
    if cas == '11':
        if nouveau.count('data.distributeur_id') != 3:
            raise ValueError('Utilisations du distributeur inattendues.')
        nouveau = nouveau.replace('data.distributeur_id', 'data.fournisseur_id')
    if cas == '05':
        if nouveau.count('data.quantite') != 2:
            raise ValueError('Utilisations de la quantité inattendues.')
        nouveau = nouveau.replace('data.quantite', 'data.quantite_commandee')
    code_path.write_text(nouveau, encoding='utf-8')
    return ancien, nouveau
