"""
screens/accueil.py — Tableau de bord principal.
"""

from kivy.uix.screenmanager import Screen
from kivy.clock import Clock
import database as db
from utils.helpers import format_montant, format_date

KV_ACCUEIL = """
<AccueilScreen>:
    name: 'accueil'
    BoxLayout:
        orientation: 'vertical'
        spacing: 0

        MDTopAppBar:
            id: top_bar
            title: app.nom_boutique
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            right_action_items: [['bell-outline', lambda x: root.show_alertes()], ['cog-outline', lambda x: app.go_screen('parametres')]]

        ScrollView:
            MDBoxLayout:
                orientation: 'vertical'
                adaptive_height: True
                padding: dp(12), dp(12), dp(12), dp(80)
                spacing: dp(10)

                MDBoxLayout:
                    orientation: 'horizontal'
                    adaptive_height: True
                    spacing: dp(8)

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(12)
                        size_hint_x: 0.5
                        md_bg_color: 1, 1, 1, 1
                        elevation: 2
                        radius: [dp(10)]
                        MDLabel:
                            text: "Ventes Aujourd'hui"
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'
                        MDLabel:
                            id: lbl_ventes_jour
                            text: '0 F'
                            font_style: 'H6'
                            bold: True
                            theme_text_color: 'Custom'
                            text_color: app.theme_cls.primary_color
                        MDLabel:
                            id: lbl_nb_ventes
                            text: '0 vente(s)'
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(12)
                        size_hint_x: 0.5
                        md_bg_color: 1, 1, 1, 1
                        elevation: 2
                        radius: [dp(10)]
                        MDLabel:
                            text: 'Stock Critique'
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'
                        MDLabel:
                            id: lbl_stock_critique
                            text: '0'
                            font_style: 'H6'
                            bold: True
                            theme_text_color: 'Custom'
                            text_color: 1, 0.3, 0.3, 1
                        MDLabel:
                            text: 'Articles faibles'
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'

                MDBoxLayout:
                    orientation: 'horizontal'
                    adaptive_height: True
                    spacing: dp(8)

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(12)
                        size_hint_x: 0.5
                        md_bg_color: 1, 1, 1, 1
                        elevation: 2
                        radius: [dp(10)]
                        MDLabel:
                            text: 'Ventes ce mois'
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'
                        MDLabel:
                            id: lbl_ventes_mois
                            text: '0 F'
                            font_style: 'H6'
                            bold: True
                            theme_text_color: 'Custom'
                            text_color: 0.1, 0.6, 0.4, 1

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(12)
                        size_hint_x: 0.5
                        md_bg_color: 1, 1, 1, 1
                        elevation: 2
                        radius: [dp(10)]
                        MDLabel:
                            text: 'Solde Caisse'
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'
                        MDLabel:
                            id: lbl_solde_caisse
                            text: '0 F'
                            font_style: 'H6'
                            bold: True
                            theme_text_color: 'Custom'
                            text_color: 0.1, 0.4, 0.8, 1

                MDLabel:
                    text: 'Acces rapide'
                    font_style: 'Subtitle1'
                    bold: True
                    size_hint_y: None
                    height: dp(30)

                MDBoxLayout:
                    orientation: 'horizontal'
                    adaptive_height: True
                    spacing: dp(8)

                    MDRaisedButton:
                        text: 'Nouvelle Vente'
                        size_hint_x: 1
                        height: dp(56)
                        font_size: '15sp'
                        md_bg_color: app.theme_cls.primary_color
                        on_release: app.go_screen('ventes')

                MDBoxLayout:
                    orientation: 'horizontal'
                    adaptive_height: True
                    spacing: dp(8)

                    MDRaisedButton:
                        text: 'Produits'
                        size_hint_x: 0.5
                        height: dp(56)
                        font_size: '14sp'
                        md_bg_color: 0.2, 0.6, 0.9, 1
                        on_release: app.go_screen('produits')

                    MDRaisedButton:
                        text: 'Caisse'
                        size_hint_x: 0.5
                        height: dp(56)
                        font_size: '14sp'
                        md_bg_color: 0.1, 0.6, 0.4, 1
                        on_release: app.go_screen('caisse')

                MDBoxLayout:
                    orientation: 'horizontal'
                    adaptive_height: True
                    spacing: dp(8)

                    MDRaisedButton:
                        text: 'Historique'
                        size_hint_x: 0.5
                        height: dp(56)
                        font_size: '14sp'
                        md_bg_color: 0.5, 0.3, 0.8, 1
                        on_release: app.go_screen('historique')

                    MDRaisedButton:
                        text: 'Reappro Stock'
                        size_hint_x: 0.5
                        height: dp(56)
                        font_size: '14sp'
                        md_bg_color: 0.8, 0.45, 0.1, 1
                        on_release: app.go_screen('reappro')

                MDLabel:
                    text: 'Dernieres transactions'
                    font_style: 'Subtitle1'
                    bold: True
                    size_hint_y: None
                    height: dp(36)

                MDCard:
                    orientation: 'vertical'
                    padding: dp(8)
                    md_bg_color: 1, 1, 1, 1
                    elevation: 2
                    radius: [dp(10)]
                    adaptive_height: True
                    MDBoxLayout:
                        id: liste_transactions
                        orientation: 'vertical'
                        adaptive_height: True
                        spacing: dp(4)
"""


