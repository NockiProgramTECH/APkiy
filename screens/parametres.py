"""
screens/parametres.py — Configuration de l'application.
"""

import os
from kivy.uix.screenmanager import Screen
from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField

import database as db
from utils.helpers import exporter_json

KV_PARAMETRES = """
<ParametresScreen>:
    name: 'parametres'
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: 'Parametres'
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            left_action_items: [['arrow-left', lambda x: app.go_screen('accueil')]]

        ScrollView:
            MDBoxLayout:
                orientation: 'vertical'
                adaptive_height: True
                padding: dp(16)
                spacing: dp(12)

                MDLabel:
                    text: 'Informations boutique'
                    font_style: 'Subtitle1'
                    bold: True
                    size_hint_y: None
                    height: dp(36)

                MDTextField:
                    id: f_nom_boutique
                    hint_text: 'Nom de la boutique'

                MDTextField:
                    id: f_devise
                    hint_text: 'Devise (ex: FCFA, XOF, EUR)'

                MDTextField:
                    id: f_symbole
                    hint_text: 'Symbole monnaie (ex: F)'

                BoxLayout:
                    size_hint_y: None
                    height: dp(1)
                    canvas:
                        Color:
                            rgba: 0.8, 0.8, 0.8, 1
                        Rectangle:
                            pos: self.pos
                            size: self.size

                MDLabel:
                    text: 'TVA et Frais'
                    font_style: 'Subtitle1'
                    bold: True
                    size_hint_y: None
                    height: dp(36)

                MDBoxLayout:
                    orientation: 'horizontal'
                    size_hint_y: None
                    height: dp(48)
                    MDLabel:
                        text: 'Activer la TVA'
                        size_hint_x: 0.7
                    MDSwitch:
                        id: sw_tva
                        size_hint_x: 0.3
                        on_active: root.toggle_tva(self.active)

                MDTextField:
                    id: f_tva_taux
                    hint_text: 'Taux TVA (%)'
                    input_filter: 'float'
                    disabled: True

                BoxLayout:
                    size_hint_y: None
                    height: dp(1)
                    canvas:
                        Color:
                            rgba: 0.8, 0.8, 0.8, 1
                        Rectangle:
                            pos: self.pos
                            size: self.size

                MDLabel:
                    text: 'Stock'
                    font_style: 'Subtitle1'
                    bold: True
                    size_hint_y: None
                    height: dp(36)

                MDTextField:
                    id: f_stock_min
                    hint_text: 'Stock minimum par defaut'
                    input_filter: 'float'

                BoxLayout:
                    size_hint_y: None
                    height: dp(1)
                    canvas:
                        Color:
                            rgba: 0.8, 0.8, 0.8, 1
                        Rectangle:
                            pos: self.pos
                            size: self.size

                MDRaisedButton:
                    text: 'Enregistrer les parametres'
                    size_hint_x: 1
                    height: dp(52)
                    md_bg_color: app.theme_cls.primary_color
                    on_release: root.save_params()

                MDRaisedButton:
                    text: 'Exporter les donnees (JSON)'
                    size_hint_x: 1
                    height: dp(52)
                    md_bg_color: 0.2, 0.6, 0.4, 1
                    on_release: root.export_data()

                MDLabel:
                    id: lbl_export
                    text: ''
                    font_style: 'Caption'
                    theme_text_color: 'Secondary'
                    halign: 'center'
                    size_hint_y: None
                    height: dp(30)
"""


class ParametresScreen(Screen):
    def on_enter(self):
        Clock.schedule_once(lambda dt: self.load_params(), 0.1)

    def load_params(self):
        p = db.get_parametres()
        self.ids.f_nom_boutique.text = p.get('nom_boutique', '')
        self.ids.f_devise.text = p.get('devise', 'FCFA')
        self.ids.f_symbole.text = p.get('monnaie_symbole', 'F')
        tva_active = p.get('tva_active', '0') == '1'
        self.ids.sw_tva.active = tva_active
        self.ids.f_tva_taux.text = p.get('tva_taux', '0')
        self.ids.f_tva_taux.disabled = not tva_active
        self.ids.f_stock_min.text = p.get('stock_min_defaut', '5')

    def toggle_tva(self, active):
        self.ids.f_tva_taux.disabled = not active

    def save_params(self):
        db.set_parametre('nom_boutique', self.ids.f_nom_boutique.text.strip() or 'Ma Boutique')
        db.set_parametre('devise', self.ids.f_devise.text.strip() or 'FCFA')
        db.set_parametre('monnaie_symbole', self.ids.f_symbole.text.strip() or 'F')
        db.set_parametre('tva_active', '1' if self.ids.sw_tva.active else '0')
        db.set_parametre('tva_taux', self.ids.f_tva_taux.text or '0')
        db.set_parametre('stock_min_defaut', self.ids.f_stock_min.text or '5')
        from kivy.app import App
        app = App.get_running_app()
        app.nom_boutique = self.ids.f_nom_boutique.text.strip() or 'Ma Boutique'
        dlg = MDDialog(
            title='Parametres sauvegardes',
            buttons=[MDFlatButton(text='OK', on_release=lambda x: dlg.dismiss())],
        )
        dlg.open()

    def export_data(self):
        try:
            from kivy.app import App
            app = App.get_running_app()
            export_dir = getattr(app, 'user_data_dir', '.')
            filepath = os.path.join(export_dir, 'boutique_export.json')
            ok = exporter_json(filepath)
            self.ids.lbl_export.text = f"Exporte : {filepath}" if ok else "Erreur lors de l'export"
        except Exception as e:
            self.ids.lbl_export.text = f"Erreur : {e}"