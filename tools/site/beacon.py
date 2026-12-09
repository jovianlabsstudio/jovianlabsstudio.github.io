"""Ajoute la balise Cloudflare Web Analytics à toutes les pages déjà publiées (une seule fois par page).

Les générateurs l'ajoutent d'eux-mêmes via chrome.header() ; ce script sert pour les pages qui ne sont pas régénérées chaque semaine.
python3 tools/site/beacon.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from chrome import ROOT, beacon  # noqa: E402

tag = beacon()
if not tag:
    raise SystemExit("CF_BEACON_TOKEN vide dans tools/site/chrome.py")
n = 0
for f in ROOT.rglob("*.html"):
    if ".git" in f.parts or "/tools/" in str(f) or "hf-space" in f.parts:
        continue
    t = f.read_text(encoding="utf-8")
    if "cloudflareinsights.com/beacon" in t or "</body>" not in t:
        continue
    f.write_text(t.replace("</body>", tag + "</body>", 1), encoding="utf-8")
    n += 1
print("pages:", n)
