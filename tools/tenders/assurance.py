"""Page « Assurance des collectivités : les lots restés sans offre » (/fr/assurance-collectivites/), refaite chaque lundi par build.py.

Source : avis BOAMP de la rubrique Assurance (données ouvertes DILA). Un lot compte quand l'avis indique « aucune offre » ou zéro offre.
Rien avant le 1er mai 2026 : la plateforme AWS inscrivait jusque-là zéro par défaut pour tout lot non attribué (contrôle du 24/12/2026).
"""
import datetime as dt
import html
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tenderslib import boamp  # noqa: E402
from tenderslib.contacts import code_departement, lieu  # noqa: E402
from tenderslib.eforms import as_list, find_all, text  # noqa: E402
sys.path.insert(0, str(HERE.parent / "site"))
from chrome import footer as site_footer, header as site_header  # noqa: E402

SITE = "https://jovianlabsstudio.com"
CHEMIN = "fr/assurance-collectivites/"
DEBUT = dt.date(2026, 5, 1)
RUBRIQUE = 'descripteur_code="20"'
# Tous métiers confondus, même règle de comptage, 1er mai au 24 décembre 2026 : 1 583 lots sans offre sur 45 533.
TOUS_METIERS = ("3,5\u00a0%", "1\u00a0583 sur 45\u00a0533, du 1er mai au 24 décembre 2026")
FAMILLES = [("Construction", r"dommages?[ -]+ouvrages?|construction|chantier|decennale"),
            ("Expositions", r"exposition|oeuvres? d.art|musee"),
            ("Cyber", r"cyber|numerique|systeme d.information|^(?!.*\bbiens\b).*informatique"),
            ("Dommages aux biens", r"dommages?|multirisque|incendie|\bbiens\b|patrimoine"),
            ("Véhicules", r"flotte|vehicule|automobile|\bauto\b|parc auto|navigation|bateau|maritime|navire"),
            ("Protection juridique", r"protection (juridique|fonctionnelle)"),
            ("Responsabilité civile", r"responsabilite|\brc\b"),
            ("Risques statutaires", r"statutaire|du personnel"),
            ("Santé, prévoyance", r"sante|mutuelle|prevoyance|protection sociale|frais medicaux|deces")]


def plain(s):
    s = unicodedata.normalize("NFD", html.unescape(s or "").lower().replace("’", "'"))
    return "".join(c for c in s if not unicodedata.combining(c))


def famille(titre):
    t = plain(titre)
    return next((nom for nom, rx in FAMILLES if re.search(rx, t)), "Autres")


def famille_presente(titre, nom):
    return any(re.search(rx, plain(titre)) for f, rx in FAMILLES if f == nom)


def lots(avis):
    """Résultat de chaque lot d'un avis d'attribution : titre, type d'assurance, resté sans aucune offre ou non, nombre d'offres s'il est attribué."""
    try:
        d = json.loads(avis["donnees"]) if isinstance(avis["donnees"], str) else (avis["donnees"] or {})
    except ValueError:
        return []
    titres = {}
    for groupe in find_all(d, "cac:ProcurementProjectLot"):
        for x in as_list(groupe):
            titres[text(x.get("cbc:ID"))] = text((x.get("cac:ProcurementProject") or {}).get("cbc:Name"))
    out = []
    for groupe in find_all(d, "efac:LotResult"):
        for r in as_list(groupe):
            ref = as_list(r.get("efac:TenderLot"))
            titre = titres.get(text(ref[0].get("cbc:ID"))) if ref else None
            motif = next((text(m.get("efbc:DecisionReasonCode")) for m in as_list(r.get("efac:DecisionReason"))), None)
            offres = next((text(s.get("efbc:StatisticsNumeric")) for s in as_list(r.get("efac:ReceivedSubmissionsStatistics"))
                           if text(s.get("efbc:StatisticsCode")) == "tenders"), None)
            statut = text(r.get("cbc:TenderResultCode"))
            n = int(offres) if statut == "selec-w" and re.fullmatch(r"\d+", offres or "") and int(offres) else None
            zero = statut == "clos-nw" and (motif == "no-rece" or (motif in (None, "other") and offres == "0"))
            titre = html.unescape(titre or avis.get("objet") or "")
            out.append(dict(titre=titre, famille=famille(titre), zero=zero, offres=n))
    return out


def _cle(nom):
    return re.sub(r"[^a-z0-9]+", " ", plain(nom)).strip()


