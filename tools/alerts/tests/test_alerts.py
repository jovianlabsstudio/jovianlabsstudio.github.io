"""python3 -m unittest discover -s tools/alerts/tests   (sans réseau, aucun envoi)"""
import csv
import datetime as dt
import io
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import alerts  # noqa: E402

JOUR = dt.date(2027, 1, 4)
ECHEC = dict(key="F|1", kind="failed", country="FRA", source="TED", title="Assurances de la commune", buyer="Commune X", published="2027-01-02",
             cpv="66510000", sector="assurance-finance", value=None, currency=None, url="https://ted.europa.eu/en/notice/-/detail/1-2027",
             reasons=["no-rece"], lots=["Dommages aux biens"], department="33", contact="marches@commune-x.fr",
             place="Gironde, Nouvelle-Aquitaine")


def courriel(plan):
    sub = dict(email="a@b.fr", plan=plan, country="FRA", sector="assurance-finance", keywords="", language="fr")
    return alerts.compose(sub, [ECHEC], {"autre": "2026-12-28"}, JOUR)


class ContactAcheteur(unittest.TestCase):
    def test_pro_donne_l_adresse_de_service_et_le_departement(self):
        _, corps, _, _, _, _ = courriel("pro")
        self.assertIn("marches@commune-x.fr", corps)
        self.assertIn("Commune X (33)", corps)

    def test_le_gratuit_montre_l_echec_sans_le_contact(self):
        _, corps, texte, _, _, _ = courriel("free")
        self.assertNotIn("marches@commune-x.fr", corps + texte)
        self.assertIn("Assurances de la commune", corps)

    def test_le_csv_a_les_deux_colonnes(self):
        piece = courriel("pro")[3].decode("utf-8-sig")
        ligne = next(csv.DictReader(io.StringIO(piece)))
        self.assertEqual((ligne["department"], ligne["buyer_contact"]), ("33", "marches@commune-x.fr"))


class LettresCollees(unittest.TestCase):
    def test_oeuvre_s_ecrit_de_deux_facons(self):
        """« maîtrise d'œuvre » et « maitrise d'oeuvre » : les deux écritures se croisent dans les avis."""
        for titre, mot in (("Marché de MAITRISE D'OEUVRE", "maîtrise d'œuvre"), ("Gros œuvre", "gros oeuvre")):
            self.assertTrue(alerts.matches(dict(ECHEC, title=titre), dict(country="FRA", sector="all", keywords=mot)), titre)


def echecs(n):
    return [dict(ECHEC, key=f"F|{i}", title=f"Marché {i}", published=f"2027-01-0{i}", lots=[f"Lot {i}a", f"Lot {i}b"]) for i in range(1, n + 1)]


class Gratuit(unittest.TestCase):
    """Le premier inscrit est un courtier à qui on avait promis les nouveaux lots restés sans offre : l'e-mail gratuit doit en montrer."""
    SUB = dict(email="a@b.fr", plan="free", country="FRA", sector="assurance-finance", keywords="", language="fr")

    def test_les_trois_echecs_les_plus_recents_puis_le_nombre_des_autres(self):
        _, corps, texte, _, _, m = alerts.compose(self.SUB, echecs(5), {}, JOUR)
        self.assertEqual(m, 5)
        for contenu in (corps, texte):
            self.assertEqual([i for i in range(1, 6) if f"Marché {i}" in contenu], [3, 4, 5])
            self.assertIn("+ 2 autres procédures infructueuses", contenu)

    def test_aucun_reste_aucune_phrase(self):
        _, corps, texte, _, _, _ = alerts.compose(self.SUB, echecs(2), {}, JOUR)
        self.assertNotIn("+ ", texte)
        self.assertNotIn("+ 0", corps)

    def test_les_cinq_relances_promises_restent(self):
        rel = [dict(key=f"R|BOAMP|{i}", kind="relaunch", country="FRA", source="BOAMP", title=f"Relance {i}", buyer="Commune X", deadline=f"2027-02-0{i}", published="2027-01-02",
                    sector="assurance-finance", url="u") for i in range(1, 8)]
        corps = alerts.compose(self.SUB, rel + echecs(4), {}, JOUR)[1]
        self.assertEqual([i for i in range(1, 8) if f"Relance {i}" in corps], [1, 2, 3, 4, 5])
        self.assertEqual([i for i in range(1, 5) if f"Marché {i}" in corps], [2, 3, 4])
        self.assertIn("+ 2 autres appels relancés et 1 procédure infructueuse", corps)


