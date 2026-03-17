"""
screens/historique.py — Liste et detail des ventes passees.
"""

from kivy.uix.screenmanager import Screen
from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton
from kivymd.uix.dialog import MDDialog

import database as db
from utils.helpers import format_montant, format_date, generer_recu

KV_HISTORIQUE = """
<HistoriqueScreen>:
    name: 'historique'
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: 'Historique des Ventes'
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            left_action_items: [['arrow-left', lambda x: app.go_screen('accueil')]]

        ScrollView:
            MDList:
                id: liste_historique
"""


class HistoriqueScreen(Screen):
    def on_enter(self):
        Clock.schedule_once(lambda dt: self.refresh(), 0.1)

    def refresh(self):
        from kivymd.uix.list import TwoLineListItem
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        container = self.ids.liste_historique
        container.clear_widgets()
        ventes = db.get_all_ventes(limit=100)
        if not ventes:
            container.add_widget(MDLabel(
                text='Aucune vente enregistree.',
                halign='center',
                theme_text_color='Secondary',
                size_hint_y=None,
                height=dp(80),
            ))
            return
        for v in ventes:
            item = TwoLineListItem(
                text=f"Vente #{v['id']} - {format_montant(v['total_ttc'], symbole)}",
                secondary_text=f"{format_date(v['date'])}  |  {v['paiement']}",
                on_release=lambda x, vid=v['id']: self.show_detail(vid),
            )
            container.add_widget(item)

    def show_detail(self, vente_id):
        params = db.get_parametres()
        vente = db.get_vente_detail(vente_id)
        recu = generer_recu(vente, params)
        dlg = MDDialog(
            title=f"Detail Vente #{vente_id}",
            text=recu,
            buttons=[MDFlatButton(text='FERMER', on_release=lambda x: dlg.dismiss())],
        )
        dlg.open()