def nom_acheteur(avis):
    """Nom de la collectivité et département ; un simple nom de service (« Service marchés publics ») est remplacé par celui de l'avis."""
    nom = html.unescape(avis["nomacheteur"] or "")
    if re.match(r"(service|direction|pole|cellule)\b.*(marche|achat|commande)", plain(nom)):
        try:
            orgs = [c for g in find_all(json.loads(avis["donnees"]), "efac:Company") for c in as_list(g)]
            noms = [text(n.get("cbc:Name")) or "" for c in orgs for n in as_list(c.get("cac:PartyName"))]
            nom = next((n for n in noms if n and "tribunal" not in n.lower()), nom)
        except (ValueError, TypeError, KeyError):
            pass
    d = code_departement((avis.get("code_departement") or [None])[0])
    return nom if not d or nom.rstrip().endswith(f"({d})") else f"{nom} ({d})"


def suite(avis, appels, today, familles=()):
    """Dernier appel du même acheteur publié après l'appel d'origine : encore ouvert, déjà clos, ou None si aucun n'est visible.
    Un appel dont l'objet vise une autre assurance que les lots restés sans offre (familles) ne compte pas."""
    du_meme = [a for a in appels if _cle(a["nomacheteur"]) == _cle(avis["nomacheteur"])]
    origine = [a["dateparution"] for a in du_meme if a["idweb"] in (avis.get("annonce_lie") or [])]
    if not origine:
        return None
    apres = [a for a in du_meme if a["dateparution"] > max(origine) and a["idweb"] not in avis["annonce_lie"]
             and (not familles or famille(a.get("objet")) in {"Autres", *familles} or any(famille_presente(a.get("objet"), f) for f in familles))]
    if not apres:
        return None
    a = max(apres, key=lambda x: ((x.get("datelimitereponse") or "")[:10], x["dateparution"]))
    limite = (a.get("datelimitereponse") or "")[:10]
    return dict(etat="ouvert" if limite >= today.isoformat() else "clos", idweb=a["idweb"], limite=limite, publie=a["dateparution"], url=a["url_avis"])


# --------------------------------------------------------------------------- page
def esc(x):
    return html.escape(html.unescape(str(x if x is not None else "")), quote=True)


def fr(d):
    return dt.date.fromisoformat(d[:10]).strftime("%d/%m/%Y")


def en_lettres(d):
    mois = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()[d.month - 1]
    return f"{'1er' if d.day == 1 else d.day} {mois} {d.year}"


def typo(h):
    """Espaces insécables du français, sur le texte de la page seulement."""
    for a, b in ((" %", "\u00a0%"), ("« ", "«\u00a0"), (" »", "\u00a0»"), (" :", "\u00a0:"), (" ?", "\u00a0?"), (" ;", "\u00a0;")):
        h = h.replace(a, b)
    return h


def pct(a, b):
    return f"{100 * a / b:.1f}".replace(".", ",") + "\u00a0%" if b else "–"


def nb(n):
    return f"{n:,}".replace(",", "\u00a0")


STYLE = """<style>.barres{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 18px}
.barres .r{display:grid;grid-template-columns:190px 1fr 130px;gap:4px 14px;align-items:center;padding:5px 0}.barres .b{display:block;height:14px;min-width:2px;background:var(--accent);border-radius:0 4px 4px 0}
.barres .v{white-space:nowrap;font-variant-numeric:tabular-nums}.barres .v small{color:var(--ink2);margin-left:6px}
@media (max-width:620px){.barres .r{grid-template-columns:1fr auto;grid-template-areas:"n v" "p p";padding:8px 0}.barres .n{grid-area:n}.barres .v{grid-area:v}.barres .p{grid-area:p}}
.suite{white-space:nowrap}</style>"""


