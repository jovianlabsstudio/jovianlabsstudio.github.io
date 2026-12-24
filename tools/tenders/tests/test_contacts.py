"""Adresse de l'acheteur (seulement une adresse de service) et département français."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tenderslib import boamp, contacts, ted  # noqa: E402
from test_ted import FONTAINEBLEAU  # noqa: E402


class AdresseDeService(unittest.TestCase):
    def test_garde_les_adresses_de_service(self):
        for m in ("marchespublics@cc-sudestuaire.fr", "commande.publique@siba-bassin-arcachon.fr", "marches.publics@saintandredecubzac.fr",
                  "contact@ville.fr", "marches@sdis35.fr", "secretariatdumaire@lyslezlannoy.fr", "Vergabestelle@stadt-x.de", "zamowienia@gmina.pl",
                  "contratacion@ayto.es", "ufficio.gare@comune.it", "achats@chu.fr", "dcp-marches@departement.fr", "purchasing@city.ie"):
            self.assertEqual(contacts.adresse_service(m), m.lower(), m)

    def test_refuse_une_adresse_au_nom_d_une_personne(self):
        for m in ("jean.dupont@ville.fr", "m.journoud@nantes.port.fr", "p.godeby@gmail.com", "claire.gourdier@region.fr", "jdupont@ville.fr"):
            self.assertIsNone(contacts.adresse_service(m), m)

    def test_refuse_l_adresse_d_une_plateforme_qui_n_est_pas_l_acheteur(self):
        self.assertIsNone(contacts.adresse_service("publications-joue@aws-france.com"))

    def test_refuse_ce_qui_n_est_pas_une_adresse(self):
        for m in (None, "", "marches", "https://marches.ville.fr"):
            self.assertIsNone(contacts.adresse_service(m))


class Departement(unittest.TestCase):
    def test_code_nuts_vers_departement(self):
        self.assertEqual([contacts.departement(c) for c in ("FR102", "FRJ13", "FRM02", "FRY40", "FRI23")], ["77", "34", "2B", "974", "87"])

    def test_inconnu_ou_autre_pays(self):
        self.assertEqual([contacts.departement(c) for c in (None, "DE212", "FRZZZ", "FR1")], [None] * 4)


    def test_code_boamp_remis_en_forme(self):
        self.assertEqual([contacts.code_departement(c) for c in ("6", "33", "20A", "20B", "974", None, "")], ["06", "33", "2A", "2B", "974", None, None])

    def test_nom_du_departement_et_de_la_region(self):
        self.assertEqual([contacts.lieu(c) for c in ("33", "2B", "974", "87", None, "999")],
                         ["Gironde, Nouvelle-Aquitaine", "Haute-Corse, Corse", "La Réunion", "Haute-Vienne, Nouvelle-Aquitaine", None, None])

    def test_tous_les_departements_ont_un_nom(self):
        self.assertEqual([d for d in set(contacts._NUTS.values()) if not contacts.lieu(d)], [])
        self.assertEqual(len(set(contacts._NUTS.values())), 101)


class DansLesLots(unittest.TestCase):
    def test_le_lot_porte_le_departement_et_le_contact(self):
        avis = dict(FONTAINEBLEAU, **{"buyer-email": ["marches@fontainebleau.fr"]})
        lot = ted.lots_from_notice(avis, {"no-rece"})[0]
        self.assertEqual((lot["department"], lot["contact"]), ("77", "marches@fontainebleau.fr"))

    def test_sans_adresse_de_service_le_contact_est_vide(self):
        avis = dict(FONTAINEBLEAU, **{"buyer-email": ["jean.dupont@fontainebleau.fr"]})
        self.assertIsNone(ted.lots_from_notice(avis, {"no-rece"})[0]["contact"])


class RechercheDesContacts(unittest.TestCase):
    def test_ted_par_numero_d_avis(self):
        def faux(requete, champs, page_size=250):
            self.assertIn("903309-2026", requete)
            return iter([{"publication-number": "903309-2026", "buyer-email": ["marches@fontainebleau.fr"]},
                         {"publication-number": "903310-2026", "buyer-email": ["jean.dupont@ville.fr"]}])
        with mock.patch.object(ted, "_iterate", faux):
            self.assertEqual(ted.contacts(["903309-2026", "903310-2026"]), {"903309-2026": "marches@fontainebleau.fr"})

    def test_ted_sans_numero_ne_demande_rien(self):
        with mock.patch.object(ted, "_iterate", side_effect=AssertionError("aucun appel attendu")):
            self.assertEqual(ted.contacts([]), {})

    def test_boamp_par_identifiant(self):
        def faux(p, retries=5):
            self.assertIn('"26-113493"', p["where"])
            return {"total_count": 1, "results": [{"idweb": "26-113493", "donnees": '{"MAPA": {"organisme": {"coord": {"mel": "mairie@x.fr"}}}}'}]}
        with mock.patch.object(boamp, "_get", faux):
            self.assertEqual(boamp.contacts(["26-113493"]), {"26-113493": "mairie@x.fr"})


if __name__ == "__main__":
    unittest.main()