class Lisible(unittest.TestCase):
    def test_un_echec_dit_quels_lots(self):
        for plan in ("free", "pro"):
            corps, texte = courriel(plan)[1:3]
            self.assertIn("Dommages aux biens", corps, plan)
            self.assertIn("Dommages aux biens", texte, plan)

    def test_pas_de_s_entre_parentheses_en_francais(self):
        sujet, corps, texte, _, _, _ = courriel("free")
        self.assertIn("0 appel relancé, 1 échec ", sujet)
        self.assertNotIn("(s)", sujet + corps + texte)

    def test_les_dates_s_ecrivent_comme_dans_le_pays(self):
        self.assertEqual([alerts.fdate("2027-01-04", l) for l in ("fr", "es", "it", "de", "en")], ["04/01/2027", "04/01/2027", "04/01/2027", "04.01.2027", "4 Jan 2027"])
        self.assertEqual(alerts.fdate(None, "fr"), "")
        self.assertIn("02/01/2027", courriel("free")[1])

    def test_l_avis_ted_s_ouvre_dans_la_langue_de_l_abonne(self):
        corps, texte = courriel("free")[1:3]
        self.assertIn("https://ted.europa.eu/fr/notice/-/detail/1-2027", corps)
        self.assertNotIn("ted.europa.eu/en/", corps + texte)


class PageDuSite(unittest.TestCase):
    """L'offre gratuite ne liste que les échecs les plus récents : elle mène à la page publique qui les montre tous."""

    def test_page_du_pays_du_secteur_et_du_mot_cle(self):
        for sub, attendu in ((dict(country="FRA", sector="assurance-finance", keywords="Gironde"), "/tenders/france/assurance-finance/?q=Gironde"),
                             (dict(country="FRA", sector="travaux", keywords="peinture Gironde, plâtrerie Gironde"), "/tenders/france/travaux/"),  # le filtre de la page ne connaît pas « ou »
                             (dict(country="FRA", sector="all", keywords=""), "/tenders/france/"),
                             (dict(country="DEU", sector="travaux", keywords=""), "/de/tenders/germany/?s=travaux"),
                             (dict(country="ROU", sector="autres", keywords="IT"), "/tenders/romania/?s=autres&q=IT")):
            self.assertEqual(alerts.page_du_site(sub), "https://jovianlabsstudio.com" + attendu)

    def test_le_lien_est_dans_l_offre_gratuite_seulement(self):
        lien = "https://jovianlabsstudio.com/tenders/france/assurance-finance/"
        self.assertIn(lien, courriel("free")[1])
        self.assertIn(lien, courriel("free")[2])  # version texte
        self.assertNotIn(lien, courriel("pro")[1])


class AjoutDesContacts(unittest.TestCase):
    def test_chaque_source_est_interrogee_avec_ses_propres_numeros(self):
        items = [dict(key="F|1-2027", source="TED", url="https://ted.europa.eu/en/notice/-/detail/1-2027"),
                 dict(key="R|TED|2-2027", source="TED", url="https://ted.europa.eu/en/notice/-/detail/2-2027"),
                 dict(key="R|BOAMP|27-15", source="BOAMP", url="https://www.boamp.fr/pages/avis/?q=idweb:27-15")]
        alerts.add_contacts(items, ted=lambda n: {"1-2027": "a@x.fr"} if n == ["1-2027", "2-2027"] else {}, boamp=lambda n: {"27-15": "b@y.fr"} if n == ["27-15"] else {})
        self.assertEqual([x.get("contact") for x in items], ["a@x.fr", None, "b@y.fr"])

    def test_une_panne_des_sources_n_empeche_pas_l_envoi(self):
        def panne(n):
            raise RuntimeError("TED API error")
        items = [dict(key="F|1-2027", source="TED")]
        alerts.add_contacts(items, ted=panne, boamp=panne)
        self.assertIsNone(items[0].get("contact"))


