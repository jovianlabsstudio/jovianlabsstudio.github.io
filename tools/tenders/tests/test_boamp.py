"""Contact de l'acheteur dans un avis BOAMP (formats eForms et MAPA)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tenderslib import boamp  # noqa: E402


def org(nom, mel):
    return {"efac:Company": {"cac:PartyName": {"cbc:Name": {"#text": nom}}, "cac:Contact": {"cbc:ElectronicMail": mel}}}


def eforms(*orgs):
    return json.dumps({"EFORMS": {"ContractNotice": {"ext:UBLExtensions": {"efac:Organizations": {"efac:Organization": list(orgs)}}}}})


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
