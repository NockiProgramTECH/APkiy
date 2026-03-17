"""
screens/rapports.py — Rapports et statistiques de vente.
"""

from kivy.uix.screenmanager import Screen
from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.card import MDCard

import database as db
from utils.helpers import format_montant
from datetime import datetime, timedelta

KV_RAPPORTS = """
<RapportsScreen>:
    name: 'rapports'
    BoxLayout:
        orientation: 'vertical'

        MDTopAppBar:
            title: 'Rapports et Statistiques'
            elevation: 2
            md_bg_color: app.theme_cls.primary_color
            left_action_items: [['arrow-left', lambda x: app.go_screen('accueil')]]
            right_action_items: [['refresh', lambda x: root.refresh()]]

        MDBoxLayout:
            orientation: 'horizontal'
            size_hint_y: None
            height: dp(48)
            padding: dp(8), dp(4)
            spacing: dp(6)
            MDRaisedButton:
                id: btn_jour
                text: "Aujourd'hui"
                size_hint_x: 0.33
                height: dp(40)
                font_size: '12sp'
                on_release: root.set_periode('jour')
            MDRaisedButton:
                id: btn_semaine
                text: 'Semaine'
                size_hint_x: 0.33
                height: dp(40)
                font_size: '12sp'
                on_release: root.set_periode('semaine')
            MDRaisedButton:
                id: btn_mois
                text: 'Ce mois'
                size_hint_x: 0.34
                height: dp(40)
                font_size: '12sp'
                on_release: root.set_periode('mois')

        ScrollView:
            MDBoxLayout:
                orientation: 'vertical'
                adaptive_height: True
                padding: dp(12), dp(8), dp(12), dp(20)
                spacing: dp(10)

                MDBoxLayout:
                    orientation: 'horizontal'
                    adaptive_height: True
                    spacing: dp(8)

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(10)
                        size_hint_x: 0.5
                        md_bg_color: app.theme_cls.primary_color
                        elevation: 3
                        radius: [dp(8)]
                        MDLabel:
                            text: "Chiffre d'affaires"
                            font_style: 'Caption'
                            theme_text_color: 'Custom'
                            text_color: 1, 1, 1, 1
                        MDLabel:
                            id: lbl_ca
                            text: '0 F'
                            font_style: 'H6'
                            bold: True
                            theme_text_color: 'Custom'
                            text_color: 1, 1, 1, 1

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(10)
                        size_hint_x: 0.5
                        md_bg_color: 0.1, 0.6, 0.4, 1
                        elevation: 3
                        radius: [dp(8)]
                        MDLabel:
                            text: 'Benefice estime'
                            font_style: 'Caption'
                            theme_text_color: 'Custom'
                            text_color: 1, 1, 1, 1
                        MDLabel:
                            id: lbl_benefice
                            text: '0 F'
                            font_style: 'H6'
                            bold: True
                            theme_text_color: 'Custom'
                            text_color: 1, 1, 1, 1

                MDBoxLayout:
                    orientation: 'horizontal'
                    adaptive_height: True
                    spacing: dp(8)

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(10)
                        size_hint_x: 0.33
                        md_bg_color: 1, 1, 1, 1
                        elevation: 2
                        radius: [dp(8)]
                        MDLabel:
                            text: 'Nb ventes'
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'
                        MDLabel:
                            id: lbl_nb_ventes
                            text: '0'
                            font_style: 'H6'
                            bold: True

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(10)
                        size_hint_x: 0.33
                        md_bg_color: 1, 1, 1, 1
                        elevation: 2
                        radius: [dp(8)]
                        MDLabel:
                            text: 'Panier moyen'
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'
                        MDLabel:
                            id: lbl_panier
                            text: '0 F'
                            font_style: 'H6'
                            bold: True

                    MDCard:
                        orientation: 'vertical'
                        padding: dp(10)
                        size_hint_x: 0.34
                        md_bg_color: 1, 1, 1, 1
                        elevation: 2
                        radius: [dp(8)]
                        MDLabel:
                            text: 'Depenses'
                            font_style: 'Caption'
                            theme_text_color: 'Secondary'
                        MDLabel:
                            id: lbl_depenses
                            text: '0 F'
                            font_style: 'H6'
                            bold: True
                            theme_text_color: 'Custom'
                            text_color: 0.9, 0.3, 0.2, 1

                MDLabel:
                    text: 'Ventes par jour (7 derniers jours)'
                    font_style: 'Subtitle2'
                    bold: True
                    size_hint_y: None
                    height: dp(32)

                MDCard:
                    md_bg_color: 1, 1, 1, 1
                    elevation: 2
                    radius: [dp(8)]
                    padding: dp(10)
                    adaptive_height: True
                    MDBoxLayout:
                        id: graphique_barres
                        orientation: 'vertical'
                        adaptive_height: True
                        spacing: dp(4)

                MDLabel:
                    text: 'Top 5 produits vendus'
                    font_style: 'Subtitle2'
                    bold: True
                    size_hint_y: None
                    height: dp(32)

                MDCard:
                    md_bg_color: 1, 1, 1, 1
                    elevation: 2
                    radius: [dp(8)]
                    padding: dp(10)
                    adaptive_height: True
                    MDBoxLayout:
                        id: top_produits
                        orientation: 'vertical'
                        adaptive_height: True
                        spacing: dp(6)

                MDLabel:
                    text: 'Repartition des paiements'
                    font_style: 'Subtitle2'
                    bold: True
                    size_hint_y: None
                    height: dp(32)

                MDCard:
                    md_bg_color: 1, 1, 1, 1
                    elevation: 2
                    radius: [dp(8)]
                    padding: dp(10)
                    adaptive_height: True
                    MDBoxLayout:
                        id: repartition_paiements
                        orientation: 'vertical'
                        adaptive_height: True
                        spacing: dp(4)
"""


