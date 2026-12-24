"""python3 -m unittest discover -s tools/tenders/tests   (sans réseau)"""
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tenderslib import ted  # noqa: E402

# Avis réel 903309-2026 (deux lots clos sans attributaire, motif « other », 2 offres puis 0 offre), réduit aux champs utiles.
FONTAINEBLEAU = {
    "publication-number": "903309-2026", "publication-date": "2026-12-24+01:00", "buyer-country": ["FRA"],
    "buyer-country-sub": ["FR102"], "buyer-name": {"fra": ["CCAS DE FONTAINEBLEAU"]},
    "BT-142-LotResult": ["clos-nw", "clos-nw"], "BT-144-LotResult": ["other", "other"],
    "BT-13713-LotResult": ["LOT-0001", "LOT-0002"], "BT-759-LotResult": ["2", "0"], "BT-760-LotResult": ["tenders", "tenders"],
    "identifier-lot": ["LOT-0001", "LOT-0002"], "title-lot": {"fra": ["Maison de l'enfance", "Résidence Autonomie"]},
    "main-classification-lot": ["55321000", "55321000"],
}


class ZeroOffre(unittest.TestCase):
    def test_lot_sans_offre_est_garde_meme_si_le_motif_publie_est_autre(self):
        lots = ted.lots_from_notice(FONTAINEBLEAU, {"no-rece", "all-rej"})
        self.assertEqual([(l["lotId"], l["reasonCode"]) for l in lots], [("LOT-0002", "no-rece")])

    def test_sans_filtre_de_motif_le_motif_publie_reste_tel_quel_quand_des_offres_ont_ete_recues(self):
        lots = ted.lots_from_notice(FONTAINEBLEAU)
        self.assertEqual([l["reasonCode"] for l in lots], ["other", "no-rece"])

    def test_un_besoin_abandonne_n_est_pas_un_lot_sans_offre(self):
        avis = dict(FONTAINEBLEAU, **{"BT-144-LotResult": ["other", "chan-need"]})
        self.assertEqual(ted.lots_from_notice(avis, {"no-rece", "all-rej"}), [])

    def test_offres_toutes_rejetees_reste_le_motif_publie(self):
        avis = dict(FONTAINEBLEAU, **{"BT-144-LotResult": ["other", "all-rej"]})
        self.assertEqual([l["reasonCode"] for l in ted.lots_from_notice(avis, {"no-rece", "all-rej"})], ["all-rej"])

    def test_zero_ignore_dans_les_pays_ou_il_est_mis_par_defaut(self):
        # Italie, 24/11 au 24/12/2026 : 22 des 43 lots « toutes les offres rejetées » affichent quand même 0 offre
        self.assertEqual(ted.lots_from_notice(dict(FONTAINEBLEAU, **{"buyer-country": ["ITA"]}), {"no-rece", "all-rej"}), [])

    def test_la_requete_demande_aussi_les_lots_a_zero_offre(self):
        q = ted.build_query(dt.date(2026, 11, 24), ["no-rece", "all-rej"], ["FRA"])
        self.assertIn("BT-759-LotResult=0", q)
        self.assertIn("BT-144-LotResult IN (no-rece all-rej)", q)

    def test_la_requete_ne_les_demande_pas_si_absence_d_offre_n_est_pas_un_motif_voulu(self):
        self.assertNotIn("BT-759-LotResult=0", ted.build_query(dt.date(2026, 11, 24), ["all-rej"], ["FRA"]))


if __name__ == "__main__":
    unittest.main()
