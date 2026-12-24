"""Page des mentions légales : complète ou absente, jamais à moitié remplie."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_site  # noqa: E402

EDITEUR = dict(nom="Prénom Nom EI", directeur="Prénom Nom", adresse="1 rue de l'Exemple, 87000 Limoges, France", telephone="+33 5 00 00 00 00", siren="123 456 789")


class Mentions(unittest.TestCase):
    def test_contient_tout_ce_que_la_loi_demande(self):
        b = build_site.mentions(EDITEUR)
        for x in ("Prénom Nom EI", "1 rue de l&#x27;Exemple, 87000 Limoges, France", "+33 5 00 00 00 00", "123 456 789", "contact@jovianlabsstudio.com", "GitHub, Inc.", "Directeur de la publication", "/privacy/"):
            self.assertIn(x, b)

    def test_tableau_lisible_sur_telephone(self):
        """Les tableaux du site ont une largeur minimale de 640 px : l'adresse était coupée sur un téléphone."""
        self.assertIn("<table class='fiche'>", build_site.mentions(EDITEUR))
        self.assertRegex((build_site.ROOT / "assets/style.css").read_text(encoding="utf-8"), r"table\.fiche\{min-width:0")

    def test_refuse_une_fiche_incomplete(self):
        for champ in EDITEUR:
            with self.assertRaises(ValueError, msg=champ):
                build_site.mentions(dict(EDITEUR, **{champ: " "}))

    def test_pas_de_page_ni_de_lien_sans_fiche(self):
        if not (build_site.ROOT / "tools/site/editeur.json").exists():
            self.assertFalse((build_site.ROOT / "mentions-legales").exists())
            self.assertNotIn("mentions-legales", build_site.footer("fr"))

    def test_page_publiee_complete_et_hors_des_moteurs(self):
        fiche = build_site.ROOT / "tools/site/editeur.json"
        if not fiche.exists():
            self.skipTest("pas de fiche")
        t = (build_site.ROOT / "mentions-legales/index.html").read_text(encoding="utf-8")
        for v in json.loads(fiche.read_text(encoding="utf-8")).values():
            self.assertIn(build_site.esc(v), t)
        self.assertIn("noindex", t)
        self.assertNotIn("mentions-legales", (build_site.ROOT / "sitemap-home.xml").read_text(encoding="utf-8"))
        for langue in build_site.LANGS:
            self.assertIn("/mentions-legales/", build_site.footer(langue))

    def test_la_politique_de_donnees_dit_d_ou_viennent_les_adresses(self):
        t = (build_site.ROOT / "privacy/index.html").read_text(encoding="utf-8")
        self.assertIn("official contract award notice", t)
        self.assertIn("avis officiel d&#x27;attribution" if "avis officiel d&#x27;attribution" in t else "avis officiel d'attribution", t)


if __name__ == "__main__":
    unittest.main()
