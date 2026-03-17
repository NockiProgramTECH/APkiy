"""
utils/helpers.py — Fonctions utilitaires partagées.
"""

import json
import os
from datetime import datetime


def format_montant(montant: float, symbole: str = 'F') -> str:
    """Formate un montant avec séparateur de milliers."""
    try:
        return f"{montant:,.0f} {symbole}".replace(',', ' ')
    except Exception:
        return f"0 {symbole}"


def format_date(date_str: str) -> str:
    """Convertit une date ISO en format lisible."""
    try:
        dt = datetime.fromisoformat(date_str)
        return dt.strftime('%d/%m/%Y %H:%M')
    except Exception:
        return date_str


def format_quantite(qte: float, unite: str) -> str:
    """Affiche la quantité avec son unité."""
    if qte == int(qte):
        return f"{int(qte)} {unite}"
    return f"{qte:.2f} {unite}"


def generer_recu(vente: dict, params: dict, client_nom: str = '') -> str:
    """Génère un reçu texte simple prêt à être affiché ou imprimé."""
    symbole = params.get('monnaie_symbole', 'F')
    nom_boutique = params.get('nom_boutique', 'Ma Boutique')

    lignes_txt = []
    for l in vente.get('lignes', []):
        ligne = (
            f"  {l.get('produit_nom','')[:20]:<20} "
            f"{l['quantite']} {l.get('unite',''):<6} "
            f"x {l['prix_unit']:>8.0f} = {l['total_ligne']:>10.0f} {symbole}"
        )
        lignes_txt.append(ligne)

    tva_ligne = ''
    if vente.get('tva_taux', 0) > 0:
        tva_montant = vente['total_ttc'] - vente['total_ht']
        tva_ligne = f"  TVA ({vente['tva_taux']}%)          {tva_montant:>10.0f} {symbole}\n"

    client_ligne = f"Client : {client_nom}\n" if client_nom else ''
    paiement = vente.get('paiement', 'espèces')
    credit_note = "  ⚠️ VENTE À CRÉDIT\n" if paiement == 'crédit' else ''

    recu = f"""
{'=' * 44}
        {nom_boutique}
{'=' * 44}
Reçu N°: {vente['id']}
Date   : {format_date(vente['date'])}
{client_ligne}{'─' * 44}
ARTICLE              QTÉ    PRIX U      TOTAL
{'─' * 44}
{chr(10).join(lignes_txt)}
{'─' * 44}
  Sous-total                  {vente['total_ht']:>10.0f} {symbole}
{tva_ligne}  TOTAL TTC                   {vente['total_ttc']:>10.0f} {symbole}
{'─' * 44}
  Paiement : {paiement}
{credit_note}{'=' * 44}
        Merci de votre confiance !
{'=' * 44}
"""
    return recu


def exporter_json(filepath: str) -> bool:
    """Exporte toutes les données en JSON."""
    try:
        from database import get_all_produits, get_all_ventes, get_mouvements_caisse, get_parametres
        data = {
            'export_date': datetime.now().isoformat(),
            'parametres': get_parametres(),
            'produits': get_all_produits(),
            'ventes': get_all_ventes(limit=10000),
            'caisse': get_mouvements_caisse(limit=10000),
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        return True
    except Exception as e:
        print(f"Erreur export JSON: {e}")
        return False