"""
main.py — Point d'entrée de Boutique Gestion v2.
Application mobile Android de gestion de magasin, 100 % hors ligne.
KivyMD (Material Design) + SQLite.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty
from kivymd.app import MDApp
from kivy.uix.screenmanager import ScreenManager, SlideTransition

# ── Import des écrans ──────────────────────────────────────
from screens.accueil    import AccueilScreen,    KV_ACCUEIL
from screens.produits   import ProduitsScreen,   KV_PRODUITS
from screens.ventes     import VentesScreen,     KV_VENTES
from screens.historique import HistoriqueScreen, KV_HISTORIQUE
from screens.caisse     import CaisseScreen,     KV_CAISSE
from screens.parametres import ParametresScreen, KV_PARAMETRES
from screens.rapports   import RapportsScreen,   KV_RAPPORTS
from screens.clients    import ClientsScreen,    KV_CLIENTS
from screens.reappro    import ReapproScreen,    KV_REAPPRO

import database as db

# ── KV principal ──────────────────────────────────────────
KV_MAIN = """
BoxLayout:
    orientation: 'vertical'

    ScreenManager:
        id: screen_manager
        AccueilScreen:
        ProduitsScreen:
        VentesScreen:
        HistoriqueScreen:
        CaisseScreen:
        ParametresScreen:
        RapportsScreen:
        ClientsScreen:
        ReapproScreen:

    MDBottomNavigation:
        id: bottom_nav
        selected_color_background: app.theme_cls.primary_color
        text_color_active: 1, 1, 1, 1
        panel_color: 1, 1, 1, 1

        MDBottomNavigationItem:
            name: 'nav_accueil'
            text: 'Accueil'
            icon: 'home'
            on_tab_press: app.go_screen('accueil')

        MDBottomNavigationItem:
            name: 'nav_ventes'
            text: 'Caisse'
            icon: 'cash-register'
            on_tab_press: app.go_screen('ventes')

        MDBottomNavigationItem:
            name: 'nav_produits'
            text: 'Stock'
            icon: 'package-variant'
            on_tab_press: app.go_screen('produits')

        MDBottomNavigationItem:
            name: 'nav_clients'
            text: 'Clients'
            icon: 'account-group'
            on_tab_press: app.go_screen('clients')

        MDBottomNavigationItem:
            name: 'nav_rapports'
            text: 'Rapports'
            icon: 'chart-bar'
            on_tab_press: app.go_screen('rapports')
"""


class BoutiqueApp(MDApp):
    """Application principale Boutique Gestion."""

    nom_boutique = StringProperty("Ma Boutique")

    def build(self):
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.primary_hue = "700"
        self.theme_cls.accent_palette = "Amber"
        self.theme_cls.theme_style = "Light"

        db.init_db()
        db._ensure_clients_table()
        params = db.get_parametres()
        self.nom_boutique = params.get('nom_boutique', 'Ma Boutique')

        for kv in [
            KV_ACCUEIL, KV_PRODUITS, KV_VENTES, KV_HISTORIQUE,
            KV_CAISSE, KV_PARAMETRES, KV_RAPPORTS, KV_CLIENTS, KV_REAPPRO,
        ]:
            Builder.load_string(kv)

        root = Builder.load_string(KV_MAIN)
        self._sm = root.ids.screen_manager
        self._sm.transition = SlideTransition()
        return root

    def go_screen(self, name, direction='left'):
        self._sm.transition.direction = direction
        self._sm.current = name

    def on_start(self):
        faibles = db.get_produits_stock_faible()
        if faibles:
            from kivymd.uix.snackbar import Snackbar
            Snackbar(
                text=f"⚠️ {len(faibles)} article(s) en stock faible",
                snackbar_x="8dp",
                snackbar_y="72dp",
                size_hint_x=0.95,
                duration=5,
            ).open()

        try:
            clients = db.get_all_clients()
            credits = [c for c in clients if c['credit_solde'] > 0]
            if credits:
                from kivymd.uix.snackbar import Snackbar
                from kivy.clock import Clock
                Clock.schedule_once(lambda dt: Snackbar(
                    text=f"💳 {len(credits)} client(s) avec crédit en cours",
                    snackbar_x="8dp",
                    snackbar_y="72dp",
                    size_hint_x=0.95,
                    duration=4,
                ).open(), 6)
        except Exception:
            pass


if __name__ == '__main__':
    BoutiqueApp().run()