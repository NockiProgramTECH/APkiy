"""
screens/produits.py — Gestion des produits (liste, ajout, modification, suppression).
"""

from kivy.uix.screenmanager import Screen
from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton, MDRaisedButton, MDIconButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField
from kivymd.uix.menu import MDDropdownMenu

import database as db
from models import Produit, UNITES
from utils.helpers import format_montant, format_quantite

KV_PRODUITS = """
<ProduitsScreen>:
    name: 'produits'
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: 'Inventaire / Produits'
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            left_action_items: [['arrow-left', lambda x: app.go_screen('accueil')]]
            right_action_items: [['magnify', lambda x: root.toggle_search()], ['plus', lambda x: root.open_form_add()]]

        MDTextField:
            id: search_field
            hint_text: 'Rechercher un produit...'
            size_hint_y: None
            height: dp(0)
            opacity: 0
            padding: dp(12), 0
            on_text: root.filter_produits(self.text)

        MDBoxLayout:
            orientation: 'horizontal'
            size_hint_y: None
            height: dp(40)
            padding: dp(8), dp(4)
            spacing: dp(8)
            MDLabel:
                text: 'Stock faible seulement'
                font_style: 'Caption'
                size_hint_x: 0.7
            MDSwitch:
                id: switch_faible
                size_hint_x: 0.3
                on_active: root.filter_produits(root.ids.search_field.text)

        ScrollView:
            MDList:
                id: liste_produits

        MDFloatingActionButton:
            icon: 'plus'
            md_bg_color: app.theme_cls.primary_color
            pos_hint: {'right': 0.97, 'y': 0.02}
            on_release: root.open_form_add()
"""


