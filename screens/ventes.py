"""
screens/ventes.py — Ecran de caisse / point de vente.
"""

from kivy.uix.screenmanager import Screen
from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField
from kivymd.uix.menu import MDDropdownMenu

import database as db
from models import LigneVente, PAIEMENTS
from utils.helpers import format_montant, generer_recu

KV_VENTES = """
<VentesScreen>:
    name: 'ventes'
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: 'Ventes / Caisse'
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            left_action_items: [['arrow-left', lambda x: app.go_screen('accueil')]]
            right_action_items: [['delete-sweep', lambda x: root.vider_panier()], ['account-plus', lambda x: root.choisir_client()]]

        MDTextField:
            id: search_field
            hint_text: 'Rechercher un produit...'
            size_hint_y: None
            height: dp(52)
            padding: dp(12), dp(4)
            on_text: root.filter_produits(self.text)

        MDLabel:
            id: lbl_client_actif
            text: 'Client: aucun'
            font_style: 'Caption'
            theme_text_color: 'Secondary'
            size_hint_y: None
            height: dp(24)
            padding: dp(12), 0

        ScrollView:
            size_hint_y: 0.45
            MDGridLayout:
                id: grille_produits
                cols: 2
                padding: dp(8)
                spacing: dp(8)
                adaptive_height: True

        BoxLayout:
            size_hint_y: None
            height: dp(1)
            canvas:
                Color:
                    rgba: 0.8, 0.8, 0.8, 1
                Rectangle:
                    pos: self.pos
                    size: self.size

        MDBoxLayout:
            orientation: 'vertical'
            size_hint_y: 0.52
            padding: dp(8), dp(4)
            spacing: dp(4)

            MDBoxLayout:
                orientation: 'horizontal'
                size_hint_y: None
                height: dp(30)
                MDLabel:
                    text: 'Panier'
                    font_style: 'Subtitle1'
                    bold: True
                MDLabel:
                    id: lbl_nb_articles
                    text: ''
                    font_style: 'Caption'
                    theme_text_color: 'Secondary'
                    halign: 'right'

            ScrollView:
                size_hint_y: 1
                MDList:
                    id: liste_panier

            MDBoxLayout:
                orientation: 'horizontal'
                size_hint_y: None
                height: dp(40)
                MDLabel:
                    text: 'Total'
                    font_style: 'H6'
                    bold: True
                MDLabel:
                    id: lbl_total
                    text: '0 F'
                    font_style: 'H6'
                    bold: True
                    halign: 'right'
                    theme_text_color: 'Custom'
                    text_color: app.theme_cls.primary_color

            MDRaisedButton:
                text: 'Confirmer la Vente'
                size_hint_x: 1
                height: dp(52)
                font_size: '16sp'
                md_bg_color: app.theme_cls.primary_color
                on_release: root.confirmer_vente()
"""


class VentesScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.panier = []
        self._all_produits = []
        self._paiement = 'especes'
        self._client_id = None
        self._client_nom = ''

    def on_enter(self):
        self._paiement = 'especes'
        self._client_id = None
        self._client_nom = ''
        Clock.schedule_once(lambda dt: self.refresh_produits(), 0.1)

    def refresh_produits(self):
        self._all_produits = db.get_all_produits()
        self._build_grille(self._all_produits)
        self.ids.lbl_client_actif.text = 'Client: aucun'

    def filter_produits(self, text=''):
        if text:
            filtered = [p for p in self._all_produits if text.lower() in p['nom'].lower()]
        else:
            filtered = self._all_produits
        self._build_grille(filtered)

    def _build_grille(self, produits):
        from kivymd.uix.card import MDCard
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        container = self.ids.grille_produits
        container.clear_widgets()
        for p in produits[:20]:
            card = MDCard(
                orientation='vertical',
                padding=dp(8),
                size_hint_y=None,
                height=dp(90),
                md_bg_color=(1, 1, 1, 1),
                elevation=2,
                radius=[dp(8)],
            )
            nom_lbl = MDLabel(text=p['nom'], font_style='Body2', bold=True, halign='center')
            prix_lbl = MDLabel(
                text=format_montant(p['prix_vente'], symbole),
                font_style='Caption', halign='center',
                theme_text_color='Custom', text_color=(0.1, 0.5, 0.9, 1),
            )
            stock_lbl = MDLabel(
                text=f"Stock: {p['stock']} {p['unite']}",
                font_style='Caption', halign='center',
                theme_text_color='Secondary',
            )
            card.add_widget(nom_lbl)
            card.add_widget(prix_lbl)
            card.add_widget(stock_lbl)
            card.bind(on_release=lambda x, prod=p: self._ajouter_au_panier(prod))
            container.add_widget(card)

    # ── Panier ────────────────────────────────────────────

    def _ajouter_au_panier(self, produit):
        f_qte = MDTextField(
            hint_text=f"Quantite ({produit['unite']})",
            input_filter='float',
            text='1',
        )
        dlg = MDDialog(
            title=f"Ajouter : {produit['nom']}",
            type='custom',
            content_cls=f_qte,
            buttons=[
                MDFlatButton(text='ANNULER', on_release=lambda x: dlg.dismiss()),
                MDRaisedButton(
                    text='AJOUTER',
                    on_release=lambda x: self._valider_ajout(produit, f_qte.text, dlg),
                ),
            ],
        )
        dlg.open()

    def _valider_ajout(self, produit, qte_txt, dlg):
        try:
            qte = float(qte_txt or '1')
            if qte <= 0:
                return
        except ValueError:
            return
        for ligne in self.panier:
            if ligne.produit_id == produit['id']:
                ligne.quantite += qte
                dlg.dismiss()
                self._refresh_panier()
                return
        self.panier.append(LigneVente(
            produit_id=produit['id'],
            produit_nom=produit['nom'],
            quantite=qte,
            prix_unit=produit['prix_vente'],
            unite=produit['unite'],
        ))
        dlg.dismiss()
        self._refresh_panier()

    def vider_panier(self):
        if not self.panier:
            return
        dlg = MDDialog(
            title='Vider le panier ?',
            text='Toutes les lignes seront supprimees.',
            buttons=[
                MDFlatButton(text='NON', on_release=lambda x: dlg.dismiss()),
                MDRaisedButton(text='OUI', on_release=lambda x: (self.panier.clear(), dlg.dismiss(), self._refresh_panier())),
            ],
        )
        dlg.open()

    def _refresh_panier(self):
        from kivymd.uix.list import TwoLineAvatarIconListItem, IconRightWidget
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        container = self.ids.liste_panier
        container.clear_widgets()
        total = 0
        for i, ligne in enumerate(self.panier):
            total += ligne.total
            item = TwoLineAvatarIconListItem(
                text=ligne.produit_nom,
                secondary_text=(
                    f"{ligne.quantite} {ligne.unite} x "
                    f"{format_montant(ligne.prix_unit, symbole)} = "
                    f"{format_montant(ligne.total, symbole)}"
                ),
            )
            del_btn = IconRightWidget(
                icon='minus-circle-outline',
                theme_text_color='Error',
                on_release=lambda x, idx=i: self._supprimer_ligne(idx),
            )
            item.add_widget(del_btn)
            container.add_widget(item)

        self.ids.lbl_total.text = format_montant(total, symbole)
        self.ids.lbl_nb_articles.text = f"{len(self.panier)} article(s)"

    def _supprimer_ligne(self, index):
        if 0 <= index < len(self.panier):
            self.panier.pop(index)
        self._refresh_panier()

    # ── Sélection client ──────────────────────────────────

    def choisir_client(self):
        clients = db.get_all_clients()
        items = [
            {'text': 'Aucun client (anonyme)', 'viewclass': 'OneLineListItem',
             'on_release': lambda: self._set_client(None, '')}
        ]
        for c in clients:
            label = c['nom']
            if c['credit_solde'] > 0:
                label += ' [credit]'
            items.append({
                'text': label, 'viewclass': 'OneLineListItem',
                'on_release': lambda c=c: self._set_client(c['id'], c['nom']),
            })
        self._client_menu = MDDropdownMenu(
            caller=self.ids.lbl_total, items=items, width_mult=5)
        self._client_menu.open()

    def _set_client(self, client_id, nom):
        self._client_id = client_id
        self._client_nom = nom
        if hasattr(self, '_client_menu'):
            self._client_menu.dismiss()
        self.ids.lbl_client_actif.text = f"Client: {nom}" if nom else 'Client: aucun'

    # ── Confirmation vente ────────────────────────────────

    def confirmer_vente(self):
        if not self.panier:
            self._show_msg('Panier vide', 'Ajoutez des produits avant de confirmer.')
            return
        total = sum(l.total for l in self.panier)
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')

        dlg = MDDialog(
            title=f"Total : {format_montant(total, symbole)}",
            text="Choisissez le mode de paiement :",
            buttons=[
                MDFlatButton(text='ANNULER', on_release=lambda x: dlg.dismiss()),
                MDFlatButton(
                    text='A CREDIT',
                    on_release=lambda x: (dlg.dismiss(), self._confirmer_avec_paiement('credit')),
                ),
                MDRaisedButton(
                    text='ESPECES',
                    on_release=lambda x: (dlg.dismiss(), self._confirmer_avec_paiement('especes')),
                ),
                MDRaisedButton(
                    text='MOBILE',
                    md_bg_color=(1.0, 0.6, 0.1, 1),
                    on_release=lambda x: (dlg.dismiss(), self._confirmer_avec_paiement('mobile money')),
                ),
            ],
        )
        dlg.open()

    def _confirmer_avec_paiement(self, paiement):
        self._paiement = paiement
        self._do_confirmer()

    def _do_confirmer(self):
        lignes = [
            {'produit_id': l.produit_id, 'quantite': l.quantite, 'prix_unit': l.prix_unit}
            for l in self.panier
        ]
        vente_id = db.create_vente(lignes, paiement=self._paiement, client_id=self._client_id)

        if self._paiement == 'credit' and self._client_id:
            total = sum(l.total for l in self.panier)
            db.ajouter_credit_client(self._client_id, total)

        vente = db.get_vente_detail(vente_id)
        params = db.get_parametres()
        recu = generer_recu(vente, params, client_nom=self._client_nom)

        self.panier.clear()
        self._client_id = None
        self._client_nom = ''
        self._refresh_panier()
        self.ids.lbl_client_actif.text = 'Client: aucun'

        dlg = MDDialog(
            title=f'Vente #{vente_id} enregistree',
            text=recu,
            buttons=[MDRaisedButton(text='OK', on_release=lambda x: dlg.dismiss())],
        )
        dlg.open()

    def _show_msg(self, titre, texte):
        dlg = MDDialog(
            title=titre, text=texte,
            buttons=[MDFlatButton(text='OK', on_release=lambda x: dlg.dismiss())],
        )
        dlg.open()