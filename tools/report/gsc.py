"""Google Search Console pour le rapport du lundi : clics, impressions, pages et requêtes des 28 derniers jours.

Lecture seule, avec un compte de service Google ajouté comme utilisateur (restreint) de la propriété Search Console.
Deux façons de s'authentifier (secrets GitHub) :
- GSC_OAUTH_JSON : {"client_id": …, "client_secret": …, "refresh_token": …} du Gmail de la marque (propriétaire de la propriété),
  obtenu avec l'OAuth Playground. C'est la voie retenue : depuis mai 2026, Search Console refuse d'ajouter les nouveaux
  comptes de service (« adresse e-mail introuvable », bogue reconnu par Google).
- GSC_SA_JSON : clé JSON d'un compte de service ajouté comme utilisateur de la propriété.
Sans secret, rien n'est lu.
Rien n'est imprimé dans les journaux publics : les chiffres ne vont que dans l'e-mail.
"""
import datetime as dt
import json
import urllib.parse

SITE_URL = "https://jovianlabsstudio.com/"
DOMAIN_PROPERTY = "sc-domain:jovianlabsstudio.com"
SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"


def gsc(raw, site=None, days=28, today=None):
    """Essaie la propriété « Préfixe de l'URL », puis la propriété « Domaine »."""
    if not raw:
        return None
    if site:
        return _gsc(raw, site, days, today)
    try:
        return _gsc(raw, SITE_URL, days, today)
    except Exception as e:  # noqa: BLE001
        if getattr(getattr(e, "response", None), "status_code", None) in (403, 404):
            return _gsc(raw, DOMAIN_PROPERTY, days, today)
        raise


def _gsc(raw, site, days=28, today=None):
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account

    raw = raw.strip()
    if raw.startswith("{"):
        info = json.loads(raw)
    else:  # secret = le refresh token seul ; l'ID et le code secret du client sont dans deux autres secrets
        import os
        info = {"refresh_token": raw, "client_id": os.environ.get("GSC_CLIENT_ID", "").strip(),
                "client_secret": os.environ.get("GSC_CLIENT_SECRET", "").strip()}
        if not info["client_id"] or not info["client_secret"]:
            raise ValueError("secrets GSC_CLIENT_ID / GSC_CLIENT_SECRET manquants")
    for k in ("web", "installed"):  # JSON du client téléchargé depuis Google Cloud, avec "refresh_token" ajouté à côté
        if isinstance(info.get(k), dict):
            info = {**info[k], **{x: v for x, v in info.items() if x != k}}
    if "client_id" in info and "client_email" not in info and "refresh_token" not in info:
        raise ValueError("refresh_token manquant dans GSC_OAUTH_JSON")
    if "refresh_token" in info:
        from google.oauth2.credentials import Credentials
        creds = Credentials(None, refresh_token=info["refresh_token"], client_id=info["client_id"],
                            client_secret=info["client_secret"], token_uri="https://oauth2.googleapis.com/token", scopes=[SCOPE])
    else:
        creds = service_account.Credentials.from_service_account_info(info, scopes=[SCOPE])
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

    base = "https://jovianlabsstudio.com"
    short = lambda u: u.replace(base, "") or "/"
    return dict(
        period=f"{start.isoformat()} → {end.isoformat()}",
        now=total(start, end), before=total(p_start, p_end),
        pages=[(short(r["keys"][0]), int(r["clicks"]), int(r["impressions"])) for r in q(["page"], 8)],
        queries=[(r["keys"][0], int(r["clicks"]), int(r["impressions"])) for r in q(["query"], 8)],
        countries=[(r["keys"][0].upper(), int(r["impressions"])) for r in q(["country"], 6)],
    )


if __name__ == "__main__":
    # Diagnostic sans données : n'affiche que des codes (les journaux du dépôt sont publics).
    import os
    raw = os.environ.get("GSC_OAUTH_JSON") or os.environ.get("GSC_SA_JSON")
    if not raw:
        raise SystemExit("GSC_OAUTH_JSON et GSC_SA_JSON absents")
    print("auth:", "oauth" if os.environ.get("GSC_OAUTH_JSON") else "compte de service")
    for prop in (SITE_URL, DOMAIN_PROPERTY):
        try:
            _gsc(raw, prop)
            print(f"{prop}: OK")
        except Exception as e:  # noqa: BLE001
            code = getattr(getattr(e, "response", None), "status_code", None)
            why = ""
            try:
                err = e.response.json().get("error", {})
                reasons = [d.get("reason") for d in err.get("details", []) if d.get("reason")]
                msg = err.get("message", "")
                hint = ("API non activée" if "has not been used" in msg or "disabled" in msg.lower()
                        else "compte de service sans accès à cette propriété" if "sufficient permission" in msg
                        else "")
                why = f"{err.get('status', '')} {','.join(reasons)} {hint}".strip()
            except Exception:  # noqa: BLE001
                pass
            import re as _re
            detail = _re.sub(r"[A-Za-z0-9_\-./]{20,}", "…", str(e))[:160]  # masque tout ce qui ressemble à un jeton
            print(f"{prop}: {type(e).__name__} {code or ''} {why} | {detail}")
