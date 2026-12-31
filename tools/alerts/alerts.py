"""Alertes e-mail hebdomadaires « seconde chance » (appels d'offres relancés et procédures infructueuses).

Abonnés : abonnements actifs Polar (produits « free » et « pro » de config.json, champs personnalisés country / sector /
keywords / language). Envoi : API Resend. Nouveautés : éléments jamais vus (state/seen.json, mis à jour après envoi).
Une tournée par semaine, le lundi à 7 h 30 (state/envoi.json) ; aux autres passages, seulement les nouveaux inscrits.

python alerts.py --preview FRA --sector informatique --lang fr --plan pro   -> preview/*.html (aucun envoi)
python alerts.py --test-to adresse@exemple.com --country FRA --plan pro      -> envoi d'un seul e-mail de test
python alerts.py                                                            -> envoi à tous les abonnés (POLAR_TOKEN, RESEND_API_KEY)
"""
import argparse
import base64
import csv
import datetime as dt
import html
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "config.json").read_text())
sys.path.insert(0, str(HERE.parent / "tenders"))
from build import COUNTRIES, LOCAL, SECTOR_I18N, SECTORS, country_name, notice_url  # noqa: E402
from tenderslib import boamp, ted  # noqa: E402

UA = "jovianlabs-alerts/1.0"
PARIS, UTC = ZoneInfo("Europe/Paris"), dt.timezone.utc
SECTOR_LABEL = {s[0]: (s[1], s[2]) for s in SECTORS}
SECTOR_LABEL["autres"] = ("Autres", "Other")
COUNTRY_FR = {"FRA": "France", "DEU": "Allemagne", "ITA": "Italie", "ESP": "Espagne", "POL": "Pologne", "ROU": "Roumanie",
              "NLD": "Pays-Bas", "BEL": "Belgique", "AUT": "Autriche", "PRT": "Portugal", "CZE": "Tchéquie", "SWE": "Suède",
              "FIN": "Finlande", "DNK": "Danemark", "IRL": "Irlande", "GRC": "Grèce"}

