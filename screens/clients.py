"""
screens/clients.py — Gestion des clients et suivi des credits.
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

KV_CLIENTS = """
<ClientsScreen>:
    name: 'clients'
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: 'Clients'
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            left_action_items: [['arrow-left', lambda x: app.go_screen('accueil')]]
            right_action_items: [['plus', lambda x: root.open_form_add()]]

        MDTextField:
            id: search_field
            hint_text: 'Rechercher un client...'
            size_hint_y: None
            height: dp(52)
            padding: dp(12), dp(4)
            on_text: root.filter_clients(self.text)

        MDBoxLayout:
            orientation: 'horizontal'
            size_hint_y: None
            height: dp(60)
            padding: dp(8), dp(4)
            spacing: dp(8)

            MDCard:
                orientation: 'vertical'
                padding: dp(8)
                md_bg_color: 0.9, 0.3, 0.2, 1
                elevation: 2
                radius: [dp(8)]
                size_hint_x: 0.5
                MDLabel:
                    text: 'Total credits dus'
                    font_style: 'Caption'
                    theme_text_color: 'Custom'
                    text_color: 1, 1, 1, 1
                MDLabel:
                    id: lbl_total_credits
                    text: '0 F'
                    font_style: 'Body1'
                    bold: True
                    theme_text_color: 'Custom'
                    text_color: 1, 1, 1, 1

            MDCard:
                orientation: 'vertical'
                padding: dp(8)
                md_bg_color: 1, 1, 1, 1
                elevation: 2
                radius: [dp(8)]
                size_hint_x: 0.5
                MDLabel:
                    text: 'Nb clients'
                    font_style: 'Caption'
                    theme_text_color: 'Secondary'
                MDLabel:
                    id: lbl_nb_clients
                    text: '0'
                    font_style: 'Body1'
                    bold: True

        ScrollView:
            MDList:
                id: liste_clients
