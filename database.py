"""
database.py — Couche d'accès aux données SQLite pour Boutique Gestion.
La base est stockée dans App.user_data_dir pour survivre aux mises à jour APK.
"""

import sqlite3
import os
from datetime import datetime


def get_db_path():
    """Retourne le chemin de la base de données.
    Sur Android, utilise user_data_dir ; sur PC, utilise le répertoire courant.
    """
    try:
        from kivy.app import App
        app = App.get_running_app()
        if app and hasattr(app, 'user_data_dir'):
            return os.path.join(app.user_data_dir, 'boutique.db')
    except Exception:
        pass
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boutique.db')


def get_connection():
    """Ouvre et retourne une connexion SQLite avec row_factory."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ─────────────────────────────────────────────
# Initialisation du schéma
# ─────────────────────────────────────────────

def init_db():
    """Crée toutes les tables si elles n'existent pas encore."""
    conn = get_connection()
    c = conn.cursor()

    # Paramètres globaux de l'application
    c.execute("""
        CREATE TABLE IF NOT EXISTS parametres (
            cle   TEXT PRIMARY KEY,
            valeur TEXT NOT NULL
        )
    """)

    # Catégories de produits
    c.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            nom  TEXT NOT NULL UNIQUE
        )
    """)

    # Produits
    c.execute("""
        CREATE TABLE IF NOT EXISTS produits (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            nom           TEXT NOT NULL,
            prix_vente    REAL NOT NULL DEFAULT 0,
            prix_achat    REAL NOT NULL DEFAULT 0,
            unite         TEXT NOT NULL DEFAULT 'pièce',
            stock         REAL NOT NULL DEFAULT 0,
            stock_min     REAL NOT NULL DEFAULT 5,
            categorie_id  INTEGER REFERENCES categories(id),
            code_barre    TEXT,
            created_at    TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)

    # En-têtes de ventes
    c.execute("""
        CREATE TABLE IF NOT EXISTS ventes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            date        TEXT NOT NULL DEFAULT (datetime('now')),
            total_ht    REAL NOT NULL DEFAULT 0,
            tva_taux    REAL NOT NULL DEFAULT 0,
            total_ttc   REAL NOT NULL DEFAULT 0,
            paiement    TEXT NOT NULL DEFAULT 'espèces',
            note        TEXT
        )
    """)

    # Lignes de vente
    c.execute("""
        CREATE TABLE IF NOT EXISTS lignes_vente (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            vente_id    INTEGER NOT NULL REFERENCES ventes(id) ON DELETE CASCADE,
            produit_id  INTEGER NOT NULL REFERENCES produits(id),
            quantite    REAL NOT NULL,
            prix_unit   REAL NOT NULL,
            total_ligne REAL NOT NULL
        )
    """)

    # Mouvements de caisse (entrées / sorties / dépenses)
    c.execute("""
        CREATE TABLE IF NOT EXISTS caisse (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            date        TEXT NOT NULL DEFAULT (datetime('now')),
            type        TEXT NOT NULL,   -- 'entree', 'sortie', 'depense'
            montant     REAL NOT NULL,
            description TEXT,
            vente_id    INTEGER REFERENCES ventes(id)
        )
    """)

    # Valeurs par défaut des paramètres
    defaults = [
        ('nom_boutique', 'Ma Boutique'),
        ('devise', 'FCFA'),
        ('tva_taux', '0'),
        ('tva_active', '0'),
        ('stock_min_defaut', '5'),
        ('monnaie_symbole', 'F'),
    ]
    for cle, valeur in defaults:
        c.execute("INSERT OR IGNORE INTO parametres (cle, valeur) VALUES (?, ?)", (cle, valeur))

    # Catégories par défaut
    for cat in ['Alimentation', 'Boissons', 'Hygiène', 'Électronique', 'Divers']:
        c.execute("INSERT OR IGNORE INTO categories (nom) VALUES (?)", (cat,))

    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# PRODUITS
# ─────────────────────────────────────────────