T = {
    "fr": dict(subj="Seconde chance · {n} appel(s) relancé(s), {m} échec(s) · {where}",
               subj_none="Seconde chance · rien de nouveau cette semaine · {where}",
               hello="Voici les nouveautés de la semaine : {where}.",
               first=dict(hello='Bienvenue. Voici les 30 derniers jours : {where}. Ensuite, seulement les nouveautés, chaque lundi.', fail='Procédures infructueuses des 30 derniers jours (aucune offre ou toutes rejetées)', free_more='+ {k} autre(s) appel(s) relancé(s) et {m} procédure(s) infructueuse(s) dans vos critères sur 30 jours.'),
               rel="Appels d'offres ouverts qui relancent une procédure infructueuse ou sans suite",
               fail="Procédures infructueuses publiées cette semaine (aucune offre ou toutes rejetées)",
               soon="Toujours ouverts, date limite dans les 14 jours",
               none="Rien de nouveau cette semaine dans vos critères.",
               deadline="Date limite", buyer="Acheteur", proc="Procédure", value="Valeur est.", published="Publié", why="Motif",
               no_rece="aucune offre", all_rej="offres rejetées", high="relance probable", medium="relance possible",
               text="l'avis mentionne l'infructuosité", again="relance",
               tip=("Une procédure infructueuse peut être relancée, ou passée en procédure négociée sans publication (article "
                    "R2122-2 du code de la commande publique, article 32 de la directive 2014/24/UE) : un fournisseur qui se signale "
                    "tôt auprès de l'acheteur a sa chance."),
               free_more="+ {k} autre(s) appel(s) relancé(s) et {m} procédure(s) infructueuse(s) dans vos critères cette semaine.",
               upgrade="Tout recevoir : liste complète, procédures sans offre, adresse de l'acheteur et fichier CSV (abonnement Pro)",
               csv="Le fichier CSV joint contient toutes les lignes.",
               manage="Gérer ou résilier mon abonnement", why_get="Vous recevez cet e-mail car vous êtes abonné aux alertes « seconde chance » de Jovian Labs.",
               daily="Besoin d'un suivi quotidien ou de plusieurs pays ? Notre Actor Apify fait la même recherche à la demande.",
               sources="Sources : TED (Office des publications de l'UE) et BOAMP (DILA, Licence Ouverte). Vérifiez toujours l'avis officiel."),
    "en": dict(subj="Second chance · {n} relaunched call(s), {m} failure(s) · {where}",
               subj_none="Second chance · nothing new this week · {where}",
               hello="Here is what is new this week for {where}.",
               first=dict(hello='Welcome. Here are the last 30 days for {where}; after this, only what is new, every Monday.', fail='Procedures that failed in the last 30 days (no tenders or all rejected)', free_more='+ {k} more relaunched call(s) and {m} failed procedure(s) for your criteria over 30 days.'),
               rel="Open calls that relaunch a failed procedure",
               fail="Procedures that failed this week (no tenders or all rejected)",
               soon="Still open, deadline within 14 days",
               none="Nothing new this week for your criteria.",
               deadline="Deadline", buyer="Buyer", proc="Procedure", value="Est. value", published="Published", why="Why",
               no_rece="no tenders", all_rej="all rejected", high="strong match", medium="likely match", text="notice mentions the failure", again="relaunch",
               tip=("Under Directive 2014/24/EU (Article 32), a buyer whose procedure received no suitable tenders may relaunch it or "
                    "negotiate without prior publication: a supplier who contacts the buyer early has a real chance."),
               free_more="+ {k} more relaunched call(s) and {m} failed procedure(s) for your criteria this week.",
               upgrade="Get everything: full list, failed procedures, the buyer's address and the CSV file (Pro)",
               csv="The attached CSV file contains every row.",
               manage="Manage or cancel my subscription", why_get="You receive this email because you subscribed to the Jovian Labs second-chance alerts.",
               daily="Need daily monitoring or several countries? Our Apify Actor runs the same search on demand.",
               sources="Sources: TED (EU Publications Office) and BOAMP (DILA, Licence Ouverte). Always check the official notice."),
    "de": dict(subj="Zweite Chance · {n} Neuausschreibung(en), {m} gescheiterte(s) Verfahren · {where}",
               subj_none="Zweite Chance · diese Woche nichts Neues · {where}",
               hello="Das ist neu diese Woche für {where}.",
               first=dict(hello='Willkommen. Das sind die letzten 30 Tage für {where}; danach kommt jeden Montag nur das Neue.', fail='Gescheiterte Verfahren der letzten 30 Tage (kein Angebot oder alle ausgeschlossen)', free_more='+ {k} weitere Neuausschreibung(en) und {m} gescheiterte(s) Verfahren für Ihre Kriterien in 30 Tagen.'),
               rel="Offene Ausschreibungen nach einem gescheiterten Verfahren",
               fail="Diese Woche gescheiterte Verfahren (kein Angebot oder alle ausgeschlossen)",
               soon="Noch offen, Frist in den nächsten 14 Tagen",
               none="Diese Woche nichts Neues für Ihre Kriterien.",
               deadline="Frist", buyer="Auftraggeber", proc="Verfahren", value="Gesch. Wert", published="Veröffentlicht", why="Grund",
               no_rece="kein Angebot", all_rej="alle ausgeschlossen", high="sehr wahrscheinlich", medium="wahrscheinlich",
               text="Bekanntmachung nennt das Scheitern", again="Neuausschreibung",
               tip=("Nach Artikel 32 der Richtlinie 2014/24/EU darf ein Auftraggeber, dessen Verfahren keine geeigneten Angebote erhielt, "
                    "neu ausschreiben oder ohne vorherige Bekanntmachung verhandeln: Wer sich früh beim Auftraggeber meldet, hat eine echte Chance."),
               free_more="+ {k} weitere Neuausschreibung(en) und {m} gescheiterte(s) Verfahren für Ihre Kriterien diese Woche.",
               upgrade="Alles erhalten: vollständige Liste, gescheiterte Verfahren, Adresse des Auftraggebers und CSV-Datei (Pro)",
               csv="Die angehängte CSV-Datei enthält alle Zeilen.",
               manage="Abonnement verwalten oder kündigen",
               why_get="Sie erhalten diese E-Mail, weil Sie die Second-Chance-Alerts von Jovian Labs abonniert haben.",
               daily="Tägliche Überwachung oder mehrere Länder? Unser Apify-Actor führt dieselbe Suche auf Abruf aus.",
               sources="Quellen: TED (Amt für Veröffentlichungen der EU) und BOAMP (DILA). Prüfen Sie immer die offizielle Bekanntmachung."),
    "es": dict(subj="Segunda oportunidad · {n} licitación(es) relanzada(s), {m} procedimiento(s) fallido(s) · {where}",
               subj_none="Segunda oportunidad · nada nuevo esta semana · {where}",
               hello="Esto es lo nuevo esta semana para {where}.",
               first=dict(hello='Le damos la bienvenida. Estos son los últimos 30 días para {where}; después, solo las novedades, cada lunes.', fail='Procedimientos fallidos de los últimos 30 días (sin ofertas o todas rechazadas)', free_more='+ {k} licitación(es) relanzada(s) más y {m} procedimiento(s) fallido(s) con sus criterios en 30 días.'),
               rel="Licitaciones abiertas que relanzan un procedimiento fallido",
               fail="Procedimientos que fracasaron esta semana (sin ofertas o todas rechazadas)",
               soon="Aún abiertas, plazo en los próximos 14 días",
               none="Nada nuevo esta semana con sus criterios.",
               deadline="Plazo", buyer="Comprador", proc="Procedimiento", value="Valor est.", published="Publicado", why="Motivo",
               no_rece="sin ofertas", all_rej="todas rechazadas", high="coincidencia alta", medium="coincidencia probable",
               text="el anuncio menciona el fracaso", again="nueva licitación",
               tip=("Según el artículo 32 de la Directiva 2014/24/UE, un órgano de contratación cuyo procedimiento no recibió ofertas adecuadas "
                    "puede volver a licitar o negociar sin publicación previa: el proveedor que contacta pronto tiene una oportunidad real."),
               free_more="+ {k} licitación(es) relanzada(s) más y {m} procedimiento(s) fallido(s) con sus criterios esta semana.",
               upgrade="Recibirlo todo: lista completa, procedimientos desiertos, dirección del comprador y archivo CSV (Pro)",
               csv="El archivo CSV adjunto contiene todas las filas.",
               manage="Gestionar o cancelar mi suscripción",
               why_get="Recibe este correo porque se suscribió a las alertas de segunda oportunidad de Jovian Labs.",
               daily="¿Necesita seguimiento diario o varios países? Nuestro Actor de Apify hace la misma búsqueda bajo demanda.",
               sources="Fuentes: TED (Oficina de Publicaciones de la UE) y BOAMP (DILA). Compruebe siempre el anuncio oficial."),
    "it": dict(subj="Seconda possibilità · {n} gara/e ripubblicata/e, {m} procedura/e fallita/e · {where}",
               subj_none="Seconda possibilità · niente di nuovo questa settimana · {where}",
               hello="Ecco le novità della settimana per {where}.",
               first=dict(hello='Le diamo il benvenuto. Ecco gli ultimi 30 giorni per {where}; poi solo le novità, ogni lunedì.', fail='Procedure fallite degli ultimi 30 giorni (nessuna offerta o tutte escluse)', free_more='+ altre {k} gara/e ripubblicata/e e {m} procedura/e fallita/e per i suoi criteri in 30 giorni.'),
               rel="Gare aperte che ripropongono una procedura fallita",
               fail="Procedure fallite questa settimana (nessuna offerta o tutte escluse)",
               soon="Ancora aperte, scadenza entro 14 giorni",
               none="Niente di nuovo questa settimana per i suoi criteri.",
               deadline="Scadenza", buyer="Stazione appaltante", proc="Procedura", value="Valore stim.", published="Pubblicato", why="Motivo",
               no_rece="nessuna offerta", all_rej="tutte escluse", high="corrispondenza forte", medium="corrispondenza probabile",
               text="l'avviso cita l'esito negativo", again="nuova gara",
               tip=("Secondo l'articolo 32 della direttiva 2014/24/UE, una stazione appaltante la cui procedura non ha ricevuto offerte adeguate "
                    "può ripubblicare la gara o negoziare senza previa pubblicazione: il fornitore che si fa avanti presto ha una possibilità concreta."),
               free_more="+ altre {k} gara/e ripubblicata/e e {m} procedura/e fallita/e per i suoi criteri questa settimana.",
               upgrade="Ricevere tutto: elenco completo, procedure deserte, indirizzo dell'ente e file CSV (Pro)",
               csv="Il file CSV allegato contiene tutte le righe.",
               manage="Gestisci o disdici l'abbonamento",
               why_get="Riceve questa email perché si è iscritto agli avvisi «seconda possibilità» di Jovian Labs.",
               daily="Serve un monitoraggio quotidiano o più paesi? Il nostro Actor Apify fa la stessa ricerca su richiesta.",
               sources="Fonti: TED (Ufficio delle pubblicazioni dell'UE) e BOAMP (DILA). Verifichi sempre l'avviso ufficiale."),
}


