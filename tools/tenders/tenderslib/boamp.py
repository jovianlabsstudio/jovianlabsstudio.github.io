"""BOAMP (France, open data DILA via Opendatasoft) : appels d'offres ouverts qui relancent une procédure
infructueuse ou déclarée sans suite."""
import datetime as dt
import html
import json
import re
import time
import urllib.parse
import urllib.request

from .contacts import adresse_service, code_departement
from .eforms import as_list, find_all, text

API = "https://boamp-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/boamp/records"
UA = "jovianlabs-failed-tenders/1.0"
TERMS = ['search("infructueux")', 'search("infructueuse")', 'search("infructuosité")', 'search("infructueuses")', 'search(objet, "relance")',
         'search("aucune offre n\'a été")', 'search("absence d\'offre")', 'search("insuffisance de concurrence")']


def _get(params, retries=5):
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if attempt == retries - 1:
                raise RuntimeError(f"BOAMP API error: {e}") from e
            time.sleep(3 * (attempt + 1))


# « Infructuosité » figure dans les voies de recours de milliers d'avis : seule une phrase qui dit que CETTE consultation en suit une
# autre, restée sans résultat, prouve une relance (contrôle du 24/12/2026 : 53 des 104 avis trouvés par le mot seul étaient hors sujet).
_ECHEC = re.compile(r"infructu|aucune (?:offre|candidature)|absence (?:d['’ ]offre|de candidature)|insuffisance de concurrence", re.I)
_FORMULE = re.compile(r"recours|exc[èe]s de pouvoir|r[ée]f[ée]r[ée] (?:pr|con)|contentieux|contest|hypoth[èe]se|susceptible|notification de|dans un d[ée]lai|"
                      r"\bsi (?:la|cette|aucune|une?|le|les)\b|en cas (?:de|d['’])|seule la|ne r[ée]sult|\bpou(?:rra|rront|rrait)|peut [êe]tre|se r[ée]serve|sera(?:it|ient)? (?:d[ée]clar|infructu)|"
                      r"dans le cas o[ùu]|risque [^.]{0,60}(?:infructu|concurrence)|verra(?:it)? son offre", re.I)
_LIEN = re.compile(r"relanc|fai(?:t|sant) suite|suite [àa]|[àa] la suite|pr[ée]c[ée]dente? (?:consultation|proc[ée]dure|march[ée])|"
                   r"(?:a|ont|ayant|[ée]tai(?:t|ent)|s['’][ée]tant).{0,60}infructu|d[ée]clar[ée]e?s?.{0,70}(?:infructu|aucune|absence|insuffisance)|"
                   r"infructueu(?:x|se)s? (?:suite|lors)|proc[ée]dure infructueuse|caract[èe]re infructueux", re.I)
_TITRE = re.compile(r"\brelanc", re.I)
_AUTRE_RELANCE = re.compile(r"(?:plan|contrat|france|fonds|politique|dispositif)s?(?: de| d['’])? relance|relance (?:[ée]conomique|de l['’][ée]conomie)", re.I)
_DEMENTI = re.compile(r"ne r[ée]sult(?:e|ant) pas de l['’]infructuosit[ée]|autres? (?:motifs? )?que (?:celles? li[ée]es? [àa] )?l['’]infructuosit[ée]", re.I)


