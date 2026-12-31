"""Rapprochement d'un appel ouvert avec un échec antérieur du même acheteur (réseau remplacé par deux avis réduits)."""
import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tenderslib import ted  # noqa: E402

TITRE = {"fra": "Souscription des contrats d'assurance de la commune"}


def echec(offres, pays="FRA"):
    return {"buyer-country": [pays], "publication-number": "100-2026", "publication-date": "2026-11-02+01:00", "buyer-identifier": ["21330366200018"],
            "classification-cpv": ["66510000"], "title-proc": TITRE, "BT-142-LotResult": ["clos-nw"], "BT-144-LotResult": ["other"],
            "BT-759-LotResult": [offres], "BT-760-LotResult": ["tenders"], "BT-13713-LotResult": ["LOT-0001"], "identifier-lot": ["LOT-0001"]}


OUVERT = {"publication-number": "200-2026", "publication-date": "2026-12-20+01:00", "buyer-country": ["FRA"], "buyer-country-sub": ["FRI12"],
          "buyer-name": {"fra": ["Commune X"]}, "buyer-identifier": ["21330366200018"], "buyer-email": ["marches@commune-x.fr"],
          "title-proc": TITRE, "classification-cpv": ["66510000"], "main-classification-proc": ["66510000"],
          "deadline-receipt-tender-date-lot": ["2027-01-22+01:00"]}


def relances(offres, pays="FRA"):
    def faux(requete, champs, page_size=250):
        # comme TED : seuls les champs demandés reviennent, et un motif « other » seulement si la requête vise aussi les lots à zéro offre
        avis = OUVERT if "cn-standard" in requete else (echec(offres, pays) if "BT-759-LotResult=0" in requete else None)
        return iter([{k: v for k, v in avis.items() if k in champs}] if avis else [])
    with mock.patch.object(ted, "_iterate", faux):
        return list(ted.relaunched_calls(dt.date(2026, 12, 24), ["FRA"]))


class Relances(unittest.TestCase):
    def test_un_echec_a_zero_offre_note_autre_permet_de_reperer_la_relance(self):
        self.assertEqual([(r["noticeId"], r["previousNoticeId"]) for r in relances("0")], [("200-2026", "100-2026")])

    def test_un_lot_clos_apres_deux_offres_pour_un_autre_motif_ne_compte_pas(self):
        self.assertEqual(relances("2"), [])

    def test_le_zero_par_defaut_d_un_pays_ne_compte_pas(self):
        self.assertEqual(relances("0", "ITA"), [])

    def test_la_relance_porte_le_departement_et_le_contact(self):
        r = relances("0")[0]
        self.assertEqual((r["department"], r["contact"]), ("33", "marches@commune-x.fr"))


class UneSeuleVersion(unittest.TestCase):
    """Un avis corrigé est publié à côté de l'ancien, qui garde sa date limite périmée : seule la dernière version compte."""
    def appels(self, *avis):
        def faux(requete, champs, page_size=250):
            L = list(avis) if "cn-standard" in requete else [echec("0")] if "BT-759-LotResult=0" in requete else []
            return iter([{k: v for k, v in x.items() if k in champs} for x in L])
        with mock.patch.object(ted, "_iterate", faux):
            return [(r["noticeId"], r["deadline"]) for r in ted.relaunched_calls(dt.date(2026, 12, 24), ["FRA"])]

    def test_la_version_corrigee_remplace_l_ancienne(self):
        neuf = dict(OUVERT, **{"publication-number": "210-2026", "publication-date": "2026-12-22+01:00", "deadline-receipt-tender-date-lot": ["2027-02-01+01:00"], "procedure-identifier": "dossier-1"})
        vieux = dict(OUVERT, **{"procedure-identifier": "dossier-1"})
        self.assertEqual(self.appels(neuf, vieux), [("210-2026", "2027-02-01")])

    def test_deux_dossiers_de_meme_titre_restent_deux_lignes(self):
        self.assertEqual(len(self.appels(dict(OUVERT, **{"publication-number": "210-2026", "procedure-identifier": "dossier-2"}), dict(OUVERT, **{"procedure-identifier": "dossier-1"}))), 2)

    def test_sans_numero_de_dossier_rien_n_est_ecarte(self):
        self.assertEqual(len(self.appels(dict(OUVERT, **{"publication-number": "210-2026"}), OUVERT)), 2)


if __name__ == "__main__":
    unittest.main()
