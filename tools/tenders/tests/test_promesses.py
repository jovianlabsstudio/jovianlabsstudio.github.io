"""Rien sur le site ne promet « moins de concurrents » : mesuré sur les avis français de 2026, un lot relancé reçoit autant d'offres que les autres (médiane 3)."""
import re
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
SOURCES = ["tools/tenders/build.py", "tools/alerts/page.py", "tools/alerts/alerts.py", "tools/site/i18n_site.py", "tools/tenders/assurance.py"]
INTERDIT = re.compile(r"fewer (competitors|bidders)|less competition|little competition|avec moins de concurr|peu de concurrence|weniger (Wettbewerb|Bietern)|wenig Wettbewerb|"
                      r"menos competi|poca competencia|(con|spesso con) meno concorren|poca concorrenza|mniejszej konkurencji|niewielką konkurencją|競争の少ない|竞争更少|竞争往往更少|경쟁은? ?적은|경쟁이")


class Promesses(unittest.TestCase):
    def test_aucune_promesse_de_concurrence_plus_faible(self):
        for s in SOURCES:
            t = re.sub(r'"\s*\n\s*f?"', "", (RACINE / s).read_text(encoding="utf-8"))  # recolle les chaînes coupées sur deux lignes
            t = re.sub(r'"[^"]*\?"', "", t)  # la FAQ pose la question, et y répond non
            self.assertEqual([m.group(0) for m in INTERDIT.finditer(t)], [], s)


if __name__ == "__main__":
    unittest.main()