class ProduitsScreen(Screen):
    _search_visible = False
    _dialog = None

    def on_enter(self):
        Clock.schedule_once(lambda dt: self.refresh_liste(), 0.1)

    def toggle_search(self):
        sf = self.ids.search_field
        self._search_visible = not self._search_visible
        if self._search_visible:
            sf.height = dp(48)
            sf.opacity = 1
            sf.focus = True
        else:
            sf.height = dp(0)
            sf.opacity = 0
            sf.text = ''
            self.refresh_liste()

    def filter_produits(self, text=''):
        faible_only = self.ids.switch_faible.active
        produits = db.get_all_produits(search=text)
        if faible_only:
            produits = [p for p in produits if p['stock'] <= p['stock_min']]
        self._build_liste(produits)

    def refresh_liste(self):
        self.filter_produits(self.ids.search_field.text)

    def _build_liste(self, produits):
        from kivymd.uix.list import TwoLineAvatarIconListItem, IconLeftWidget, IconRightWidget
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        container = self.ids.liste_produits
        container.clear_widgets()

        if not produits:
            lbl = MDLabel(
                text='Aucun produit trouve.\nAppuyez sur + pour ajouter.',
                halign='center',
                theme_text_color='Secondary',
                size_hint_y=None,
                height=dp(80),
            )
            container.add_widget(lbl)
            return

        for p in produits:
            stock_faible = p['stock'] <= p['stock_min']
            item = TwoLineAvatarIconListItem(
                text=p['nom'],
                secondary_text=(
                    f"{format_montant(p['prix_vente'], symbole)}  |  "
                    f"Stock: {format_quantite(p['stock'], p['unite'])}"
                    + (' [FAIBLE]' if stock_faible else '')
                ),
                on_release=lambda x, pid=p['id']: self.open_form_edit(pid),
            )
            ico = IconLeftWidget(
                icon='package-variant',
                theme_text_color='Error' if stock_faible else 'Primary',
            )
            item.add_widget(ico)
            del_btn = IconRightWidget(
                icon='delete-outline',
                theme_text_color='Error',
                on_release=lambda x, pid=p['id'], pnom=p['nom']: self.confirm_delete(pid, pnom),
            )
            item.add_widget(del_btn)
            container.add_widget(item)

    def open_form_add(self):
        self._open_form(None)

    def open_form_edit(self, produit_id):
        self._open_form(produit_id)

    def _open_form(self, produit_id):
        produit = None
        if produit_id:
            d = db.get_produit(produit_id)
            if d:
                produit = Produit.from_dict(d)

        categories = db.get_categories()
        params = db.get_parametres()

        self._f_nom = MDTextField(hint_text='Nom du produit *', text=produit.nom if produit else '')
        self._f_prix_vente = MDTextField(
            hint_text='Prix de vente *', input_filter='float',
            text=str(produit.prix_vente) if produit else '')
        self._f_prix_achat = MDTextField(
            hint_text="Prix d'achat", input_filter='float',
            text=str(produit.prix_achat) if produit else '')
        self._f_stock = MDTextField(
            hint_text='Stock initial', input_filter='float',
            text=str(produit.stock) if produit else '0')
        self._f_stock_min = MDTextField(
            hint_text='Stock minimum alerte', input_filter='float',
            text=str(produit.stock_min) if produit else params.get('stock_min_defaut', '5'))

        self._unite_selected = produit.unite if produit else 'piece'
        self._f_unite = MDTextField(
            hint_text='Unite',
            text=self._unite_selected,
            readonly=True,
        )
        self._f_unite.bind(
            on_touch_down=lambda w, t: self._open_unite_menu(w) if w.collide_point(*t.pos) else None
        )

        self._categorie_id = produit.categorie_id if produit else None
        cat_nom = ''
        if produit and produit.categorie_id:
            cat_nom = next((c['nom'] for c in categories if c['id'] == produit.categorie_id), '')
        self._f_categorie = MDTextField(
            hint_text='Categorie (optionnel)',
            text=cat_nom,
            readonly=True,
        )
        self._f_categorie.bind(
            on_touch_down=lambda w, t: self._open_cat_menu(w, categories) if w.collide_point(*t.pos) else None
        )

        content = MDBoxLayout(
            orientation='vertical',
            spacing=dp(8),
            size_hint_y=None,
            height=dp(480),
            padding=[dp(4), dp(4)],
        )
        for w in [self._f_nom, self._f_prix_vente, self._f_prix_achat,
                  self._f_unite, self._f_stock, self._f_stock_min, self._f_categorie]:
            content.add_widget(w)

        titre = 'Modifier le produit' if produit else 'Nouveau produit'
        self._dialog = MDDialog(
            title=titre,
            type='custom',
            content_cls=content,
            buttons=[
                MDFlatButton(text='ANNULER', on_release=lambda x: self._dialog.dismiss()),
                MDRaisedButton(
                    text='ENREGISTRER',
                    on_release=lambda x: self._save_produit(produit_id)
                ),
            ],
        )
        self._dialog.open()

    def _open_unite_menu(self, caller):
        items = [
            {'text': u, 'viewclass': 'OneLineListItem',
             'on_release': lambda u=u: self._set_unite(u)}
            for u in UNITES
        ]
        menu = MDDropdownMenu(caller=caller, items=items, width_mult=3)
        menu.open()

    def _set_unite(self, unite):
        self._unite_selected = unite
        self._f_unite.text = unite

    def _open_cat_menu(self, caller, categories):
        items = [
            {'text': c['nom'], 'viewclass': 'OneLineListItem',
             'on_release': lambda c=c: self._set_categorie(c)}
            for c in categories
        ]
        items.append({
            'text': '-- Aucune --', 'viewclass': 'OneLineListItem',
            'on_release': lambda: self._set_categorie(None)
        })
        menu = MDDropdownMenu(caller=caller, items=items, width_mult=4)
        menu.open()

    def _set_categorie(self, cat):
        if cat:
            self._categorie_id = cat['id']
            self._f_categorie.text = cat['nom']
        else:
            self._categorie_id = None
            self._f_categorie.text = ''

    def _save_produit(self, produit_id=None):
        nom = self._f_nom.text.strip()
        if not nom:
            self._f_nom.error = True
            return
        try:
            prix_v = float(self._f_prix_vente.text or '0')
            prix_a = float(self._f_prix_achat.text or '0')
            stock = float(self._f_stock.text or '0')
            stock_min = float(self._f_stock_min.text or '5')
        except ValueError:
            return

        if produit_id:
            db.update_produit(produit_id, nom, prix_v, prix_a, self._unite_selected,
                              stock, stock_min, self._categorie_id)
        else:
            db.add_produit(nom, prix_v, prix_a, self._unite_selected,
                           stock, stock_min, self._categorie_id)

        self._dialog.dismiss()
        self.refresh_liste()

    def confirm_delete(self, produit_id, nom):
        dlg = MDDialog(
            title='Supprimer ?',
            text=f'Voulez-vous supprimer "{nom}" ?',
            buttons=[
                MDFlatButton(text='ANNULER', on_release=lambda x: dlg.dismiss()),
                MDRaisedButton(
                    text='SUPPRIMER',
                    md_bg_color=(0.9, 0.2, 0.2, 1),
                    on_release=lambda x: self._do_delete(produit_id, dlg),
                ),
            ],
        )
        dlg.open()

    def _do_delete(self, produit_id, dlg):
        db.delete_produit(produit_id)
        dlg.dismiss()
        self.refresh_liste()