"""python3 -m unittest discover -s tools/alerts/tests   (sans réseau, aucun envoi)

GitHub démarre nos passages programmés avec 8 à 17 h de retard (mesuré du 30 novembre au 28 décembre 2026) et peut en sauter.
Le robot passe donc deux fois, dimanche et lundi : l'e-mail doit partir une seule fois, le lundi à 7 h 30."""
import contextlib
import datetime as dt
import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import alerts  # noqa: E402

UTC = dt.timezone.utc


def utc(*a):
    return dt.datetime(*a, tzinfo=UTC)


def element(i, publie="2027-01-02"):
    return dict(key=f"F|{i}", kind="failed", country="FRA", source="TED", title=f"Marché {i}", buyer="Commune X", published=publie, sector="assurance-finance",
                url=f"https://ted.europa.eu/en/notice/-/detail/{i}-2027", reasons=["no-rece"], lots=[])


def abonne(nom, depuis, plan="free"):
    return dict(id=f"id-{nom}", email=f"{nom}@exemple.fr", plan=plan, country="FRA", sector="assurance-finance", keywords="", language="fr", since=depuis)


ANCIEN, RECENT = abonne("ancien", "2026-12-01T10:00:00Z"), abonne("recent", "2026-12-30T08:33:32.123Z")
DIMANCHE, LUNDI = utc(2027, 1, 3, 20, 15), utc(2027, 1, 4, 14, 46)


class Passage:
    """Un passage du robot, avec la mémoire laissée par les précédents."""

    def __init__(self):
        self.etat, self.seen = {}, {"F|0": "2026-12-28"}

    def lancer(self, quand, subs, items, panne=()):
        envois = []

        def envoyer(sub, sujet, corps, texte, piece, depart, lundi):
            if sub["email"] in panne:
                raise OSError("coupure")
            envois.append((sub["email"].split("@")[0], [i for i in range(9) if f"Marché {i}<" in corps], depart, "30 derniers jours" in corps))
        self.log = io.StringIO()
        with contextlib.redirect_stdout(self.log):
            self.rates = alerts.tournee(subs, items, self.etat, self.seen, quand, envoyer)
        return envois


class HeureDEnvoi(unittest.TestCase):
    def test_aux_heures_de_bureau_tout_de_suite_sinon_7_h_30_le_jour_ouvre_suivant(self):
        lundi, mardi = utc(2027, 1, 4, 6, 30), utc(2027, 1, 5, 6, 30)
        for quand, attendu in ((utc(2027, 1, 3, 12, 40), lundi), (utc(2027, 1, 4, 5, 50), lundi), (utc(2027, 1, 4, 14, 46), None), (utc(2027, 1, 4, 23, 17), mardi),
                               (utc(2027, 1, 4, 18, 30), mardi), (utc(2027, 1, 1, 19, 0), lundi), (utc(2027, 1, 2, 9, 0), lundi)):
            self.assertEqual(alerts.heure_d_envoi(quand), attendu, quand)

    def test_l_ete_7_h_30_a_paris_font_5_h_30_utc(self):
        self.assertEqual(alerts.heure_d_envoi(utc(2027, 7, 4, 12, 0)), utc(2027, 7, 5, 5, 30))