# Offre gratuite, ce qui n'est pas montré dans l'e-mail : seulement des relances, ou seulement des échecs (les deux : « free_more »).
RESTE = {"fr": ("+ {k} autre(s) appel(s) relancé(s) dans vos critères.", "+ {m} autre(s) procédure(s) infructueuse(s) dans vos critères."),
         "en": ("+ {k} more relaunched call(s) for your criteria.", "+ {m} more failed procedure(s) for your criteria."),
         "de": ("+ {k} weitere Neuausschreibung(en) für Ihre Kriterien.", "+ {m} weitere gescheiterte Verfahren für Ihre Kriterien."),
         "es": ("+ {k} licitación(es) relanzada(s) más con sus criterios.", "+ {m} procedimiento(s) fallido(s) más con sus criterios."),
         "it": ("+ altre {k} gara/e ripubblicata/e per i suoi criteri.", "+ altre {m} procedura/e fallita/e per i suoi criteri.")}
SUR_LE_SITE = {"fr": "Les voir sur le site :", "en": "See them on the site:", "de": "Auf der Website ansehen:", "es": "Verlos en el sitio:", "it": "Vederle sul sito:"}


# --------------------------------------------------------------------------- données
def load_items(codes):
    items = []
    for c in codes:
        f = HERE / "data" / f"{c}.json"
        if f.exists():
            items += json.loads(f.read_text())["items"]
    return items


