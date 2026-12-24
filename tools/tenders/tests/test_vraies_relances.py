"""« Infructuosité » cité dans les voies de recours n'est pas une relance.

Jeu réel : les 104 appels BOAMP ouverts le 24 décembre 2026 dont le texte contient « infructu… », étiquetés à la main (51 vraies relances,
53 fausses : formules de recours, règles d'attribution, démentis)."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tenderslib import boamp  # noqa: E402

JEU = json.loads((Path(__file__).parent / "data" / "relances_etiquetees.json").read_text())


def preuve(objet, *textes):
    return boamp.preuve_relance(objet, json.dumps({"EFORMS": {"t": list(textes)}}, ensure_ascii=False))


class JeuReel(unittest.TestCase):
    def test_chaque_avis_est_bien_classe(self):
        faux = [(x["id"], x["relance"]) for x in JEU if bool(preuve(x["objet"], *x["textes"])) != x["relance"]]
        self.assertEqual(faux, [])


class Regles(unittest.TestCase):
    def test_la_preuve_est_la_phrase_de_l_avis(self):
        self.assertEqual(preuve("Entretien d'ouvrages", "Texte. Cette procédure est une relance du marché 2026M036 qui a été déclarée infructueuse. Autre phrase."),
                         "Cette procédure est une relance du marché 2026M036 qui a été déclarée infructueuse.")

    def test_une_longue_phrase_est_raccourcie_autour_du_motif_sans_adresse_de_personne(self):
        longue = ("Les opérateurs confirment leur présence auprès de jeanne.dupont@groupement.fr " + "avant la visite prévue sur le site " * 8 +
                  "la présente procédure concerne exclusivement les lots 1 et 2 lesquels ont été déclarés infructueux à l'issue de la première procédure.")
        p = preuve("Travaux", longue)
        self.assertNotIn("@", p)
        self.assertIn("déclarés infructueux", p)
        self.assertLessEqual(len(p), 260)

    def test_voie_de_recours_coupee_par_un_retour_a_la_ligne(self):
        self.assertIsNone(preuve("Audit", "- Un recours pour excès de pouvoir contre la décision de déclaration sans\nsuite (pour infructuosité) : dans un délai de\n2 mois"))

    def test_guillemets_doublement_encodes(self):
        self.assertEqual(preuve("Travaux", "Relance du lot 3 &amp;quot;Bois&amp;quot; suite à infructuosité."), 'Relance du lot 3 "Bois" suite à infructuosité.')
        self.assertEqual(preuve("Lot &amp;quot;Bois&amp;quot; - Relance"), 'Lot "Bois" - Relance')

    def test_relance_dans_l_objet_seulement(self):
        self.assertEqual(preuve("Transports sanitaires - Relance du lot 12E", "Recours pour excès de pouvoir contre la déclaration d'infructuosité"),
                         "Transports sanitaires - Relance du lot 12E")

    def test_le_plan_de_relance_economique_n_en_est_pas_une(self):
        self.assertIsNone(preuve("Étude du plan de relance économique de la vallée", "Recours en cas d'infructuosité"))

    def test_phrases_vues_dans_d_autres_avis(self):
        # échantillon de 160 avis de septembre à novembre 2026, jamais vus avant d'écrire la règle
        for t in ("La présente consultation fait suite à une procédure initiale déclarée sans suite pour des raisons spécifiques autres que celles liées à l'infructuosité.",
                  "Le présent marché fait l'objet d'une prestation supplémentaire : rebouchage du forage dans le cas où la recherche en eau serait infructueuse.",
                  "Ces prestations isolées présenteraient un risque majeur d'infructuosité ou de surcoûts disproportionnés, relance comprise.",
                  "Si la procédure est annulée ou infructueuse, elle sera relancée : oui",
                  "En cas d'infructuosité ou de déclaration sans suite du lot, ce dernier peut être relancé.",
                  "Toute entreprise qui n'aura pas réalisé cette visite obligatoire verra son offre déclarée infructueuse",
                  "Il s'agit de la relance du lot 1 de la consultation n° 2026-011, déclaré sans suite pour un autre motif que l'infructuosité."):
            self.assertIsNone(preuve("Travaux", t), t)
        for t in ("Cependant, ce lot a été déclaré infructueux pour cause d'offres irrégulières.",
                  "Du fait de l'infructuosité de l'appel d'offre initial, il ressort de l'actuelle procédure un caractère imprévu d'urgence.",
                  "Le lot n° 3 a quant à lui été déclaré infructueux.",
                  "Travaux courants de revêtement de sol avec amiante, suite à lot 18 infructueux de l'AOO GHT2026079."):
            self.assertTrue(preuve("Travaux", t), t)

    def test_aucune_offre_deposee_sans_le_mot_infructueux(self):
        self.assertTrue(preuve("Viabilité hivernale", "Le lot n° 1 a été déclaré sans suite pour le motif qu'aucune offre n'a été déposée."))

    def test_aucune_offre_dans_une_regle_generale(self):
        self.assertIsNone(preuve("Voirie", "Si aucune offre n'est reçue pour un lot, le pouvoir adjudicateur pourra le relancer."))


class AppelsRelances(unittest.TestCase):
    def test_seuls_les_avis_prouves_sortent_avec_leur_preuve(self):
        def avis(i, objet, texte):
            return dict(idweb=i, objet=objet, nomacheteur="Commune X", dateparution="2026-12-20", datelimitereponse="2027-01-22T12:00:00", code_departement=["6"],
                        type_marche=["SERVICES"], url_avis="u", donnees=json.dumps({"MAPA": {"organisme": {}, "t": texte}}, ensure_ascii=False))
        rep = {"total_count": 2, "results": [avis("1", "Pain", "La présente consultation fait suite à une première procédure infructueuse."),
                                             avis("2", "Lait", "Recours pour excès de pouvoir contre la déclaration d'infructuosité.")]}
        with mock.patch.object(boamp, "_get", lambda p, retries=5: rep):
            r = list(boamp.relaunched_calls())
        self.assertEqual([(x["noticeId"], x["relaunchEvidence"], x["department"]) for x in r],
                         [("1", "La présente consultation fait suite à une première procédure infructueuse.", "06")])


if __name__ == "__main__":
    unittest.main()