class RapportsScreen(Screen):
    _periode = 'mois'

    def on_enter(self):
        Clock.schedule_once(lambda dt: self.refresh(), 0.1)

    def set_periode(self, periode):
        self._periode = periode
        self.refresh()

    def _get_date_debut(self):
        now = datetime.now()
        if self._periode == 'jour':
            return now.strftime('%Y-%m-%d')
        elif self._periode == 'semaine':
            return (now - timedelta(days=7)).strftime('%Y-%m-%d')
        else:
            return now.strftime('%Y-%m')

    def refresh(self):
        params = db.get_parametres()
        symbole = params.get('monnaie_symbole', 'F')
        debut = self._get_date_debut()

        conn = db.get_connection()
        if self._periode == 'mois':
            pattern = f'{debut}%'
            ventes = conn.execute(
                "SELECT * FROM ventes WHERE date LIKE ? ORDER BY date", (pattern,)
            ).fetchall()
            dep_row = conn.execute(
                "SELECT COALESCE(SUM(montant),0) as s FROM caisse WHERE type IN ('sortie','depense') AND date LIKE ?",
                (pattern,)
            ).fetchone()
            top = conn.execute(
                "SELECT p.nom, SUM(lv.quantite) as qte_totale, SUM(lv.total_ligne) as ca_total "
                "FROM lignes_vente lv JOIN ventes v ON lv.vente_id=v.id JOIN produits p ON lv.produit_id=p.id "
                "WHERE v.date LIKE ? GROUP BY p.id ORDER BY ca_total DESC LIMIT 5",
                (pattern,)
            ).fetchall()
            pays = conn.execute(
                "SELECT paiement, COUNT(*) as nb, SUM(total_ttc) as total FROM ventes WHERE date LIKE ? GROUP BY paiement",
                (pattern,)
            ).fetchall()
        else:
            ventes = conn.execute(
                "SELECT * FROM ventes WHERE date >= ? ORDER BY date", (debut,)
            ).fetchall()
            dep_row = conn.execute(
                "SELECT COALESCE(SUM(montant),0) as s FROM caisse WHERE type IN ('sortie','depense') AND date >= ?",
                (debut,)
            ).fetchone()
            top = conn.execute(
                "SELECT p.nom, SUM(lv.quantite) as qte_totale, SUM(lv.total_ligne) as ca_total "
                "FROM lignes_vente lv JOIN ventes v ON lv.vente_id=v.id JOIN produits p ON lv.produit_id=p.id "
                "WHERE v.date >= ? GROUP BY p.id ORDER BY ca_total DESC LIMIT 5",
                (debut,)
            ).fetchall()
            pays = conn.execute(
                "SELECT paiement, COUNT(*) as nb, SUM(total_ttc) as total FROM ventes WHERE date >= ? GROUP BY paiement",
                (debut,)
            ).fetchall()
        conn.close()

        ventes = [dict(v) for v in ventes]
        top = [dict(t) for t in top]
        pays = [dict(p) for p in pays]
        total_depenses = dep_row['s']

        ca = sum(v['total_ttc'] for v in ventes)
        benefice = sum((v['total_ttc'] - v['total_ht'] * 0) for v in ventes) * 0.3  # estimation 30%
        nb = len(ventes)
        panier_moyen = ca / nb if nb > 0 else 0

        self.ids.lbl_ca.text = format_montant(ca, symbole)
        self.ids.lbl_benefice.text = format_montant(benefice, symbole)
        self.ids.lbl_nb_ventes.text = str(nb)
        self.ids.lbl_panier.text = format_montant(panier_moyen, symbole)
        self.ids.lbl_depenses.text = format_montant(total_depenses, symbole)

        self._build_graphique(ventes, symbole)
        self._build_top(top, symbole)
        self._build_paiements(pays, symbole)

    def _build_graphique(self, ventes, symbole):
        from collections import defaultdict
        container = self.ids.graphique_barres
        container.clear_widgets()

        par_jour = defaultdict(float)
        for v in ventes:
            par_jour[v['date'][:10]] += v['total_ttc']

        jours = [(datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(6, -1, -1)]
        max_val = max((par_jour[j] for j in jours), default=1) or 1

        for jour in jours:
            val = par_jour[jour]
            ratio = max(0.02, val / max_val)
            row = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(28), spacing=dp(6))

            date_lbl = MDLabel(
                text=jour[8:] + '/' + jour[5:7],
                font_style='Caption', size_hint_x=0.14, halign='right',
            )
            # Barre simple avec MDBoxLayout coloré
            bar_outer = MDBoxLayout(size_hint_x=0.56)
            bar_fill = MDBoxLayout(
                size_hint_x=ratio,
                md_bg_color=(0.2, 0.55, 0.9, 1) if val > 0 else (0.85, 0.85, 0.85, 1),
            )
            bar_space = MDBoxLayout(size_hint_x=1 - ratio)
            bar_outer.add_widget(bar_fill)
            bar_outer.add_widget(bar_space)

            val_lbl = MDLabel(
                text=format_montant(val, symbole) if val > 0 else '-',
                font_style='Caption', size_hint_x=0.3, halign='left',
                theme_text_color='Custom',
                text_color=(0.2, 0.55, 0.9, 1) if val > 0 else (0.6, 0.6, 0.6, 1),
            )
            row.add_widget(date_lbl)
            row.add_widget(bar_outer)
            row.add_widget(val_lbl)
            container.add_widget(row)

    def _build_top(self, top_produits, symbole):
        container = self.ids.top_produits
        container.clear_widgets()
        if not top_produits:
            container.add_widget(MDLabel(
                text='Aucune vente sur la periode',
                font_style='Caption', theme_text_color='Secondary',
                halign='center', size_hint_y=None, height=dp(40),
            ))
            return
        medailles = ['#1', '#2', '#3', '#4', '#5']
        for i, p in enumerate(top_produits):
            row = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(32), spacing=dp(6))
            row.add_widget(MDLabel(text=medailles[i], font_style='Caption', bold=True, size_hint_x=0.1))
            row.add_widget(MDLabel(text=p['nom'][:20], font_style='Body2', size_hint_x=0.5))
            row.add_widget(MDLabel(text=f"x{p['qte_totale']:.0f}", font_style='Caption',
                                   theme_text_color='Secondary', size_hint_x=0.18, halign='center'))
            row.add_widget(MDLabel(text=format_montant(p['ca_total'], symbole), font_style='Caption',
                                   bold=True, size_hint_x=0.22, halign='right',
                                   theme_text_color='Custom', text_color=(0.1, 0.55, 0.35, 1)))
            container.add_widget(row)

    def _build_paiements(self, paiements, symbole):
        from kivy.uix.progressbar import ProgressBar
        container = self.ids.repartition_paiements
        container.clear_widgets()
        if not paiements:
            container.add_widget(MDLabel(
                text='Aucune donnee', font_style='Caption',
                theme_text_color='Secondary', halign='center',
                size_hint_y=None, height=dp(40),
            ))
            return
        total = sum(p['total'] for p in paiements) or 1
        for p in paiements:
            pct = (p['total'] / total) * 100
            row = MDBoxLayout(orientation='horizontal', size_hint_y=None, height=dp(28), spacing=dp(8))
            row.add_widget(MDLabel(text=p['paiement'][:12], font_style='Caption', size_hint_x=0.28))
            pb = ProgressBar(value=pct, max=100, size_hint_x=0.38, size_hint_y=None, height=dp(14))
            row.add_widget(pb)
            row.add_widget(MDLabel(text=f"{pct:.0f}%", font_style='Caption',
                                   size_hint_x=0.12, halign='center', theme_text_color='Secondary'))
            row.add_widget(MDLabel(text=format_montant(p['total'], symbole), font_style='Caption',
                                   size_hint_x=0.22, halign='right', bold=True))
            container.add_widget(row)