def load_seen():
    f = HERE / "state" / "seen.json"
    return json.loads(f.read_text()) if f.exists() else {}


def save_seen(seen, today):
    cutoff = (today - dt.timedelta(days=180)).isoformat()
    seen = {k: v for k, v in seen.items() if v >= cutoff}
    (HERE / "state").mkdir(exist_ok=True)
    (HERE / "state" / "seen.json").write_text(json.dumps(seen, sort_keys=True, indent=0))


def load_envoi():
    """Mémoire de la dernière tournée : son lundi, et l'heure à laquelle les abonnés ont été lus. Le dépôt est public : jamais d'adresse ici."""
    f = HERE / "state" / "envoi.json"
    return json.loads(f.read_text()) if f.exists() else {}


def save_envoi(etat):
    (HERE / "state").mkdir(exist_ok=True)
    (HERE / "state" / "envoi.json").write_text(json.dumps(etat, sort_keys=True))


def heure_d_envoi(maintenant):
    """None aux heures de bureau (tout de suite), sinon 7 h 30, heure de Paris, le prochain jour ouvré."""
    ici = maintenant.astimezone(PARIS)
    if ici.weekday() < 5 and dt.time(7, 30) <= ici.time() < dt.time(19):
        return None
    jour = ici.date() + dt.timedelta(days=1 if ici.hour >= 19 else 0)
    while jour.weekday() > 4:
        jour += dt.timedelta(days=1)
    return dt.datetime.combine(jour, dt.time(7, 30), PARIS).astimezone(UTC)


def is_new(item, seen, today):
    if seen:  # régime normal : jamais vu auparavant
        return item["key"] not in seen
    # premier envoi : seulement ce qui a été publié dans les 7 derniers jours
    return (item.get("published") or "") >= (today - dt.timedelta(days=7)).isoformat()


def add_contacts(items, ted, boamp):
    """Ajoute l'adresse de service de l'acheteur, lue dans l'avis officiel au moment de l'envoi : elle ne figure pas dans les
    données du dépôt, qui sont publiques. Une panne de la source laisse seulement la case vide."""
    for source, chercher in (("TED", ted), ("BOAMP", boamp)):
        mine = {x["key"].rsplit("|", 1)[-1]: x for x in items if x.get("source") == source}
        try:
            trouves = chercher(sorted(mine)) if mine else {}
        except Exception as e:  # noqa: BLE001
            print(f"contacts {source}: {e}")
            continue
        for numero, mel in trouves.items():
            if numero in mine:
                mine[numero]["contact"] = mel


def is_first(started, today):
    """Abonné depuis moins d'une semaine : son premier e-mail contient tout ce qui est encore dans les données (30 jours)."""
    return bool(started) and started[:10] >= (today - dt.timedelta(days=7)).isoformat()


def matches(item, sub):
    if item["country"] != sub["country"]:
        return False
    if sub.get("sector") and sub["sector"] not in ("all", "") and item.get("sector") != sub["sector"]:
        return False
    # même règle que le filtre du site : les virgules séparent des alternatives, tous les mots d'une alternative doivent
    # se trouver dans le titre, l'acheteur ou les lots, sans tenir compte des accents
    kws = [plain(k).split() for k in (sub.get("keywords") or "").split(",") if k.strip()]
    if kws:
        # « place » : département et région de l'acheteur (France), pour un mot-clé comme « Gironde » ou « nettoyage Occitanie »
        text = plain(" ".join([item.get("title") or "", item.get("buyer") or "", item.get("place") or "", *map(str, item.get("lots") or [])]))
        return any(all(w in text for w in k) for k in kws)
    return True


def plain(s):
    s = unicodedata.normalize("NFD", s.lower().replace("ł", "l").replace("ß", "ss").replace("œ", "oe").replace("æ", "ae").replace("’", "'"))
    return "".join(c for c in s if not unicodedata.combining(c))


# --------------------------------------------------------------------------- rendu
def accord(texte, lang):
    """« 1 appel(s) relancé(s), 5 échec(s) » devient « 1 appel relancé, 5 échecs » : chaque (s) suit le nombre qui le précède."""
    if lang not in ("fr", "en"):
        return texte
    n = [0]

    def un(m):
        if m[1]:
            n[0] = int(m[1])
            return m[1]
        return "s" if (n[0] > 1 if lang == "fr" else n[0] != 1) else ""
    return re.sub(r"(\d+)|\(s\)", un, texte)


