"""Google Search Console pour le rapport du lundi : clics, impressions, pages et requêtes des 28 derniers jours.

Lecture seule, avec un compte de service Google ajouté comme utilisateur (restreint) de la propriété Search Console.
Secret GitHub : GSC_SA_JSON (le fichier JSON de la clé du compte de service, collé tel quel). Sans ce secret, rien n'est lu.
Rien n'est imprimé dans les journaux publics : les chiffres ne vont que dans l'e-mail.
"""
import datetime as dt
import json
import urllib.parse

SITE_URL = "https://jovianlabsstudio.com/"
SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"


def gsc(raw, site=SITE_URL, days=28, today=None):
    if not raw:
        return None
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    creds = service_account.Credentials.from_service_account_info(json.loads(raw), scopes=[SCOPE])
    s = AuthorizedSession(creds)
    url = f"https://searchconsole.googleapis.com/webmasters/v3/sites/{urllib.parse.quote(site, safe='')}/searchAnalytics/query"
    end = (today or dt.date.today()) - dt.timedelta(days=3)  # Search Console publie avec 2 à 3 jours de retard
    start = end - dt.timedelta(days=days - 1)
    p_end, p_start = start - dt.timedelta(days=1), start - dt.timedelta(days=days)

    def q(dims, limit, a=start, b=end):
        r = s.post(url, json={"startDate": a.isoformat(), "endDate": b.isoformat(), "dimensions": dims, "rowLimit": limit}, timeout=60)
        r.raise_for_status()
        return r.json().get("rows", [])

    def total(a, b):
        rows = q([], 1, a, b)
        r = rows[0] if rows else {}
        return dict(clicks=int(r.get("clicks", 0)), impressions=int(r.get("impressions", 0)), position=r.get("position"))

    short = lambda u: u.replace(site.rstrip("/"), "") or "/"
    return dict(
        period=f"{start.isoformat()} → {end.isoformat()}",
        now=total(start, end), before=total(p_start, p_end),
        pages=[(short(r["keys"][0]), int(r["clicks"]), int(r["impressions"])) for r in q(["page"], 8)],
        queries=[(r["keys"][0], int(r["clicks"]), int(r["impressions"])) for r in q(["query"], 8)],
        countries=[(r["keys"][0].upper(), int(r["impressions"])) for r in q(["country"], 6)],
    )
