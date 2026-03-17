"""
models.py — Structures de données pour Boutique Gestion.
Ces dataclasses servent de contrat entre la base et l'interface.
"""

from dataclasses import dataclass, field
from typing import List, Optional
from datetime import datetime


# Unités disponibles (affichées dans les menus déroulants)
UNITES = ['pièce', 'kg', 'g', 'litre', 'ml', 'mètre', 'cm', 'boîte', 'sachet', 'carton']

# Modes de paiement
PAIEMENTS = ['espèces', 'mobile money', 'carte', 'crédit']


@dataclass
class Produit:
    id: Optional[int] = None
    nom: str = ''
    prix_vente: float = 0.0
    prix_achat: float = 0.0
    unite: str = 'pièce'
    stock: float = 0.0
    stock_min: float = 5.0
    categorie_id: Optional[int] = None
    categorie_nom: str = ''
    code_barre: Optional[str] = None
    created_at: str = ''

    @property
    def stock_faible(self) -> bool:
        return self.stock <= self.stock_min

    @property
    def marge(self) -> float:
        return self.prix_vente - self.prix_achat

    @classmethod
    def from_dict(cls, d: dict) -> 'Produit':
        return cls(
            id=d.get('id'),
            nom=d.get('nom', ''),
            prix_vente=float(d.get('prix_vente', 0)),
            prix_achat=float(d.get('prix_achat', 0)),
            unite=d.get('unite', 'pièce'),
            stock=float(d.get('stock', 0)),
            stock_min=float(d.get('stock_min', 5)),
            categorie_id=d.get('categorie_id'),
            categorie_nom=d.get('categorie_nom', ''),
            code_barre=d.get('code_barre'),
            created_at=d.get('created_at', ''),
        )


@dataclass
class LigneVente:
    produit_id: int
    produit_nom: str
    quantite: float
    prix_unit: float
    unite: str = 'pièce'

    @property
    def total(self) -> float:
        return self.quantite * self.prix_unit


@dataclass
class Vente:
    id: Optional[int] = None
    date: str = ''
    total_ht: float = 0.0
    tva_taux: float = 0.0
    total_ttc: float = 0.0
    paiement: str = 'espèces'
    note: str = ''
    lignes: List[LigneVente] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> 'Vente':
        v = cls(
            id=d.get('id'),
            date=d.get('date', ''),
            total_ht=float(d.get('total_ht', 0)),
            tva_taux=float(d.get('tva_taux', 0)),
            total_ttc=float(d.get('total_ttc', 0)),
            paiement=d.get('paiement', 'espèces'),
            note=d.get('note', '') or '',
        )
        for l in d.get('lignes', []):
            v.lignes.append(LigneVente(
                produit_id=l['produit_id'],
                produit_nom=l.get('produit_nom', ''),
                quantite=float(l['quantite']),
                prix_unit=float(l['prix_unit']),
                unite=l.get('unite', 'pièce'),
            ))
        return v


@dataclass
class MouvementCaisse:
    id: Optional[int] = None
    date: str = ''
    type: str = 'entree'   # entree / sortie / depense
    montant: float = 0.0
    description: str = ''
    vente_id: Optional[int] = None

    @classmethod
    def from_dict(cls, d: dict) -> 'MouvementCaisse':
        return cls(
            id=d.get('id'),
            date=d.get('date', ''),
            type=d.get('type', 'entree'),
            montant=float(d.get('montant', 0)),
            description=d.get('description', '') or '',
            vente_id=d.get('vente_id'),
        )