def get_all_produits(search=''):
    conn = get_connection()
    if search:
        rows = conn.execute(
            "SELECT p.*, c.nom as categorie_nom FROM produits p "
            "LEFT JOIN categories c ON p.categorie_id = c.id "
            "WHERE p.nom LIKE ? ORDER BY p.nom",
            (f'%{search}%',)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT p.*, c.nom as categorie_nom FROM produits p "
            "LEFT JOIN categories c ON p.categorie_id = c.id ORDER BY p.nom"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_produit(produit_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM produits WHERE id = ?", (produit_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_produit(nom, prix_vente, prix_achat, unite, stock, stock_min, categorie_id=None, code_barre=None):
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO produits (nom, prix_vente, prix_achat, unite, stock, stock_min, categorie_id, code_barre) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (nom, prix_vente, prix_achat, unite, stock, stock_min, categorie_id, code_barre)
    )
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_produit(produit_id, nom, prix_vente, prix_achat, unite, stock, stock_min, categorie_id=None):
    conn = get_connection()
    conn.execute(
        "UPDATE produits SET nom=?, prix_vente=?, prix_achat=?, unite=?, stock=?, stock_min=?, categorie_id=? "
        "WHERE id=?",
        (nom, prix_vente, prix_achat, unite, stock, stock_min, categorie_id, produit_id)
    )
    conn.commit()
    conn.close()


def delete_produit(produit_id):
    conn = get_connection()
    conn.execute("DELETE FROM produits WHERE id = ?", (produit_id,))
    conn.commit()
    conn.close()


def get_produits_stock_faible():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM produits WHERE stock <= stock_min ORDER BY stock ASC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# VENTES
# ─────────────────────────────────────────────

def create_vente(lignes, paiement='espèces', note='', client_id=None):
    """
    lignes : liste de dicts {produit_id, quantite, prix_unit}
    Retourne l'id de la vente créée.
    """
    params = get_parametres()
    tva_active = params.get('tva_active', '0') == '1'
    tva_taux = float(params.get('tva_taux', '0')) if tva_active else 0

    total_ht = sum(l['quantite'] * l['prix_unit'] for l in lignes)
    total_ttc = total_ht * (1 + tva_taux / 100)

    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO ventes (total_ht, tva_taux, total_ttc, paiement, note, client_id) VALUES (?, ?, ?, ?, ?, ?)",
        (total_ht, tva_taux, total_ttc, paiement, note, client_id)
    )
    vente_id = c.lastrowid

    for l in lignes:
        total_ligne = l['quantite'] * l['prix_unit']
        c.execute(
            "INSERT INTO lignes_vente (vente_id, produit_id, quantite, prix_unit, total_ligne) VALUES (?, ?, ?, ?, ?)",
            (vente_id, l['produit_id'], l['quantite'], l['prix_unit'], total_ligne)
        )
        # Déduire le stock
        c.execute(
            "UPDATE produits SET stock = stock - ? WHERE id = ?",
            (l['quantite'], l['produit_id'])
        )

    # Enregistrer l'entrée de caisse
    c.execute(
        "INSERT INTO caisse (type, montant, description, vente_id) VALUES ('entree', ?, ?, ?)",
        (total_ttc, f'Vente #{vente_id}', vente_id)
    )

    conn.commit()
    conn.close()
    return vente_id


def get_all_ventes(limit=50):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM ventes ORDER BY date DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_vente_detail(vente_id):
    conn = get_connection()
    vente = dict(conn.execute("SELECT * FROM ventes WHERE id = ?", (vente_id,)).fetchone())
    lignes = conn.execute(
        "SELECT lv.*, p.nom as produit_nom, p.unite FROM lignes_vente lv "
        "JOIN produits p ON lv.produit_id = p.id WHERE lv.vente_id = ?",
        (vente_id,)
    ).fetchall()
    conn.close()
    vente['lignes'] = [dict(l) for l in lignes]
    return vente


def get_stats_today():
    conn = get_connection()
    today = datetime.now().strftime('%Y-%m-%d')
    row = conn.execute(
        "SELECT COUNT(*) as nb_ventes, COALESCE(SUM(total_ttc),0) as total "
        "FROM ventes WHERE date LIKE ?",
        (f'{today}%',)
    ).fetchone()
    conn.close()
    return dict(row)


def get_stats_month():
    conn = get_connection()
    month = datetime.now().strftime('%Y-%m')
    row = conn.execute(
        "SELECT COUNT(*) as nb_ventes, COALESCE(SUM(total_ttc),0) as total "
        "FROM ventes WHERE date LIKE ?",
        (f'{month}%',)
    ).fetchone()
    conn.close()
    return dict(row)


# ─────────────────────────────────────────────
# CAISSE / DÉPENSES
# ─────────────────────────────────────────────

def add_mouvement_caisse(type_, montant, description=''):
    """type_ : 'entree', 'sortie', 'depense'"""
    conn = get_connection()
    conn.execute(
        "INSERT INTO caisse (type, montant, description) VALUES (?, ?, ?)",
        (type_, montant, description)
    )
    conn.commit()
    conn.close()


def get_solde_caisse():
    conn = get_connection()
    entrees = conn.execute(
        "SELECT COALESCE(SUM(montant),0) as s FROM caisse WHERE type='entree'"
    ).fetchone()['s']
    sorties = conn.execute(
        "SELECT COALESCE(SUM(montant),0) as s FROM caisse WHERE type IN ('sortie','depense')"
    ).fetchone()['s']
    conn.close()
    return entrees - sorties


def get_mouvements_caisse(limit=30):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM caisse ORDER BY date DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# CATÉGORIES
# ─────────────────────────────────────────────

def get_categories():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM categories ORDER BY nom").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_categorie(nom):
    conn = get_connection()
    conn.execute("INSERT OR IGNORE INTO categories (nom) VALUES (?)", (nom,))
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# PARAMÈTRES
# ─────────────────────────────────────────────

def get_parametres():
    conn = get_connection()
    rows = conn.execute("SELECT cle, valeur FROM parametres").fetchall()
    conn.close()
    return {r['cle']: r['valeur'] for r in rows}