class AccueilScreen(Screen):
    def on_enter(self):
        Clock.schedule_once(lambda dt: self.refresh_stats(), 0.1)

    def refresh_stats(self):
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')

        stats_j = db.get_stats_today()
        self.ids.lbl_ventes_jour.text = format_montant(stats_j['total'], symbole)
        self.ids.lbl_nb_ventes.text = f"{stats_j['nb_ventes']} vente(s)"

        stats_m = db.get_stats_month()
        self.ids.lbl_ventes_mois.text = format_montant(stats_m['total'], symbole)

        faibles = db.get_produits_stock_faible()
        self.ids.lbl_stock_critique.text = str(len(faibles))

        solde = db.get_solde_caisse()
        self.ids.lbl_solde_caisse.text = format_montant(solde, symbole)

        self._build_transactions(symbole)

    def _build_transactions(self, symbole):
        from kivymd.uix.label import MDLabel
        from kivymd.uix.boxlayout import MDBoxLayout
        from kivy.metrics import dp
        container = self.ids.liste_transactions
        container.clear_widgets()
        ventes = db.get_all_ventes(limit=5)
        if not ventes:
            lbl = MDLabel(
                text='Aucune vente enregistree',
                theme_text_color='Secondary',
                halign='center',
                size_hint_y=None,
                height=dp(40),
            )
            container.add_widget(lbl)
            return
        for v in ventes:
            row = MDBoxLayout(
                orientation='horizontal',
                size_hint_y=None,
                height=dp(40),
                padding=[dp(4), 0],
            )
            date_lbl = MDLabel(
                text=format_date(v['date']),
                font_style='Caption',
                size_hint_x=0.45,
            )
            pay_lbl = MDLabel(
                text=v['paiement'],
                font_style='Caption',
                theme_text_color='Secondary',
                size_hint_x=0.3,
                halign='center',
            )
            montant_lbl = MDLabel(
                text=f"+{format_montant(v['total_ttc'], symbole)}",
                font_style='Caption',
                theme_text_color='Custom',
                text_color=(0.1, 0.6, 0.4, 1),
                size_hint_x=0.25,
                halign='right',
            )
            row.add_widget(date_lbl)
            row.add_widget(pay_lbl)
            row.add_widget(montant_lbl)
            container.add_widget(row)

    def show_alertes(self):
        from kivymd.uix.dialog import MDDialog
        from kivymd.uix.button import MDFlatButton
        faibles = db.get_produits_stock_faible()
        if not faibles:
            msg = "Aucun article en stock faible"
        else:
            lignes = [f"- {p['nom']} : {p['stock']} {p['unite']}" for p in faibles[:10]]
            msg = "Articles a reapprovisionner :\n\n" + "\n".join(lignes)
        dlg = MDDialog(
            title="Alertes Stock",
            text=msg,
            buttons=[MDFlatButton(text='FERMER', on_release=lambda x: dlg.dismiss())],
        )
        dlg.open()