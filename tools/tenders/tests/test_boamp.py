"""Contact de l'acheteur dans un avis BOAMP (formats eForms et MAPA)."""
import json
import datetime as dt
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tenderslib import boamp  # noqa: E402


def org(nom, mel):
    return {"efac:Company": {"cac:PartyName": {"cbc:Name": {"#text": nom}}, "cac:Contact": {"cbc:ElectronicMail": mel}}}


def eforms(*orgs):
    return json.dumps({"EFORMS": {"ContractNotice": {"ext:UBLExtensions": {"efac:Organizations": {"efac:Organization": list(orgs)}}}}})


class DateLimite(unittest.TestCase):
    def test_ignore_une_date_limite_a_plus_d_un_an(self):
        """Coquille de saisie (2924-07-19) ou système ouvert plusieurs années : ce n'est pas une occasion à saisir."""
        avis = [dict(idweb=i, objet="Travaux de voirie - relance du lot 2", donnees="{}", datelimitereponse=d, nomacheteur="Commune X")
                for i, d in (("26-1", "2027-01-22T12:00:00+00:00"), ("24-2", "2924-07-19T12:00:00+00:00"), ("25-3", "2029-09-26T12:00:00+00:00"))]
        with mock.patch.object(boamp, "_get", lambda p: dict(total_count=3, results=avis if not p["offset"] else [])):
            self.assertEqual([r["noticeId"] for r in boamp.relaunched_calls(dt.date(2026, 12, 24))], ["26-1"])

    def test_une_seule_ligne_par_dossier_la_derniere_version(self):
        """Un avis corrigé est republié : l'ancien reste « ouvert » avec sa date limite périmée (Menton, décembre 2026)."""
        base = dict(objet="Assurances - relance du lot 2", donnees="{}", nomacheteur="Commune X")
        avis = [dict(base, idweb="26-9", datelimitereponse="2027-01-21T12:00:00+00:00", contractfolderid="d1"),
                dict(base, idweb="26-8", datelimitereponse="2027-01-22T12:00:00+00:00", contractfolderid="d2"),
                dict(base, idweb="26-7", datelimitereponse="2027-01-04T12:00:00+00:00", contractfolderid="d1"),
                dict(base, idweb="26-6", datelimitereponse="2027-01-05T12:00:00+00:00"), dict(base, idweb="26-5", datelimitereponse="2027-01-06T12:00:00+00:00")]
        with mock.patch.object(boamp, "_get", lambda p: dict(total_count=5, results=avis if not p["offset"] else [])):
            self.assertEqual([r["noticeId"] for r in boamp.relaunched_calls(dt.date(2026, 12, 24))], ["26-9", "26-8", "26-6", "26-5"])


class Contact(unittest.TestCase):
    def test_eforms_premiere_adresse_de_service(self):
        self.assertEqual(boamp.contact(eforms(org("Commune X", "marches@commune-x.fr"), org("Tribunal administratif", "greffe.ta@juradm.fr"))), "marches@commune-x.fr")

    def test_eforms_jamais_l_adresse_du_tribunal(self):
        self.assertIsNone(boamp.contact(eforms(org("Commune X", "jean.dupont@commune-x.fr"), org("Tribunal administratif de Lyon", "contact@ta-lyon.juradm.fr"))))

    def test_mapa(self):
        d = json.dumps({"MAPA": {"organisme": {"acheteurPublic": "Commune X", "coord": {"mel": "mairie@commune-x.fr"}}}})
        self.assertEqual(boamp.contact(d), "mairie@commune-x.fr")

    def test_donnees_illisibles(self):
        self.assertIsNone(boamp.contact("pas du json"))


if __name__ == "__main__":
    unittest.main()