def set_parametre(cle, valeur):
    conn = get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO parametres (cle, valeur) VALUES (?, ?)",
        (cle, str(valeur))
    )
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# CLIENTS
# ─────────────────────────────────────────────

def _ensure_clients_table():
    """Crée la table clients si elle n'existe pas (migration safe)."""
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            nom           TEXT NOT NULL,
            telephone     TEXT,
            adresse       TEXT,
            credit_solde  REAL NOT NULL DEFAULT 0,
            created_at    TEXT NOT NULL DEFAULT (datetime('now'))
        )
    """)
    # Ajouter colonne client_id à ventes si absente
    try:
        conn.execute("ALTER TABLE ventes ADD COLUMN client_id INTEGER REFERENCES clients(id)")
    except Exception:
        pass  # Colonne déjà présente
    conn.commit()
    conn.close()


def get_all_clients(search=''):
    _ensure_clients_table()
    conn = get_connection()
    if search:
        rows = conn.execute(
            "SELECT * FROM clients WHERE nom LIKE ? OR telephone LIKE ? ORDER BY nom",
            (f'%{search}%', f'%{search}%')
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM clients ORDER BY nom").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_client(client_id):
    _ensure_clients_table()
    conn = get_connection()
    row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_client(nom, telephone='', adresse=''):
    _ensure_clients_table()
    conn = get_connection()
    c = conn.cursor()
    c.execute(
        "INSERT INTO clients (nom, telephone, adresse) VALUES (?, ?, ?)",
        (nom, telephone, adresse)
    )
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_client(client_id, nom, telephone='', adresse=''):
    _ensure_clients_table()
    conn = get_connection()
    conn.execute(
        "UPDATE clients SET nom=?, telephone=?, adresse=? WHERE id=?",
        (nom, telephone, adresse, client_id)
    )
    conn.commit()
    conn.close()


def regler_credit_client(client_id, montant):
    """Réduit le crédit d'un client du montant payé."""
    _ensure_clients_table()
    conn = get_connection()
    conn.execute(
        "UPDATE clients SET credit_solde = MAX(0, credit_solde - ?) WHERE id=?",
        (montant, client_id)
    )
    conn.commit()
    conn.close()


def ajouter_credit_client(client_id, montant):
    """Augmente le crédit d'un client (vente à crédit)."""
    _ensure_clients_table()
    conn = get_connection()
    conn.execute(
        "UPDATE clients SET credit_solde = credit_solde + ? WHERE id=?",
        (montant, client_id)
    )
    conn.commit()
    conn.close()


def get_ventes_client(client_id, limit=20):
    _ensure_clients_table()
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM ventes WHERE client_id = ? ORDER BY date DESC LIMIT ?",
        (client_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# STOCK — RÉAPPROVISIONNEMENT
# ─────────────────────────────────────────────

def reapprovisionner(produit_id, quantite, cout_unitaire=0, fournisseur='', note=''):
    """
    Ajoute du stock et enregistre un mouvement de caisse (sortie si coût > 0).
    Retourne l'id du mouvement créé.
    """
    conn = get_connection()
    c = conn.cursor()
    # Mise à jour du stock
    c.execute(
        "UPDATE produits SET stock = stock + ? WHERE id = ?",
        (quantite, produit_id)
    )
    # Enregistrer la dépense si coût fourni
    mouvement_id = None
    if cout_unitaire > 0:
        total_cout = quantite * cout_unitaire
        desc = f"Réappro produit #{produit_id}"
        if fournisseur:
            desc += f" — {fournisseur}"
        if note:
            desc += f" ({note})"
        c.execute(
            "INSERT INTO caisse (type, montant, description) VALUES ('depense', ?, ?)",
            (total_cout, desc)
        )
        mouvement_id = c.lastrowid
    conn.commit()
    conn.close()
    return mouvement_id


def get_historique_stock(produit_id, limit=20):
    """Retourne les mouvements de stock liés à ce produit."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT lv.quantite, lv.prix_unit, v.date, v.paiement "
        "FROM lignes_vente lv JOIN ventes v ON lv.vente_id = v.id "
        "WHERE lv.produit_id = ? ORDER BY v.date DESC LIMIT ?",
        (produit_id, limit)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# RAPPORTS AVANCÉS
# ─────────────────────────────────────────────

def get_stats_periode(date_debut, date_fin=None):
    """Statistiques complètes sur une période."""
    conn = get_connection()
    if date_fin:
        cond = f"date BETWEEN '{date_debut}' AND '{date_fin}'"
    else:
        cond = f"date LIKE '{date_debut}%'"

    row = conn.execute(
        f"SELECT COUNT(*) as nb_ventes, "
        f"COALESCE(SUM(total_ht),0) as total_ht, "
        f"COALESCE(SUM(total_ttc),0) as total_ttc "
        f"FROM ventes WHERE {cond}"
    ).fetchone()

    depenses = conn.execute(
        f"SELECT COALESCE(SUM(montant),0) as s FROM caisse WHERE type IN ('sortie','depense') AND {cond}"
    ).fetchone()['s']

    conn.close()
    res = dict(row)
    res['total_depenses'] = depenses
    res['resultat_net'] = res['total_ttc'] - depenses
    return res