def fdate(d, lang):
    if not d:
        return ""
    a, m, j = d[:10].split("-")
    if lang == "en":
        return f"{int(j)} {'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[int(m) - 1]} {a}"
    return (f"{j}.{m}.{a}" if lang == "de" else f"{j}/{m}/{a}")


def quels_lots(x):
    """Les lots restés sans offre, quand le titre ne les dit pas déjà."""
    L = [l for l in dict.fromkeys(re.sub(r"\s+", " ", l).strip() for l in x.get("lots") or []) if l and plain(l) != plain(x.get("title") or "")]
    reste = (x.get("n_lots") or 0) - len(x.get("lots") or [])
    return "; ".join(l[:90] for l in L) + (f" (+{reste})" if L and reste > 0 else "")


def esc(x):
    return html.escape(str(x if x is not None else ""))


def money(v, cur):
    if not v:
        return ""
    return f"{v:,.0f} {cur or ''}".replace(",", " ").strip()


def where_label(sub, lang):
    c = country_name(sub["country"], lang)
    sec = sub.get("sector")
    if sec and sec not in ("all", ""):
        fr, en = SECTOR_LABEL.get(sec, (sec, sec))
        c += " · " + (fr if lang == "fr" else SECTOR_I18N.get(sec, {}).get(lang, en))
    if (sub.get("keywords") or "").strip():
        c += " · « " + sub["keywords"].strip() + " »" if lang == "fr" else " · “" + sub["keywords"].strip() + "”"
    return c


def default_language(country):
    lang = "fr" if country == "FRA" else LOCAL.get(country, "en")
    return lang if lang in T else "en"  # pages en polonais, mais e-mails pas encore traduits


TD = "padding:7px 8px;border-bottom:1px solid #e4e2da;vertical-align:top;font-size:14px"
TH = "padding:7px 8px;border-bottom:2px solid #e4e2da;text-align:left;font-size:12px;color:#55566e;text-transform:uppercase"


def buyer_cell(x, contact=False):
    """Acheteur et département ; l'adresse de service publiée dans l'avis seulement dans l'offre Pro."""
    dep = f" ({x['department']})" if x.get("department") else ""
    mail = (f"<div style='font-size:12px'><a href='mailto:{esc(x['contact'])}' style='color:#2a2e78'>{esc(x['contact'])}</a></div>"
            if contact and x.get("contact") else "")
    return esc((x.get("buyer") or "") + dep) + mail


def table_rel(items, t, lang, contact=False):
    rows = []
    for x in items:
        preuve = x.get("evidence")
        if preuve:  # phrase de l'avis, ou simple mention quand le titre dit déjà « relance »
            tag = t["again"] if preuve.rstrip(".") in (x.get("title") or "") else f"« {preuve} »"
        else:
            tag = t.get(x.get("confidence") or "medium", t["medium"])
        rows.append(f"<tr><td style='{TD};white-space:nowrap'>{fdate(x.get('deadline'), lang)}</td><td style='{TD}'>{buyer_cell(x, contact)}</td>"
                    f"<td style='{TD}'><a href='{esc(notice_url(x.get('url'), lang))}' style='color:#2a2e78'>{esc((x.get('title') or '')[:180])}</a>"
                    f"<div style='font-size:12px;color:#c98f2c'>{esc(tag)}</div></td>"
                    f"<td style='{TD};white-space:nowrap'>{esc(money(x.get('value'), x.get('currency')))}</td></tr>")
    return (f"<table style='border-collapse:collapse;width:100%'><tr><th style='{TH}'>{t['deadline']}</th><th style='{TH}'>{t['buyer']}</th>"
            f"<th style='{TH}'>{t['proc']}</th><th style='{TH}'>{t['value']}</th></tr>{''.join(rows)}</table>")


def table_fail(items, t, lang, contact=False):
    rows = []
    for x in items:
        why = ", ".join(t.get(r.replace("-", "_"), r) for r in (x.get("reasons") or []))
        lots = quels_lots(x)
        rows.append(f"<tr><td style='{TD};white-space:nowrap'>{fdate(x.get('published'), lang)}</td><td style='{TD}'>{buyer_cell(x, contact)}</td>"
                    f"<td style='{TD}'><a href='{esc(notice_url(x.get('url'), lang))}' style='color:#2a2e78'>{esc((x.get('title') or '')[:180])}</a>"
                    + (f"<div style='font-size:13px;color:#8a5f12'>{esc(lots)}</div>" if lots else "") + "</td>"
                    f"<td style='{TD}'>{esc(why)}</td></tr>")
    return (f"<table style='border-collapse:collapse;width:100%'><tr><th style='{TH}'>{t['published']}</th><th style='{TH}'>{t['buyer']}</th>"
            f"<th style='{TH}'>{t['proc']}</th><th style='{TH}'>{t['why']}</th></tr>{''.join(rows)}</table>")


