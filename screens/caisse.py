"""
screens/caisse.py — Gestion de la caisse : entrees, sorties, depenses.
"""

from kivy.uix.screenmanager import Screen
from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField

import database as db
from utils.helpers import format_montant, format_date

KV_CAISSE = """
<CaisseScreen>:
    name: 'caisse'
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: 'Gestion Caisse'
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            left_action_items: [['arrow-left', lambda x: app.go_screen('accueil')]]

        MDBoxLayout:
            orientation: 'horizontal'
            size_hint_y: None
            height: dp(80)
            padding: dp(12)
            spacing: dp(8)

            MDCard:
                md_bg_color: 0.1, 0.6, 0.4, 1
                elevation: 3
                radius: [dp(8)]
                padding: dp(8)
                orientation: 'vertical'
                MDLabel:
                    text: 'Solde'
                    font_style: 'Caption'
                    theme_text_color: 'Custom'
                    text_color: 1, 1, 1, 1
                    halign: 'center'
                MDLabel:
                    id: lbl_solde
                    text: '0 F'
                    font_style: 'H6'
                    bold: True
                    theme_text_color: 'Custom'
                    text_color: 1, 1, 1, 1
                    halign: 'center'

        MDBoxLayout:
            orientation: 'horizontal'
            size_hint_y: None
            height: dp(52)
            padding: dp(8), dp(4)
            spacing: dp(8)

            MDRaisedButton:
                text: '+ Entree'
                size_hint_x: 0.33
                md_bg_color: 0.1, 0.6, 0.4, 1
                on_release: root.open_form('entree')

            MDRaisedButton:
                text: '- Sortie'
                size_hint_x: 0.33
                md_bg_color: 0.9, 0.4, 0.2, 1
                on_release: root.open_form('sortie')

            MDRaisedButton:
                text: 'Depense'
                size_hint_x: 0.34
                md_bg_color: 0.5, 0.2, 0.7, 1
                on_release: root.open_form('depense')

        ScrollView:
            MDList:
                id: liste_mouvements
"""


class CaisseScreen(Screen):
    def on_enter(self):
        Clock.schedule_once(lambda dt: self.refresh(), 0.1)

    def refresh(self):
        from kivymd.uix.list import TwoLineListItem
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')

        solde = db.get_solde_caisse()
        self.ids.lbl_solde.text = format_montant(solde, symbole)

        container = self.ids.liste_mouvements
        container.clear_widgets()
        mouvements = db.get_mouvements_caisse(limit=50)
        if not mouvements:
            container.add_widget(MDLabel(
                text='Aucun mouvement enregistre.',
                halign='center',
                theme_text_color='Secondary',
                size_hint_y=None,
                height=dp(60),
            ))
            return
        for m in mouvements:
            signe = '+' if m['type'] == 'entree' else '-'
            item = TwoLineListItem(
                text=f"{signe} {format_montant(m['montant'], symbole)}  [{m['type'].upper()}]",
                secondary_text=f"{format_date(m['date'])}  |  {m.get('description', '') or ''}",
            )
            container.add_widget(item)

    def open_form(self, type_='entree'):
        titres = {
            'entree': 'Entree de caisse',
            'sortie': 'Sortie de caisse',
            'depense': 'Enregistrer une depense',
        }
        f_montant = MDTextField(hint_text='Montant *', input_filter='float')
        f_desc = MDTextField(hint_text='Description / motif')
        content = MDBoxLayout(
            orientation='vertical', spacing=dp(8),
            size_hint_y=None, height=dp(120),
        )
        content.add_widget(f_montant)
        content.add_widget(f_desc)
        dlg = MDDialog(
            title=titres.get(type_, 'Mouvement'),
            type='custom',
            content_cls=content,
            buttons=[
                MDFlatButton(text='ANNULER', on_release=lambda x: dlg.dismiss()),
                MDRaisedButton(
                    text='ENREGISTRER',
                    on_release=lambda x: self._save(type_, f_montant.text, f_desc.text, dlg),
                ),
            ],
        )
        dlg.open()

    def _save(self, type_, montant_txt, desc, dlg):
        try:
            montant = float(montant_txt or '0')
            if montant <= 0:
                return
        except ValueError:
            return
        db.add_mouvement_caisse(type_, montant, desc.strip())
        dlg.dismiss()
        self.refresh()