def _textes(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _textes(v)
    elif isinstance(o, list):
        for v in o:
            yield from _textes(v)
    elif isinstance(o, str) and " " in o:
        yield o


def _phrases(t):
    t = html.unescape(html.unescape(t)).replace("\xa0", " ").replace("\xad", "")  # certains acheteurs encodent deux fois
    t = re.sub(r"\n\s*(?=[-•*–]|\d+[/).-])", " ¶ ", t)      # nouvelle puce ou nouveau point numéroté
    t = re.sub(r"\s+", " ", re.sub(r"(?<=[.;:!?])\s*\n", " ¶ ", t))
    # un point suivi d'une majuscule finit la phrase, sauf après une abréviation (« R. 2185-1 », « n°. », « art. »)
    return [x.strip(" -•*–") for x in re.split(r" ¶ |(?<![ (.][A-Za-z])(?<!\bart)(?<!\barticles)[.;!?]\s+(?=[A-ZÀÉÈÊÎÔ«\"•-])", t) if x.strip()]


def _extrait(phrase, maxi=240):
    """Phrase citée : sans adresse de courriel, raccourcie autour du motif si elle est longue."""
    ph = re.sub(r"\s*(?:aupr[èe]s de |[àa] |: ?)?\S+@\S+", "", phrase).strip()
    if len(ph) > maxi:
        m = _ECHEC.search(ph)
        a = max(0, min(m.start() - maxi * 2 // 3, len(ph) - maxi))
        coupe = ph[a:a + maxi]
        ph = ("… " + coupe.split(" ", 1)[-1] if a else coupe)
        ph = ph if a + maxi >= len(phrase) else ph.rsplit(" ", 1)[0] + " …"
    return ph if ph[-1] in ".!?…»)" else ph + "."


def preuve_relance(objet, donnees):
    """La phrase de l'avis qui dit que la consultation relance une procédure sans résultat, sinon None."""
    objet = re.sub(r"\s+", " ", html.unescape(html.unescape(objet or "")).replace("\xad", "")).strip()
    try:
        d = json.loads(donnees) if isinstance(donnees, str) else (donnees or {})
    except ValueError:
        d = {}
    textes = [objet] + list(dict.fromkeys(_textes(d)))
    if any(_DEMENTI.search(t) for t in textes):
        return None
    for t in textes:
        if _ECHEC.search(t):
            for ph in _phrases(t):
                if _ECHEC.search(ph) and _LIEN.search(ph) and not _FORMULE.search(ph):
                    return _extrait(ph) if ph != objet else objet
    return objet if _TITRE.search(objet) and not _AUTRE_RELANCE.search(objet) else None


def _cpv(donnees):
    try:
        d = json.loads(donnees) if isinstance(donnees, str) else (donnees or {})
    except ValueError:
        return None
    if "EFORMS" in d:
        for node in find_all(d, "cac:MainCommodityClassification"):
            for x in node if isinstance(node, list) else [node]:
                c = text(x.get("cbc:ItemClassificationCode")) if isinstance(x, dict) else None
                if c:
                    return c
        return None
    c = find_all(d, "classPrincipale")
    return text(c[0]) if c else None


def contact(donnees):
    """Adresse de service de l'acheteur publiée dans l'avis (jamais celle du tribunal ni celle d'une personne)."""
    try:
        d = json.loads(donnees) if isinstance(donnees, str) else (donnees or {})
    except ValueError:
        return None
    if "EFORMS" in d:
        for groupe in find_all(d, "efac:Organization"):
            for org in as_list(groupe):
                c = (org or {}).get("efac:Company") or {}
                nom = as_list(c.get("cac:PartyName"))
                if nom and "tribunal" in (text(nom[0].get("cbc:Name")) or "").lower():
                    continue
                for k in as_list(c.get("cac:Contact")):
                    m = adresse_service(text(k.get("cbc:ElectronicMail")))
                    if m:
                        return m
        return None
    return next(filter(None, (adresse_service(text(m)) for m in find_all(next(iter(d.values()), {}).get("organisme") or {}, "mel"))), None)


def contacts(ids, par_requete=50):
    """{identifiant BOAMP: adresse de service de l'acheteur} pour les avis qui en publient une."""
    out, ids = {}, sorted(set(ids))
    for i in range(0, len(ids), par_requete):
        lot = ", ".join(f'"{x}"' for x in ids[i:i + par_requete])
        for r in _get({"where": f"idweb in ({lot})", "limit": par_requete, "select": "idweb,donnees"}).get("results") or []:
            m = contact(r.get("donnees"))
            if m:
                out[r["idweb"]] = m
    return out


def relaunched_calls(today=None, cpv_prefixes=None, page_size=100, log=None):
    """Appels d'offres encore ouverts (date limite >= aujourd'hui) qui relancent une procédure ratée."""
    today = today or dt.date.today()
    where = (f'nature="APPEL_OFFRE" and datelimitereponse>="{today:%Y-%m-%d}" and (' + " or ".join(TERMS) + ")")
    offset = 0
    rendus = set()  # dossiers déjà rendus : un avis corrigé est republié, l'ancien garde sa date limite périmée ; le plus récent vient d'abord
    while True:
        d = _get({"where": where, "limit": page_size, "offset": offset, "order_by": "dateparution desc"})
        if log and offset == 0:
            log(f"BOAMP: {d.get('total_count')} open relaunch calls")
        res = d.get("results") or []
        for r in res:
            if (r.get("datelimitereponse") or "")[:10] > (today + dt.timedelta(days=365)).isoformat():  # coquille (année 2924) ou système ouvert plusieurs années
                continue
            dossier = r.get("contractfolderid")
            if dossier and dossier in rendus:
                continue
            preuve = preuve_relance(r.get("objet"), r.get("donnees"))
            if not preuve:  # le mot n'apparaît que dans une voie de recours ou une règle générale
                continue
            cpv = _cpv(r.get("donnees"))
            if cpv_prefixes and not (cpv and any(cpv.startswith(p) for p in cpv_prefixes)):
                continue
            title = re.sub(r"\s+", " ", html.unescape(html.unescape(r.get("objet") or "")).replace("\xad", "")).strip()
            rendus.add(dossier)
            yield dict(
                source="BOAMP",
                country="FRA",
                buyer=html.unescape(r.get("nomacheteur") or ""),
                noticeId=r.get("idweb"),
                published=r.get("dateparution"),
                deadline=(r.get("datelimitereponse") or "")[:10] or None,
                noticeTitle=title,
                procedureTitle=title,
                lotId=None,
                lotTitle=None,
                cpv=cpv,
                estimatedValue=None,
                currency=None,
                reasonCode="relaunch",
                reason="Open call relaunching an earlier procedure that ended without an award",
                relaunchInTitle=any(w in title.lower() for w in ("infructu", "relance")),
                relaunchEvidence=preuve,
                tendersReceived=None,
                relaunchPlanned=None,
                department=code_departement((r.get("code_departement") or [None])[0]),
                contact=contact(r.get("donnees")),
                contractType=(r.get("type_marche") or [None])[0],
                url=r.get("url_avis"),
            )
        offset += len(res)
        if not res or offset >= (d.get("total_count") or 0) or offset >= 9900:
            return
        time.sleep(0.2)