def csv_attachment(rel, fail):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["type", "country", "deadline", "published", "buyer", "title", "cpv", "sector", "estimated_value", "currency",
                "match", "reasons", "url", "department", "buyer_contact"])
    for x in rel:
        w.writerow(["relaunch", x["country"], x.get("deadline"), x.get("published"), x.get("buyer"), x.get("title"), x.get("cpv"),
                    x.get("sector"), x.get("value"), x.get("currency"), x.get("confidence"), "", x.get("url"),
                    x.get("department"), x.get("contact")])
    for x in fail:
        w.writerow(["failed", x["country"], "", x.get("published"), x.get("buyer"), x.get("title"), x.get("cpv"), x.get("sector"),
                    x.get("value"), x.get("currency"), "", " ".join(x.get("reasons") or []), x.get("url"), x.get("department"), x.get("contact")])
    return buf.getvalue().encode("utf-8-sig")


def compose(sub, items, seen, today):
    """Renvoie (sujet, html, texte, pièce jointe CSV ou None) pour un abonné."""
    lang = sub.get("language") if sub.get("language") in T else default_language(sub["country"])
    t = dict(T[lang], **T[lang]["first"]) if sub.get("first") else T[lang]
    tomorrow = (today + dt.timedelta(days=1)).isoformat()
    # un appel qui se clôt aujourd'hui n'est plus utile : on garde les dates limites à partir de demain
    mine = [x for x in items if matches(x, sub) and (x["kind"] != "relaunch" or (x.get("deadline") or "9999") >= tomorrow)]
    new = mine if sub.get("first") else [x for x in mine if is_new(x, seen, today)]
    rel = sorted([x for x in new if x["kind"] == "relaunch"], key=lambda x: x.get("deadline") or "9999")
    fail = sorted([x for x in new if x["kind"] == "failed"], key=lambda x: x.get("published") or "", reverse=True)
    soon_limit = (today + dt.timedelta(days=14)).isoformat()
    soon = sorted([x for x in mine if x["kind"] == "relaunch" and x not in rel and today.isoformat() <= (x.get("deadline") or "") <= soon_limit],
                  key=lambda x: x.get("deadline"))[:10]
    where = where_label(sub, lang)
    pro = sub.get("plan") == "pro"
    subject = (accord(t["subj"].format(n=len(rel), m=len(fail), where="{where}"), lang) if (rel or fail) else t["subj_none"]).replace("{where}", where)
    parts = [f"<p style='font-size:15px'>{esc(t['hello'].format(where=where))}</p>"]
    if not rel and not fail:
        parts.append(f"<p style='color:#55566e'>{t['none']}</p>")
    shown_rel = rel if pro else rel[:CFG["free_top"]]
    shown_fail = fail[:150] if pro else fail[:CFG["free_fail"]]
    if shown_rel:
        parts.append(f"<h3 style='font-size:16px;margin:22px 0 8px'>{t['rel']} ({len(rel)})</h3>" + table_rel(shown_rel, t, lang, pro))
    if shown_fail:
        parts.append(f"<h3 style='font-size:16px;margin:22px 0 8px'>{t['fail']} ({len(fail)})</h3>" + table_fail(shown_fail, t, lang, pro))
    if pro and soon:
        parts.append(f"<h3 style='font-size:16px;margin:22px 0 8px'>{t['soon']}</h3>" + table_rel(soon, t, lang, True))
    more = ""
    if not pro:
        k, m = len(rel) - len(shown_rel), len(fail) - len(shown_fail)
        more = accord((t["free_more"] if k and m else RESTE[lang][0] if k else RESTE[lang][1] if m else "").format(k=k, m=m), lang)
        if rel or fail:
            parts.append(f"<p style='color:#55566e'>{esc(more)} <a href='{esc(page_du_site(sub))}' style='color:#2a2e78'>{esc(SUR_LE_SITE[lang].rstrip(' :'))}</a></p>")
        link = checkout_link("pro", sub)
        if link:
            parts.append(f"<p><a href='{esc(link)}' style='display:inline-block;background:#c98f2c;color:#16173a;padding:9px 16px;"
                         f"border-radius:999px;text-decoration:none;font-weight:600'>{esc(t['upgrade'])}</a></p>")
    parts.append(f"<p style='font-size:13px;color:#55566e;margin-top:22px'>{esc(t['tip'])}</p>")
    if pro and (rel or fail):
        parts.append(f"<p style='font-size:13px;color:#55566e'>{esc(t['csv'])}</p>")
    parts.append(f"<p style='font-size:13px;color:#55566e'>{esc(t['daily'])} <a href='{CFG['apify_actor']}'>Apify</a></p>")
    foot = (f"<hr style='border:0;border-top:1px solid #e4e2da;margin:24px 0 10px'><p style='font-size:12px;color:#8a8aa0'>"
            f"{esc(t['why_get'])} <a href='{CFG['portal_url']}'>{esc(t['manage'])}</a>.<br>{esc(t['sources'])}<br>"
            f"Jovian Labs · <a href='{CFG['site']}/tenders/'>{CFG['site'].replace('https://', '')}</a></p>")
    body = (f"<div style='font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#16173a;max-width:760px;margin:0 auto'>"
            f"<p style='font-weight:700;font-size:16px;margin:0 0 12px'>Jovian Labs · Second chance</p>{''.join(parts)}{foot}</div>")
    lines = [t["hello"].format(where=where)]
    for titre, liste, jour in ((t["rel"], shown_rel, "deadline"), (t["fail"], shown_fail, "published")):
        if liste:
            lines += ["", titre]
        for x in liste:
            lots = quels_lots(x) if jour == "published" else ""
            lines.append(f"- {fdate(x.get(jour), lang)} · {x.get('buyer')} · {(x.get('title') or '')[:120]}{f' ({lots})' if lots else ''} · {notice_url(x.get('url'), lang)}")
    if not rel and not fail:
        lines += ["", t["none"]]
    if not pro and (rel or fail):
        lines += ["", f"{more} {SUR_LE_SITE[lang]} {page_du_site(sub)}".strip()]
    lines += ["", t["why_get"], f"{t['manage']}: {CFG['portal_url']}", t["sources"]]
    att = csv_attachment(rel, fail) if (pro and (rel or fail)) else None
    return subject, body, "\n".join(lines), att, len(rel), len(fail)


