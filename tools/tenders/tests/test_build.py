"""Pages d'appels d'offres et données des alertes."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402

JOUR = dt.date(2026, 12, 24)


def lot(n, **k):
    return dict(dict(noticeId=f"{n}-2026", published="2026-12-20", buyer="Commune X", procedureTitle="Assurances", noticeTitle="Assurances", lotTitle="Flotte",
                     cpv="66510000", estimatedValue=None, currency=None, reasonCode="no-rece", relaunchPlanned=None, department="33",
                     contact="marches@commune-x.fr", url=f"https://ted.europa.eu/en/notice/-/detail/{n}-2026"), **k)


def collecte(lots):
    with mock.patch.object(build.ted, "failed_lots", lambda *a, **k: iter(lots)), mock.patch.object(build.ted, "relaunched_calls", lambda *a, **k: iter([])), \
            mock.patch.object(build.boamp, "relaunched_calls", lambda *a, **k: iter([])):
        return build.collect("FRA", JOUR, 30, log=lambda m: None)


class Collecte(unittest.TestCase):
    def test_un_avis_au_dela_de_1500_lots_n_est_pas_perdu(self):
        self.assertEqual(len(collecte([lot(1)] * 1600 + [lot(2)])["failed"]), 2)

    def test_departement_dans_les_donnees_publiques_mais_pas_le_contact(self):
        with tempfile.TemporaryDirectory() as d:
            build.export_alert_items(Path(d), "FRA", collecte([lot(1)]), JOUR)
            x = json.loads((Path(d) / "tools/alerts/data/FRA.json").read_text())["items"][0]
        self.assertEqual((x["department"], x["place"]), ("33", "Gironde, Nouvelle-Aquitaine"))
        self.assertNotIn("contact", x)  # le dépôt est public : l'adresse est cherchée à l'envoi, pour les abonnés Pro


class Tableau(unittest.TestCase):
    def test_departement_a_cote_de_l_acheteur(self):
        self.assertIn("Commune X (33)", build.table_failed(collecte([lot(1)])["failed"], build.L["fr"], "fr"))

    def test_le_filtre_de_la_page_trouve_le_departement_et_la_region(self):
        self.assertIn("data-l='Gironde, Nouvelle-Aquitaine'", build.table_failed(collecte([lot(1)])["failed"], build.L["fr"], "fr"))

    def test_la_preuve_de_la_relance_est_citee(self):
        x = dict(source="BOAMP", noticeId="26-1", buyer="Commune X", procedureTitle="Pain", cpv="15811100", deadline="2027-01-22", department="06", url="u",
                 relaunchEvidence="La présente consultation fait suite à une première procédure infructueuse.")
        page = build.table_relaunch([x], build.L["fr"], "fr")
        self.assertIn("« La présente consultation fait suite à une première procédure infructueuse. »", page)

    def test_l_adresse_de_l_acheteur_n_est_pas_sur_la_page_publique(self):
        self.assertNotIn("marches@commune-x.fr", build.table_failed(collecte([lot(1)])["failed"], build.L["fr"], "fr"))

    def test_ce_qui_depasse_la_limite_est_annonce_avec_un_lien_vers_les_alertes(self):
        page = build.table_failed(collecte([lot(i) for i in range(5)])["failed"], build.L["fr"], "fr", limit=3)
        self.assertIn("+2", page)
        self.assertIn("/fr/alertes/", page)


class PageAssurance(unittest.TestCase):
    def test_la_page_france_assurance_mene_au_detail_par_collectivite(self):
        with tempfile.TemporaryDirectory() as d:
            sec = next(s for s in build.SECTORS if s[0] == "assurance-finance")
            build.render_country(Path(d), "FRA", collecte([lot(1)]), JOUR, "2026-W52", "fr", sector=sec)
            self.assertIn("/fr/assurance-collectivites/", (Path(d) / "tenders/france/assurance-finance/index.html").read_text().split("<footer")[0])

    def test_une_panne_garde_la_page_precedente_dans_le_plan_du_site(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fr/assurance-collectivites/index.html"
            with mock.patch.object(build.assurance, "publier", side_effect=RuntimeError("BOAMP API error")):
                self.assertEqual(build.page_assurance(Path(d), JOUR), [])
                p.parent.mkdir(parents=True)
                p.write_text("ancienne page")
                self.assertEqual(build.page_assurance(Path(d), JOUR), ["https://jovianlabsstudio.com/fr/assurance-collectivites/"])


if __name__ == "__main__":
    unittest.main()
