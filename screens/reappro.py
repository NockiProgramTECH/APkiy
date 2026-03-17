"""
screens/reappro.py — Reapprovisionnement du stock.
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
from utils.helpers import format_montant, format_quantite

KV_REAPPRO = """
<ReapproScreen>:
    name: 'reappro'
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: 'Reapprovisionnement Stock'
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            left_action_items: [['arrow-left', lambda x: app.go_screen('produits')]]

        MDTextField:
            id: search_field
            hint_text: 'Filtrer les produits...'
            size_hint_y: None
            height: dp(52)
            padding: dp(12), dp(4)
            on_text: root.filter_produits(self.text)

        MDBoxLayout:
            orientation: 'horizontal'
            size_hint_y: None
            height: dp(40)
            padding: dp(12), dp(4)
            spacing: dp(8)
            MDLabel:
                text: 'Stock faible seulement'
                font_style: 'Caption'
                size_hint_x: 0.75
            MDSwitch:
                id: sw_faible
                size_hint_x: 0.25
                active: True
                on_active: root.filter_produits(root.ids.search_field.text)

        ScrollView:
            MDList:
                id: liste_produits
"""


class ReapproScreen(Screen):
    _all_produits = []

    def on_enter(self):
        Clock.schedule_once(lambda dt: self.refresh(), 0.1)

    def refresh(self):
        self._all_produits = db.get_all_produits()
        self.filter_produits(self.ids.search_field.text)

    def filter_produits(self, text=''):
        faible_only = self.ids.sw_faible.active
        produits = self._all_produits
        if text:
            produits = [p for p in produits if text.lower() in p['nom'].lower()]
        if faible_only:
            produits = [p for p in produits if p['stock'] <= p['stock_min']]
        self._build_liste(produits)

    def _build_liste(self, produits):
        from kivymd.uix.list import TwoLineAvatarIconListItem, IconLeftWidget, IconRightWidget
        container = self.ids.liste_produits
        container.clear_widgets()
        if not produits:
            container.add_widget(MDLabel(
                text='Aucun produit a reapprovisionner',
                halign='center', theme_text_color='Secondary',
                size_hint_y=None, height=dp(80),
            ))
            return
        for p in produits:
            stock_faible = p['stock'] <= p['stock_min']
            item = TwoLineAvatarIconListItem(
                text=p['nom'],
                secondary_text=(
                    f"Stock: {format_quantite(p['stock'], p['unite'])}"
                    f"  |  Min: {p['stock_min']}"
                    + ("  [FAIBLE]" if stock_faible else "")
                ),
                on_release=lambda x, prod=p: self.open_form_reappro(prod),
            )
            ico = IconLeftWidget(
                icon='package-variant-closed',
                theme_text_color='Custom',
                text_color=(1, 0.3, 0.3, 1) if stock_faible else (0.3, 0.7, 0.4, 1),
            )
            item.add_widget(ico)
            btn = IconRightWidget(
                icon='plus-circle',
                theme_text_color='Custom',
                text_color=(0.2, 0.6, 0.9, 1),
                on_release=lambda x, prod=p: self.open_form_reappro(prod),
            )
            item.add_widget(btn)
            container.add_widget(item)

    def open_form_reappro(self, produit):
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')

        f_qte = MDTextField(hint_text=f"Quantite a ajouter ({produit['unite']}) *", input_filter='float')
        f_cout = MDTextField(
            hint_text=f"Cout unitaire ({symbole}) - optionnel",
            input_filter='float',
            text=str(produit.get('prix_achat', '')) if produit.get('prix_achat') else '',
        )
        f_fournisseur = MDTextField(hint_text='Fournisseur (optionnel)')
        f_note = MDTextField(hint_text='Note (optionnel)')

        content = MDBoxLayout(
            orientation='vertical', spacing=dp(8),
            size_hint_y=None, height=dp(260),
        )
        for w in [f_qte, f_cout, f_fournisseur, f_note]:
            content.add_widget(w)

        dlg = MDDialog(
            title=f"Reappro: {produit['nom']}",
            type='custom', content_cls=content,
            buttons=[
                MDFlatButton(text='ANNULER', on_release=lambda x: dlg.dismiss()),
                MDRaisedButton(
                    text='ENREGISTRER',
                    on_release=lambda x: self._save_reappro(
                        produit['id'], f_qte.text, f_cout.text,
                        f_fournisseur.text, f_note.text, dlg
                    ),
                ),
            ],
        )
        dlg.open()

    def _save_reappro(self, produit_id, qte_txt, cout_txt, fournisseur, note, dlg):
        try:
            qte = float(qte_txt or '0')
            if qte <= 0:
                return
            cout = float(cout_txt) if cout_txt.strip() else 0
        except ValueError:
            return
        db.reapprovisionner(produit_id, qte, cout, fournisseur.strip(), note.strip())
        dlg.dismiss()
        self.refresh()
        confirm = MDDialog(
            title='Reapprovisionnement effectue',
            text=f"+{qte} unites ajoutees au stock.",
            buttons=[MDFlatButton(text='OK', on_release=lambda x: confirm.dismiss())],
        )
        confirm.open()