def page_du_site(sub):
    """Page publique qui montre les mêmes marchés, filtrée comme l'abonnement quand c'est possible."""
    slug, sec, q = COUNTRIES[sub["country"]][1], sub.get("sector") or "all", {}
    chemin = f"/{LOCAL[sub['country']]}/tenders/{slug}/" if sub["country"] in LOCAL else f"/tenders/{slug}/"
    if sec != "all":
        if sub["country"] == "FRA" and any(s[0] == sec for s in SECTORS):  # une page par secteur, en France seulement
            chemin += f"{sec}/"
        else:
            q["s"] = sec
    mots = (sub.get("keywords") or "").strip()
    if mots and "," not in mots:  # le filtre de la page cherche tous les mots ; une virgule voudrait dire « ou »
        q["q"] = mots
    return CFG["site"] + chemin + ("?" + urllib.parse.urlencode(q) if q else "")


def checkout_link(plan, sub):
    base = CFG["checkout_links"].get(plan)
    if not base:
        return None
    f = CFG["custom_fields"]
    q = {f"custom_field_data.{f['country']}": sub["country"], f"custom_field_data.{f['sector']}": sub.get("sector") or "all",
         "customer_email": sub.get("email", "")}
    if sub.get("keywords"):
        q[f"custom_field_data.{f['keywords']}"] = sub["keywords"]
    if sub.get("language"):
        q[f"custom_field_data.{f['language']}"] = sub["language"]
    return base + ("&" if "?" in base else "?") + urllib.parse.urlencode(q)


# --------------------------------------------------------------------------- abonnés (Polar) et envoi (Resend)
def polar_subscribers(token):
    plan_of = {v: k for k, v in CFG["products"].items() if v}
    f = CFG["custom_fields"]
    subs, page = [], 1
    while True:
        url = f"https://api.polar.sh/v1/subscriptions/?status=active&limit=100&page={page}"
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Accept": "application/json", "User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
        for s in d.get("items", []):
            pid = (s.get("product") or {}).get("id") or s.get("product_id")
            if pid not in plan_of:
                continue
            cf = s.get("custom_field_data") or {}
            email = (s.get("customer") or {}).get("email")
            country = (cf.get(f["country"]) or "").upper()
            if not email or country not in COUNTRIES:
                continue
            subs.append(dict(id=s["id"], email=email, plan=plan_of[pid], country=country, sector=cf.get(f["sector"]) or "all",
                             keywords=cf.get(f["keywords"]) or "", language=cf.get(f["language"]) or "",
                             since=s.get("started_at") or s.get("created_at") or ""))
        if page >= (d.get("pagination") or {}).get("max_page", 1):
            break
        page += 1
    return subs


