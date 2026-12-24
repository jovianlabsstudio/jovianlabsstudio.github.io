"""Page « Assurance des collectivités » : classement des lots, lots sans offre, suite donnée, chiffres."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import assurance  # noqa: E402


def lot(i, titre, statut="selec-w", motif=None, offres="2"):
    r = {"cbc:TenderResultCode": {"#text": statut}, "efac:TenderLot": {"cbc:ID": {"#text": i}},
         "efac:ReceivedSubmissionsStatistics": [{"efbc:StatisticsCode": {"#text": "t-sme"}, "efbc:StatisticsNumeric": "0"},
                                                {"efbc:StatisticsCode": {"#text": "tenders"}, "efbc:StatisticsNumeric": offres}]}
    if motif:
        r["efac:DecisionReason"] = {"efbc:DecisionReasonCode": {"#text": motif}}
    return i, titre, r


def avis(idweb, date, acheteur, lots, lies=(), dep="33"):
    d = {"EFORMS": {"ContractAwardNotice": {"efac:NoticeResult": {"efac:LotResult": [r for _, _, r in lots]},
         "cac:ProcurementProjectLot": [{"cbc:ID": {"#text": i}, "cac:ProcurementProject": {"cbc:Name": {"#text": t}}} for i, t, _ in lots]}}}
    return dict(idweb=idweb, dateparution=date, nomacheteur=acheteur, objet="Services d'assurances", code_departement=[dep], famille="JOUE",
                annonce_lie=list(lies), url_avis=f"https://www.boamp.fr/pages/avis/?q=idweb:{idweb}", donnees=json.dumps(d))


def appel(idweb, date, limite, acheteur):
    return dict(idweb=idweb, dateparution=date, datelimitereponse=limite, nomacheteur=acheteur, objet="Assurances", url_avis=f"https://x/{idweb}")


A = avis("26-9", "2026-12-24", "Mairie d&#039;Aire", [lot("LOT-1", "Responsabilité civile", "clos-nw", "other", "0"),
                                                       lot("LOT-2", "Véhicules à moteur", "clos-nw", "other", "3"),
                                                       lot("LOT-3", "Dommages aux biens")], lies=["26-1"])


class Familles(unittest.TestCase):
    def test_classement_par_titre(self):
        for titre, f in (("ASSURANCE DES DOMMAGES AUX BIENS ET DES RISQUES ANNEXES", "Dommages aux biens"), ("Flotte automobile et auto-missions", "Véhicules"),
                         ("Protection fonctionnelle des agents et des élus", "Protection juridique"), ("Responsabilité civile", "Responsabilité civile"),
                         ("Cyber-risques", "Cyber"), ("Risques statutaires du personnel", "Risques statutaires"), ("Dommages ouvrage", "Construction"),
                         ("Complémentaire santé", "Santé, prévoyance"), ("Lot n°1", "Autres"),
                         ("Dommage aux biens - Bris de machine - Tous risques informatiques", "Dommages aux biens"), ("Tous risques informatiques", "Cyber")):
            self.assertEqual(assurance.famille(titre), f, titre)


class Lots(unittest.TestCase):
    def test_seul_le_lot_a_zero_offre_est_retenu(self):
        self.assertEqual([x["titre"] for x in assurance.lots(A) if x["zero"]], ["Responsabilité civile"])

    def test_tous_les_lots_comptent_au_denominateur(self):
        self.assertEqual(len(assurance.lots(A)), 3)

    def test_nombre_d_offres_des_lots_attribues_seulement(self):
        a = avis("26-8", "2026-12-20", "Y", [lot("LOT-1", "Cyber", offres="1"), lot("LOT-2", "Véhicules", offres="4"), lot("LOT-3", "Cyber", "clos-nw", "other", "0"), lot("LOT-4", "Cyber", offres="0")])
        self.assertEqual([x["offres"] for x in assurance.lots(a)], [1, 4, None, None])  # zéro offre sur un lot attribué : saisie sans valeur

    def test_avis_illisible(self):
        self.assertEqual(assurance.lots(dict(A, donnees="{")), [])


class Suite(unittest.TestCase):
    J = dt.date(2026, 12, 24)

    def test_appel_encore_ouvert_du_meme_acheteur(self):
        s = assurance.suite(A, [appel("26-1", "2026-09-27", "2026-11-02", "Mairie d'Aire"), appel("26-20", "2026-12-20", "2027-01-22", "MAIRIE D'AIRE")], self.J)
        self.assertEqual((s["etat"], s["idweb"], s["limite"]), ("ouvert", "26-20", "2027-01-22"))

    def test_l_appel_d_origine_n_est_pas_une_relance(self):
        self.assertIsNone(assurance.suite(A, [appel("26-1", "2026-09-27", "2026-11-02", "Mairie d'Aire")], self.J))

    def test_un_appel_anterieur_a_l_appel_d_origine_n_est_pas_une_relance(self):
        self.assertIsNone(assurance.suite(A, [appel("26-1", "2026-09-27", "2026-11-02", "Mairie d'Aire"), appel("26-0", "2026-05-02", "2026-06-02", "Mairie d'Aire")], self.J))

    def test_nouvel_appel_deja_clos(self):
        s = assurance.suite(A, [appel("26-1", "2026-09-27", "2026-11-02", "Mairie d'Aire"), appel("26-15", "2026-11-20", "2026-12-15", "Mairie d'Aire")], self.J)
        self.assertEqual(s["etat"], "clos")

    def test_un_appel_pour_une_autre_assurance_n_est_pas_la_suite(self):
        appels = [appel("26-1", "2026-09-27", "2026-11-02", "Mairie d'Aire"),
                  dict(appel("26-20", "2026-12-20", "2027-01-22", "Mairie d'Aire"), objet="Services d'assurance complémentaire santé")]
        self.assertIsNone(assurance.suite(A, appels, self.J, {"Responsabilité civile"}))
        appels[1]["objet"] = "Marché d'assurance : responsabilité civile, relance"
        self.assertEqual(assurance.suite(A, appels, self.J, {"Responsabilité civile"})["idweb"], "26-20")

    def test_un_appel_general_compte_quel_que_soit_le_lot(self):
        appels = [appel("26-1", "2026-09-27", "2026-11-02", "Mairie d'Aire"), appel("26-20", "2026-12-20", "2027-01-22", "Mairie d'Aire")]
        self.assertEqual(assurance.suite(A, appels, self.J, {"Véhicules"})["idweb"], "26-20")

    def test_sans_appel_d_origine_connu_on_ne_conclut_rien(self):
        self.assertIsNone(assurance.suite(dict(A, annonce_lie=[]), [appel("26-15", "2026-06-20", "2026-07-15", "Mairie d'Aire")], self.J))


class Nom(unittest.TestCase):
    def test_departement_pas_repete(self):
        self.assertEqual(assurance.nom_acheteur(dict(A, nomacheteur="Ville de Bagnols sur Cèze (30)", code_departement=["30"])), "Ville de Bagnols sur Cèze (30)")

    def test_un_nom_de_service_est_remplace_par_celui_de_la_collectivite(self):
        noms = ("Tribunal Administratif de Nancy", "Ville d'Épinal")  # le tribunal est parfois cité en premier
        d = json.dumps({"EFORMS": {"efac:Organizations": {"efac:Organization": [{"efac:Company": {"cac:PartyName": {"cbc:Name": {"#text": n}}}} for n in noms]}}})
        self.assertEqual(assurance.nom_acheteur(dict(A, nomacheteur="Service marchés publics", code_departement=["88"], donnees=d)), "Ville d'Épinal (88)")


class Page(unittest.TestCase):
    def test_page_complete_sans_adresse_ni_entite_brute(self):
        with tempfile.TemporaryDirectory() as d:
            assurance.ecrire(Path(d), [A], [], dt.date(2026, 12, 24))
            h = (Path(d) / "fr/assurance-collectivites/index.html").read_text()
        self.assertIn("Aire (33)", h)
        self.assertNotIn("&amp;#039;", h)
        self.assertIn("1 lot sur 3", h)
        self.assertIn("Depuis le 1er mai 2026", h)
        self.assertRegex(h, r"0,0.%</b><span>des lots attribués n'ont reçu qu'une seule offre \(0 sur 1\)")
        self.assertNotIn(" %<", h)  # espace insécable avant le signe
        self.assertNotRegex(h, r"[\w.]+@(?!jovianlabsstudio)")


if __name__ == "__main__":
    unittest.main()