def ecrire(out, attributions, appels, today):
    lignes, par, total, zeros, attribues, seuls = [], defaultdict(lambda: [0, 0]), 0, 0, 0, 0
    for a in attributions:
        L = lots(a)
        for x in L:
            par[x["famille"]][0] += 1
            par[x["famille"]][1] += x["zero"]
            attribues += x["offres"] is not None
            seuls += x["offres"] == 1
        total += len(L)
        vides = [x["titre"] for x in L if x["zero"]]
        zeros += len(vides)
        if vides:
            lignes.append((a, vides, suite(a, appels, today, {x["famille"] for x in L if x["zero"]})))
    lignes.sort(key=lambda x: (x[0]["dateparution"], x[0]["idweb"]), reverse=True)
    acheteurs = len({_cle(a["nomacheteur"]) for a, _, _ in lignes})
    biens = par["Dommages aux biens"]
    barres = sorted(((n, z, f) for f, (n, z) in par.items() if f != "Autres" and n >= 20), key=lambda x: -x[1] / x[0])
    maxi = max((z / n for n, z, _ in barres), default=0) or 1
    graphe = "".join(f"<div class='r'><div class='n'>{esc(f)}</div><div class='p'>{f"<span class='b' style='width:{100 * (z / n) / maxi:.1f}%'></span>" if z else ""}</div>"
                     f"<div class='v'><b>{pct(z, n)}</b><small>{z} sur {n}</small></div></div>" for n, z, f in barres)
    corps = []
    for a, vides, s in lignes:
        nom = nom_acheteur(a)
        if s and s["etat"] == "ouvert":
            etat = f"<a class='tag hot' href='{esc(s['url'])}' rel='nofollow noopener' target='_blank'>appel ouvert, réponse avant le {fr(s['limite'])}</a>"
        elif s:
            etat = f"<a href='{esc(s['url'])}' rel='nofollow noopener' target='_blank'>nouvel appel le {fr(s['publie'])}</a>"
        else:
            etat = "<span class='small'>pas de nouvel appel vu</span>"
        ou = lieu(code_departement((a.get("code_departement") or [None])[0]))
        corps.append(f"<tr{f' data-l={chr(39)}{esc(ou)}{chr(39)}' if ou else ''}><td class='num'>{fr(a['dateparution'])}</td>"
                     f"<td><a href='{esc(a['url_avis'])}' rel='nofollow noopener' target='_blank'>{esc(nom)}</a></td>"
                     f"<td>{'<br>'.join(esc(v[:110]) for v in vides[:6])}{f'<br>+{len(vides) - 6} lots' if len(vides) > 6 else ''}</td><td class='suite'>{etat}</td></tr>")
    titre = "Assurance des collectivités : les lots restés sans offre, commune par commune"
    desc = (f"{zeros} lots d'assurance sans aucune offre sur {nb(total)} depuis mai 2026 : {acheteurs} communes, intercommunalités et établissements publics, "
            "avec l'avis officiel et la suite donnée. Mis à jour chaque lundi.")
    filtre = dict(ph="Commune, type d'assurance, département ou région", all="Tous", zero="", n="{n} sur {t}", mail="Recevoir les prochains par e-mail, chaque lundi",
                  empty="Aucun résultat.", none="Rien ne correspond pour l'instant. L'e-mail du lundi vous préviendra.", c="FRA", path="/fr/alertes/", s="assurance-finance")
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": "Assurance des collectivités : lots restés sans offre", "description": desc, "url": f"{SITE}/{CHEMIN}",
          "license": "https://www.etalab.gouv.fr/licence-ouverte-open-licence/", "creator": {"@type": "Organization", "name": "Jovian Labs", "url": SITE},
          "isBasedOn": "https://www.boamp.fr/", "temporalCoverage": f"{DEBUT}/{today}", "spatialCoverage": "France", "dateModified": today.isoformat(), "inLanguage": "fr"}
    page = (f"<!doctype html><html lang='fr'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{esc(titre)}</title>"
            f"<meta name='description' content='{esc(desc)}'><link rel='canonical' href='{SITE}/{CHEMIN}'><link rel='icon' href='/assets/favicon.png'>"
            f"<link rel='stylesheet' href='/assets/style.css'><meta property='og:title' content='{esc(titre)}'><meta property='og:description' content='{esc(desc)}'>"
            f"<meta property='og:image' content='{SITE}/assets/img/home-alerts.jpg'>{STYLE}<script type='application/ld+json'>{json.dumps(ld, ensure_ascii=False)}</script></head><body>"
            + site_header("fr", "tenders", None) + "<main>" + typo("<h1>Assurance des collectivités : les lots restés sans offre</h1>"
            f"<p class='lede'>Depuis le {en_lettres(DEBUT)}, {acheteurs} communes, intercommunalités et établissements publics ont lancé un marché d'assurance et n'ont reçu "
            "aucune offre sur au moins un lot. Voici la liste, tirée des avis officiels et mise à jour chaque lundi.</p>"
            f"<div class='kpis'><div class='kpi'><b>{zeros} lot{'s' if zeros > 1 else ''} sur {nb(total)}</b><span>sans aucune offre, soit {pct(zeros, total)}</span></div>"
            f"<div class='kpi'><b>{acheteurs}</b><span>acheteurs publics concernés</span></div>"
            f"<div class='kpi'><b>{pct(biens[1], biens[0])}</b><span>des lots « dommages aux biens » sans aucune offre</span></div>"
            f"<div class='kpi'><b>{pct(seuls, attribues)}</b><span>des lots attribués n'ont reçu qu'une seule offre ({nb(seuls)} sur {nb(attribues)})</span></div></div>"
            f"<p class='small'>Mise à jour le {en_lettres(today)}. Tous métiers confondus, {TOUS_METIERS[0]} des lots n'ont reçu aucune offre ({TOUS_METIERS[1]}).</p>"
            f"<h2>Part des lots sans aucune offre, par type d'assurance</h2><div class='barres'>{graphe}</div>"
            f"<h2>La liste, du plus récent au plus ancien</h2><div id='tf' class='tf' data-t='{esc(json.dumps(filtre, ensure_ascii=False))}'></div>"
            f"<div class='card'><table><thead><tr><th>Avis publié</th><th>Acheteur</th><th>Lots sans offre</th><th>Suite</th></tr></thead><tbody>{''.join(corps)}</tbody></table></div>"
            "<div class='cta'><b>Assureurs, courtiers, conseils : recevez les nouveaux chaque lundi</b><p class='small'>Un e-mail par semaine avec les marchés d'assurance "
            "relancés et ceux restés sans offre, filtrés par département ou par région. Gratuit, ou Pro pour tout recevoir avec l'adresse de l'acheteur.</p>"
            "<p><a class='btn pro' href='/fr/alertes/?c=FRA&amp;s=assurance-finance'>Recevoir les alertes assurance</a>"
            "<a class='btn ghost' href='/tenders/france/assurance-finance/'>Voir tous les marchés d'assurance relancés</a></p></div>"
            "<h2>Que peut faire la collectivité ?</h2><p>Quand un appel d'offres n'a reçu aucune offre, elle peut relancer, ou, sous conditions, passer le marché sans nouvelle publicité "
            "ni mise en concurrence (article R2122-2 du code de la commande publique), si elle ne change pas l'essentiel des conditions de départ. Un assureur ou un courtier peut donc "
            "se signaler directement. Ceci n'est pas un avis juridique.</p>"
            "<h2>Comment c'est compté</h2><p>Source : avis d'attribution publiés au BOAMP dans la rubrique Assurance (DILA, Licence Ouverte). Un lot est compté quand l'avis indique "
            "« aucune offre reçue » ou un nombre d'offres égal à zéro. Un lot clos après des offres rejetées n'est pas compté.</p>"
            "<p>Les petits marchés, qui ne donnent pas toujours lieu à un avis d'attribution détaillé, n'y figurent pas. Les mois d'avant mai 2026 sont écartés : une plateforme de publication "
            "inscrivait alors zéro par défaut. Un lot a pu être attribué de gré à gré depuis l'avis : vérifiez toujours auprès de l'acheteur. Une erreur sur votre collectivité ? "
            "Écrivez à <a href='mailto:contact@jovianlabsstudio.com'>contact@jovianlabsstudio.com</a>.</p>"
            "") + "<script defer src='/assets/tender-filter.js'></script></main>"
            + site_footer("fr", "Source : BOAMP (DILA, Licence Ouverte 2.0). Vérifiez toujours l'avis officiel avant d'agir.") + "</body></html>")
    p = Path(out) / CHEMIN / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(page, encoding="utf-8")
    return dict(url=f"{SITE}/{CHEMIN}", lots=total, zeros=zeros, acheteurs=acheteurs)


def _tout(where, select):
    out, debut = [], 0
    while True:
        d = boamp._get({"where": where, "select": select, "limit": 100, "offset": debut, "order_by": "idweb"})
        out += d.get("results") or []
        debut += 100
        if debut >= (d.get("total_count") or 0) or debut > 9900:
            return out


def publier(out, today):
    champs = "idweb,dateparution,nomacheteur,objet,code_departement,annonce_lie,url_avis"
    attributions = _tout(f'{RUBRIQUE} and nature="ATTRIBUTION" and famille="JOUE" and dateparution>="{DEBUT}"', champs + ",donnees")
    appels = _tout(f'{RUBRIQUE} and nature="APPEL_OFFRE" and dateparution>="{DEBUT - dt.timedelta(days=60)}"', champs + ",datelimitereponse")
    return ecrire(out, attributions, appels, today)


if __name__ == "__main__":
    print(publier(HERE.parents[1], dt.date.today()))