class PreuveDeRelance(unittest.TestCase):
    def test_l_e_mail_cite_la_phrase_de_l_avis(self):
        x = dict(key="R|BOAMP|27-15", kind="relaunch", country="FRA", source="BOAMP", title="Pain", buyer="Commune X", deadline="2027-01-22", published="2027-01-02",
                 sector="alimentation", confidence="text", url="u", evidence="Le lot n° 1 a été déclaré infructueux.")
        sub = dict(email="a@b.fr", plan="free", country="FRA", sector="all", keywords="", language="fr")
        self.assertIn("« Le lot n° 1 a été déclaré infructueux. »", alerts.compose(sub, [x], {}, JOUR)[1])


    def test_le_titre_n_est_pas_repete_quand_c_est_lui_la_preuve(self):
        x = dict(key="R|BOAMP|27-16", kind="relaunch", country="FRA", source="BOAMP", title="Entretien des espaces verts - Relance lot 8", buyer="Commune X",
                 deadline="2027-01-22", published="2027-01-02", sector="nettoyage-dechets", confidence="text", url="u", evidence="Entretien des espaces verts - Relance lot 8")
        corps = alerts.compose(dict(email="a@b.fr", plan="free", country="FRA", sector="all", keywords="", language="fr"), [x], {}, JOUR)[1]
        self.assertEqual(corps.count("Relance lot 8"), 1)
        self.assertIn(">relance<", corps)


class Lieu(unittest.TestCase):
    def test_un_mot_cle_peut_etre_un_departement_ou_une_region(self):
        for mots, attendu in (("gironde", True), ("Nouvelle-Aquitaine", True), ("flotte bretagne, dommages gironde", True), ("Bretagne", False)):
            self.assertEqual(alerts.matches(ECHEC, dict(country="FRA", sector="all", keywords=mots)), attendu, mots)


class PremierEnvoi(unittest.TestCase):
    def test_un_nouvel_abonne_recoit_les_30_derniers_jours(self):
        sub = dict(email="a@b.fr", plan="pro", country="FRA", sector="all", keywords="", language="fr")
        deja = {"F|1": "2026-12-28"}
        self.assertEqual(alerts.compose(sub, [ECHEC], deja, JOUR)[5], 0)
        self.assertEqual(alerts.compose(dict(sub, first=True), [ECHEC], deja, JOUR)[5], 1)

    def test_le_premier_envoi_parle_de_30_jours_dans_chaque_langue(self):
        semaine = dict(fr="cette semaine", en="this week", de="diese Woche", es="esta semana", it="questa settimana")
        for lang, mot in semaine.items():
            for plan in ("free", "pro"):
                sub = dict(email="a@b.fr", plan=plan, country="FRA", sector="all", keywords="", language=lang, first=True)
                corps = alerts.compose(sub, [ECHEC], {}, JOUR)[1]
                self.assertNotIn(mot, corps, (lang, plan))
                self.assertIn("30", corps, (lang, plan))

    def test_nouvel_abonne_depuis_moins_de_sept_jours(self):
        self.assertEqual([alerts.is_first(d, JOUR) for d in ("2026-12-30T10:00:00Z", "2026-12-28T09:00:00Z", "2026-12-20T10:00:00Z", None, "")],
                         [True, True, False, False, False])


if __name__ == "__main__":
    unittest.main()