"""


class ClientsScreen(Screen):
    _all_clients = []
    _dialog = None

    def on_enter(self):
        Clock.schedule_once(lambda dt: self.refresh(), 0.1)

    def refresh(self):
        self._all_clients = db.get_all_clients()
        self.filter_clients(self.ids.search_field.text)
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        total_credit = sum(c['credit_solde'] for c in self._all_clients if c['credit_solde'] > 0)
        self.ids.lbl_total_credits.text = format_montant(total_credit, symbole)
        self.ids.lbl_nb_clients.text = str(len(self._all_clients))

    def filter_clients(self, text=''):
        if text:
            filtered = [
                c for c in self._all_clients
                if text.lower() in c['nom'].lower()
                or (c['telephone'] and text in c['telephone'])
            ]
        else:
            filtered = self._all_clients
        self._build_liste(filtered)

    def _build_liste(self, clients):
        from kivymd.uix.list import TwoLineAvatarIconListItem, IconLeftWidget, IconRightWidget
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        container = self.ids.liste_clients
        container.clear_widgets()
        if not clients:
            container.add_widget(MDLabel(
                text='Aucun client.\nAppuyez sur + pour ajouter.',
                halign='center', theme_text_color='Secondary',
                size_hint_y=None, height=dp(80),
            ))
            return
        for c in clients:
            has_credit = c['credit_solde'] > 0
            credit_txt = f"  [CREDIT: {format_montant(c['credit_solde'], symbole)}]" if has_credit else '  [Solde]'
            item = TwoLineAvatarIconListItem(
                text=c['nom'],
                secondary_text=f"Tel: {c['telephone'] or '--'}{credit_txt}",
                on_release=lambda x, cid=c['id']: self.show_client_detail(cid),
            )
            ico = IconLeftWidget(
                icon='account-circle',
                theme_text_color='Custom',
                text_color=(0.9, 0.3, 0.2, 1) if has_credit else (0.2, 0.7, 0.5, 1),
            )
            item.add_widget(ico)
            edit_btn = IconRightWidget(
                icon='pencil-outline',
                on_release=lambda x, cid=c['id']: self.open_form_edit(cid),
            )
            item.add_widget(edit_btn)
            container.add_widget(item)

    def open_form_add(self):
        self._open_form(None)

    def open_form_edit(self, client_id):
        self._open_form(client_id)

    def _open_form(self, client_id):
        client = db.get_client(client_id) if client_id else None
        self._f_nom = MDTextField(
            hint_text='Nom du client *',
            text=client['nom'] if client else '',
        )
        self._f_tel = MDTextField(
            hint_text='Telephone',
            text=client['telephone'] or '' if client else '',
        )
        self._f_adresse = MDTextField(
            hint_text='Adresse / Quartier',
            text=client['adresse'] or '' if client else '',
        )
        content = MDBoxLayout(
            orientation='vertical', spacing=dp(8),
            size_hint_y=None, height=dp(200),
        )
        for w in [self._f_nom, self._f_tel, self._f_adresse]:
            content.add_widget(w)

        self._dialog = MDDialog(
            title='Modifier client' if client else 'Nouveau client',
            type='custom',
            content_cls=content,
            buttons=[
                MDFlatButton(text='ANNULER', on_release=lambda x: self._dialog.dismiss()),
                MDRaisedButton(text='ENREGISTRER',
                               on_release=lambda x: self._save_client(client_id)),
            ],
        )
        self._dialog.open()

    def _save_client(self, client_id=None):
        nom = self._f_nom.text.strip()
        if not nom:
            self._f_nom.error = True
            return
        tel = self._f_tel.text.strip()
        adresse = self._f_adresse.text.strip()
        if client_id:
            db.update_client(client_id, nom, tel, adresse)
        else:
            db.add_client(nom, tel, adresse)
        self._dialog.dismiss()
        self.refresh()

    def show_client_detail(self, client_id):
        client = db.get_client(client_id)
        if not client:
            return
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        historique = db.get_ventes_client(client_id)
        lignes = [
            f"- Vente #{v['id']} : {format_montant(v['total_ttc'], symbole)} ({format_date(v['date'])})"
            for v in historique[:8]
        ]
        histo_txt = "\n".join(lignes) if lignes else "Aucune vente"
        credit_info = (
            f"\nCredit du : {format_montant(client['credit_solde'], symbole)}"
            if client['credit_solde'] > 0 else "\nAucun credit en cours"
        )
        msg = (
            f"Tel: {client['telephone'] or 'Non renseigne'}\n"
            f"Adresse: {client['adresse'] or 'Non renseignee'}"
            f"{credit_info}\n\nHistorique:\n{histo_txt}"
        )
        buttons = [MDFlatButton(text='FERMER', on_release=lambda x: dlg.dismiss())]
        if client['credit_solde'] > 0:
            buttons.append(MDRaisedButton(
                text='REGLER CREDIT',
                on_release=lambda x: (dlg.dismiss(), self._regler_credit(client_id)),
            ))
        dlg = MDDialog(title=client['nom'], text=msg, buttons=buttons)
        dlg.open()

    def _regler_credit(self, client_id):
        client = db.get_client(client_id)
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        f_montant = MDTextField(
            hint_text=f"Montant (du: {format_montant(client['credit_solde'], symbole)})",
            input_filter='float',
            text=str(client['credit_solde']),
        )
        dlg = MDDialog(
            title='Reglement credit',
            type='custom', content_cls=f_montant,
            buttons=[
                MDFlatButton(text='ANNULER', on_release=lambda x: dlg.dismiss()),
                MDRaisedButton(
                    text='CONFIRMER',
                    on_release=lambda x: self._do_regler(client_id, f_montant.text, dlg),
                ),
            ],
        )
        dlg.open()

    def _do_regler(self, client_id, montant_txt, dlg):
        try:
            montant = float(montant_txt or '0')
            if montant <= 0:
                return
        except ValueError:
            return
        db.regler_credit_client(client_id, montant)
        client = db.get_client(client_id)
        db.add_mouvement_caisse('entree', montant, f"Reglement credit - {client['nom']}")
        dlg.dismiss()
        self.refresh()