class DeuxPassages(unittest.TestCase):
    def test_le_dimanche_prepare_l_e_mail_du_lundi_matin(self):
        p = Passage()
        depart = utc(2027, 1, 4, 6, 30)
        self.assertEqual(p.lancer(DIMANCHE, [ANCIEN, RECENT], [element(0), element(1)]),
                         [("ancien", [1], depart, False), ("recent", [0, 1], depart, True)])

    def test_le_lundi_ne_renvoie_rien_a_ceux_qui_l_ont_deja(self):
        p = Passage()
        p.lancer(DIMANCHE, [ANCIEN, RECENT], [element(0), element(1)])
        self.assertEqual(p.lancer(LUNDI, [ANCIEN, RECENT], [element(0), element(1), element(2)]), [])

    def test_un_inscrit_du_lundi_matin_recoit_le_sien_le_jour_meme(self):
        p = Passage()
        p.lancer(DIMANCHE, [ANCIEN], [element(0), element(1)])
        nouveau = abonne("nouveau", "2027-01-04T08:05:00Z")
        self.assertEqual(p.lancer(LUNDI, [ANCIEN, nouveau], [element(0), element(1)]), [("nouveau", [0, 1], None, True)])
        self.assertEqual(p.lancer(utc(2027, 1, 5, 9, 0), [ANCIEN, nouveau], [element(1)]), [])

    def test_un_marche_paru_entre_les_deux_passages_est_annonce_la_semaine_suivante(self):
        p = Passage()
        p.lancer(DIMANCHE, [ANCIEN], [element(0), element(1)])
        p.lancer(LUNDI, [ANCIEN], [element(0), element(1), element(2)])
        envois = p.lancer(utc(2027, 1, 10, 20, 0), [ANCIEN, RECENT], [element(0), element(1), element(2)])
        self.assertEqual([(n, m, premier) for n, m, _, premier in envois], [("ancien", [2], False), ("recent", [2], False)])

    def test_si_github_saute_le_dimanche_le_lundi_sert_tout_le_monde(self):
        self.assertEqual([e[0] for e in Passage().lancer(LUNDI, [ANCIEN, RECENT], [element(1)])], ["ancien", "recent"])

    def test_une_panne_n_arrete_pas_les_autres_et_se_voit(self):
        p = Passage()
        self.assertEqual([e[0] for e in p.lancer(DIMANCHE, [ANCIEN, RECENT], [element(1)], panne=["ancien@exemple.fr"])], ["recent"])
        self.assertEqual(p.rates, 1)

    def test_ni_adresse_ni_nombre_d_abonnes_dans_le_journal_ni_dans_la_memoire(self):
        """Le journal et le dépôt sont publics."""
        p = Passage()
        p.lancer(DIMANCHE, [ANCIEN, RECENT], [element(1)], panne=["ancien@exemple.fr"])
        self.assertNotRegex(p.log.getvalue() + json.dumps(p.etat), r"@|id-|2 |assurance")
        self.assertEqual(p.etat, dict(lundi="2027-01-04", abonnes_lus="2027-01-03T20:15:00"))


class Resend(unittest.TestCase):
    def appeler(self, *reponses, depart=None, cle=None):
        demandes = []

        def ouvrir(req, timeout):
            demandes.append(req)
            r = reponses[len(demandes) - 1]
            if isinstance(r, Exception):
                raise r
            return contextlib.closing(io.BytesIO(json.dumps(r).encode()))
        with mock.patch.object(alerts.urllib.request, "urlopen", ouvrir), mock.patch.object(alerts.time, "sleep"):
            self.demandes = demandes
            return alerts.resend_send("k", "a@b.fr", "s", "<p>c</p>", "c", None, depart, cle)

    def erreur(self, code):
        return urllib.error.HTTPError("https://api.resend.com/emails", code, "x", {}, None)

    def test_l_heure_et_la_cle_contre_les_doublons_sont_transmises(self):
        self.assertEqual(self.appeler({"id": "1"}, depart=utc(2027, 1, 4, 6, 30), cle="2027-01-04-id"), "1")
        self.assertEqual(json.loads(self.demandes[0].data)["scheduled_at"], "2027-01-04T06:30:00Z")
        self.assertEqual(self.demandes[0].get_header("Idempotency-key"), "2027-01-04-id")

    def test_sans_heure_l_envoi_est_immediat(self):
        self.appeler({"id": "1"})
        self.assertNotIn("scheduled_at", json.loads(self.demandes[0].data))
        self.assertIsNone(self.demandes[0].get_header("Idempotency-key"))

    def test_une_coupure_est_reessayee_avec_la_meme_cle(self):
        self.assertEqual(self.appeler(OSError("coupure"), self.erreur(503), {"id": "2"}, cle="c"), "2")
        self.assertEqual({d.get_header("Idempotency-key") for d in self.demandes}, {"c"})

    def test_un_refus_n_est_pas_reessaye(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.appeler(self.erreur(422), {"id": "3"})
        self.assertEqual(len(self.demandes), 1)


class Abonnes(unittest.TestCase):
    def test_polar_donne_l_identifiant_et_la_date_d_inscription(self):
        produit = alerts.CFG["products"]["free"]
        page = dict(items=[dict(id="s1", product=dict(id=produit), customer=dict(email="a@b.fr"), started_at="2026-12-30T08:33:32Z",
                                custom_field_data=dict(country="FRA", sector="assurance-finance"))], pagination=dict(max_page=1))
        with mock.patch.object(alerts.urllib.request, "urlopen", lambda req, timeout: contextlib.closing(io.BytesIO(json.dumps(page).encode()))):
            s, = alerts.polar_subscribers("t")
        self.assertEqual((s["id"], s["since"], s["plan"], s["country"]), ("s1", "2026-12-30T08:33:32Z", "free", "FRA"))


if __name__ == "__main__":
    unittest.main()