def tournee(subs, items, etat, seen, maintenant, envoyer):
    """Sert tous les abonnés une fois par semaine. Le robot passe plusieurs fois, parce que GitHub démarre en retard ou saute des passages :
    la semaine déjà servie, seuls les abonnés inscrits depuis la dernière lecture reçoivent leur premier e-mail.
    Met à jour etat et seen ; renvoie le nombre d'échecs (journal public : ni adresse, ni nombre d'abonnés)."""
    depart = heure_d_envoi(maintenant)
    jour = (depart or maintenant).astimezone(PARIS).date()
    lundi = (jour - dt.timedelta(days=jour.weekday())).isoformat()
    faite, lus, envoyes, rates = etat.get("lundi") == lundi, etat.get("abonnes_lus"), 0, 0
    for sub in subs:
        sub = dict(sub, first=sub["since"][:19] > lus if lus else is_first(sub["since"], jour))
        if faite and not sub["first"]:
            continue
        try:
            if envoyes >= CFG["daily_send_cap"]:
                raise RuntimeError("plafond du jour atteint")
            sujet, corps, texte, piece, _, _ = compose(sub, items, seen, jour)
            envoyer(sub, sujet, corps, texte, piece, depart, lundi)
            envoyes += 1
        except Exception as e:  # noqa: BLE001
            rates += 1
            print(f"envoi en échec : {type(e).__name__} {getattr(e, 'code', '')}")
    if not faite:  # ce qui paraît entre deux passages de la même semaine reste une nouveauté pour la suivante
        for x in items:
            seen.setdefault(x["key"], jour.isoformat())
    etat.update(lundi=lundi, abonnes_lus=maintenant.astimezone(UTC).isoformat()[:19])
    return rates


def resend_send(key, to, subject, html_body, text, att, depart=None, cle=None):
    """Envoi par Resend, tout de suite ou à l'heure « depart ». Deux demandes de même « cle » à moins de 24 h d'écart ne font qu'un e-mail."""
    payload = {"from": CFG["from"], "to": [to], "reply_to": CFG["reply_to"], "subject": subject, "html": html_body, "text": text,
               "headers": {"List-Unsubscribe": f"<{CFG['portal_url']}>"}}
    if att:
        payload["attachments"] = [{"filename": "second-chance.csv", "content": base64.b64encode(att).decode()}]
    if depart:
        payload["scheduled_at"] = depart.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    entetes = {"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": UA}
    if cle:
        entetes["Idempotency-Key"] = cle
    for essai in (1, 2, 3):
        req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(payload).encode(), method="POST", headers=entetes)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r).get("id")
        except Exception as e:  # noqa: BLE001
            refus = isinstance(e, urllib.error.HTTPError) and e.code < 500 and e.code != 429
            if refus or not cle or essai == 3:
                raise
            time.sleep(5 * essai)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", metavar="COUNTRY", help="écrire un aperçu HTML sans rien envoyer")
    ap.add_argument("--test-to", help="envoyer un seul e-mail de test à cette adresse")
    ap.add_argument("--country", default="FRA")
    ap.add_argument("--sector", default="all")
    ap.add_argument("--keywords", default="")
    ap.add_argument("--lang", default="")
    ap.add_argument("--plan", default="pro", choices=["free", "pro"])
    a = ap.parse_args()
    today = dt.date.today()
    seen = load_seen()
    items = load_items(list(COUNTRIES))
    if a.preview or a.test_to:
        sub = dict(email=a.test_to or "preview@example.com", plan=a.plan, country=(a.preview or a.country).upper(), sector=a.sector,
                   keywords=a.keywords, language=a.lang)
        subject, body, text, att, n, m = compose(sub, items, seen, today)
        if a.preview:
            out = HERE / "preview"  # sans les adresses des acheteurs (cherchées seulement pour un envoi réel)
            out.mkdir(exist_ok=True)
            p = out / f"{sub['country']}_{sub['sector']}_{sub['plan']}.html"
            p.write_text(f"<!doctype html><meta charset='utf-8'><title>{esc(subject)}</title>{body}", encoding="utf-8")
            print(f"{subject}\n-> {p} ({n} relaunched, {m} failed, CSV {'yes' if att else 'no'})")
            return
        key = os.environ.get("RESEND_API_KEY")
        if not key:
            raise SystemExit("RESEND_API_KEY missing")
        # programmé dans deux minutes : le test passe par le même chemin que la tournée du dimanche
        print("sent", resend_send(key, a.test_to, "[TEST] " + subject, body, text, att, dt.datetime.now(UTC) + dt.timedelta(minutes=2)))
        return
    key, token = os.environ.get("RESEND_API_KEY"), os.environ.get("POLAR_TOKEN")
    if not key or not token:
        print("RESEND_API_KEY or POLAR_TOKEN missing: nothing sent.")
        return
    subs, etat = polar_subscribers(token), load_envoi()
    pros = [s for s in subs if s["plan"] == "pro"]
    if pros:
        add_contacts([x for x in items if any(matches(x, s) for s in pros)], ted=ted.contacts, boamp=boamp.contacts)

    def envoyer(sub, sujet, corps, texte, piece, depart, lundi):
        resend_send(key, sub["email"], sujet, corps, texte, piece, depart, f"alerte-{lundi}-{sub['id']}")
        time.sleep(0.6)
    rates = tournee(subs, items, etat, seen, dt.datetime.now(UTC), envoyer)
    save_seen(seen, today)
    save_envoi(etat)
    if rates:
        raise SystemExit("Au moins un envoi en échec.")
    print("Terminé.")


if __name__ == "__main__":
    main()
