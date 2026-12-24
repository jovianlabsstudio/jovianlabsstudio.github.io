"""Pages hebdomadaires « second-chance tenders » : appels relancés ouverts + lots infructueux récents.

python3 build.py [--out ../..] [--countries FRA DEU] [--days 30]
Sources : TED (API officielle, sans clé) et BOAMP (open data DILA). Aucune clé nécessaire.
"""
import argparse
import datetime as dt
import html
import itertools
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tenderslib import boamp, ted  # noqa: E402
from tenderslib.contacts import lieu  # noqa: E402
import assurance  # noqa: E402
sys.path.insert(0, str(HERE.parent / "site"))
from chrome import footer as site_footer, header as site_header, hreflang_links  # noqa: E402

SITE = "https://jovianlabsstudio.com"
ACTOR = "https://apify.com/jovianlabs/failed-public-tenders"
EMAIL = "contact@jovianlabsstudio.com"

COUNTRIES = {"FRA": ("France", "france"), "DEU": ("Germany", "germany"), "ITA": ("Italy", "italy"), "ESP": ("Spain", "spain"),
             "POL": ("Poland", "poland"), "ROU": ("Romania", "romania"), "NLD": ("Netherlands", "netherlands"),
             "BEL": ("Belgium", "belgium"), "AUT": ("Austria", "austria"), "PRT": ("Portugal", "portugal"),
             "CZE": ("Czechia", "czechia"), "SWE": ("Sweden", "sweden"), "FIN": ("Finland", "finland"),
             "DNK": ("Denmark", "denmark"), "IRL": ("Ireland", "ireland"), "GRC": ("Greece", "greece")}

SECTORS = [  # (slug FR, libellé FR, libellé EN, préfixes CPV)
    ("travaux", "Travaux et bâtiment", "Construction works", ("45",)),
    ("sante", "Santé et médical", "Medical and pharma", ("33",)),
    ("nettoyage-dechets", "Nettoyage, déchets, environnement", "Cleaning, waste, environment", ("90", "77")),
    ("maintenance", "Maintenance et réparation", "Repair and maintenance", ("50",)),
    ("vehicules-transport", "Véhicules et transport", "Vehicles and transport", ("34", "60", "63")),
    ("alimentation", "Alimentation et restauration", "Food and catering", ("15", "55")),
    ("assurance-finance", "Assurance et finance", "Insurance and finance", ("66",)),
    ("ingenierie-etudes", "Ingénierie, études, contrôles", "Engineering, studies, testing", ("71", "73")),
    ("informatique", "Informatique et logiciels", "IT and software", ("48", "72", "30", "32")),
    ("services-entreprises", "Services aux entreprises", "Business services", ("79", "98", "64")),
    ("formation", "Formation et éducation", "Training and education", ("80",)),
    ("equipements", "Équipements, mobilier, fournitures", "Equipment, furniture, supplies", ("39", "38", "42", "44", "31", "37", "18", "22", "24", "35", "43", "09", "03", "16", "19", "14")),
]


KEYWORDS = [  # repli quand l'avis n'a pas de code CPV
    ("nettoyage-dechets", r"nettoyage|propret|déchet|dechet|espaces verts|élagage|elagage|arbres|cleaning|waste"),
    ("assurance-finance", r"assurance|insurance|financ"),
    ("informatique", r"logiciel|informatique|numérique|numerique|software|licen[cs]e|serveur|cloud"),
    ("formation", r"formation|training|enseignement"),
    ("alimentation", r"repas|restauration|denrée|denree|alimentaire|pain|viennoiser|food|catering"),
    ("vehicules-transport", r"véhicule|vehicule|transport|carburant|pneumati|bus\b"),
    ("maintenance", r"maintenance|entretien|réparation|reparation|repair"),
    ("travaux", r"travaux|construction|réhabilitation|rehabilitation|bâtiment|batiment|works"),
    ("sante", r"médical|medical|pharma|médicament|medicament|santé|sante|hospital|hôpital|hopital"),
    ("ingenierie-etudes", r"étude|etude|ingénierie|ingenierie|contrôle|controle|vérification|verification|audit|maîtrise d'oeuvre"),
    ("services-entreprises", r"intérim|interim|conseil|communication|impression|affranchissement|nettoyage"),
]


# Libellés des secteurs et des pays dans les autres langues (fr et en sont dans SECTORS / COUNTRIES).
SECTOR_I18N = {
    "travaux": dict(de="Bauleistungen", es="Obras y construcción", it="Lavori e costruzioni", pl="Roboty budowlane"),
    "sante": dict(de="Medizin und Pharma", es="Sanidad y farmacia", it="Sanità e farmaceutica", pl="Medycyna i farmacja"),
    "nettoyage-dechets": dict(de="Reinigung, Abfall, Umwelt", es="Limpieza, residuos, medio ambiente", it="Pulizia, rifiuti, ambiente", pl="Sprzątanie, odpady, środowisko"),
    "maintenance": dict(de="Wartung und Reparatur", es="Mantenimiento y reparación", it="Manutenzione e riparazione", pl="Konserwacja i naprawy"),
    "vehicules-transport": dict(de="Fahrzeuge und Transport", es="Vehículos y transporte", it="Veicoli e trasporti", pl="Pojazdy i transport"),
    "alimentation": dict(de="Lebensmittel und Verpflegung", es="Alimentación y restauración", it="Alimenti e ristorazione", pl="Żywność i catering"),
    "assurance-finance": dict(de="Versicherung und Finanzen", es="Seguros y finanzas", it="Assicurazioni e finanza", pl="Ubezpieczenia i finanse"),
    "ingenierie-etudes": dict(de="Ingenieurleistungen, Studien, Prüfungen", es="Ingeniería, estudios, ensayos", it="Ingegneria, studi, collaudi", pl="Inżynieria, badania, kontrole"),
    "informatique": dict(de="IT und Software", es="Informática y software", it="Informatica e software", pl="IT i oprogramowanie"),
    "services-entreprises": dict(de="Unternehmensdienstleistungen", es="Servicios a empresas", it="Servizi alle imprese", pl="Usługi dla firm"),
    "formation": dict(de="Bildung und Schulung", es="Formación y educación", it="Formazione e istruzione", pl="Szkolenia i edukacja"),
    "equipements": dict(de="Ausrüstung, Möbel, Material", es="Equipos, mobiliario, suministros", it="Attrezzature, arredi, forniture", pl="Sprzęt, meble, materiały"),
    "autres": dict(de="Sonstiges", es="Otros", it="Altro", pl="Inne"),
}
COUNTRY_NAMES = {
    "fr": {"FRA": "France", "DEU": "Allemagne", "ITA": "Italie", "ESP": "Espagne", "POL": "Pologne", "ROU": "Roumanie", "NLD": "Pays-Bas",
           "BEL": "Belgique", "AUT": "Autriche", "PRT": "Portugal", "CZE": "Tchéquie", "SWE": "Suède", "FIN": "Finlande", "DNK": "Danemark",
           "IRL": "Irlande", "GRC": "Grèce"},
    "de": {"FRA": "Frankreich", "DEU": "Deutschland", "ITA": "Italien", "ESP": "Spanien", "POL": "Polen", "ROU": "Rumänien",
           "NLD": "Niederlande", "BEL": "Belgien", "AUT": "Österreich", "PRT": "Portugal", "CZE": "Tschechien", "SWE": "Schweden",
           "FIN": "Finnland", "DNK": "Dänemark", "IRL": "Irland", "GRC": "Griechenland"},
    "es": {"FRA": "Francia", "DEU": "Alemania", "ITA": "Italia", "ESP": "España", "POL": "Polonia", "ROU": "Rumanía", "NLD": "Países Bajos",
           "BEL": "Bélgica", "AUT": "Austria", "PRT": "Portugal", "CZE": "Chequia", "SWE": "Suecia", "FIN": "Finlandia", "DNK": "Dinamarca",
           "IRL": "Irlanda", "GRC": "Grecia"},
    "it": {"FRA": "Francia", "DEU": "Germania", "ITA": "Italia", "ESP": "Spagna", "POL": "Polonia", "ROU": "Romania", "NLD": "Paesi Bassi",
           "BEL": "Belgio", "AUT": "Austria", "PRT": "Portogallo", "CZE": "Cechia", "SWE": "Svezia", "FIN": "Finlandia", "DNK": "Danimarca",
           "IRL": "Irlanda", "GRC": "Grecia"},
    "pl": {"FRA": "Francja", "DEU": "Niemcy", "ITA": "Włochy", "ESP": "Hiszpania", "POL": "Polska", "ROU": "Rumunia", "NLD": "Holandia",
           "BEL": "Belgia", "AUT": "Austria", "PRT": "Portugalia", "CZE": "Czechy", "SWE": "Szwecja", "FIN": "Finlandia", "DNK": "Dania",
           "IRL": "Irlandia", "GRC": "Grecja"},
}
# Pays publiés aussi dans leur langue (en plus de l'anglais)
LOCAL = {"DEU": "de", "AUT": "de", "ESP": "es", "ITA": "it", "POL": "pl"}  # pl ajouté le 9 décembre 2026 (43 % des relances)


def sector_name(sec, lang):
    """sec = (slug, libellé fr, libellé en) renvoyé par sector_of."""
    if lang == "fr":
        return sec[1]
    if lang in ("de", "es", "it", "pl"):
        return SECTOR_I18N.get(sec[0], {}).get(lang, sec[2])
    return sec[2]


def country_name(code, lang):
    return COUNTRY_NAMES.get(lang, {}).get(code) or COUNTRIES.get(code, (code,))[0]


def sector_of(cpv, title=""):
    for slug, fr, en, pref in SECTORS:
        if cpv and cpv.startswith(pref):
            return slug, fr, en
    t = (title or "").lower()
    for slug, rx in KEYWORDS:
        if re.search(rx, t):
            fr, en = next((f, e) for s_, f, e, _ in SECTORS if s_ == slug)
            return slug, fr, en
    return "autres", "Autres", "Other"


def esc(x):
    return html.escape(html.unescape(str(x if x is not None else "")), quote=True)


def money(v, cur):
    if not v:
        return ""
    v = float(v)
    s = f"{v / 1e6:.1f} M" if v >= 1e6 else (f"{v / 1e3:.0f} k" if v >= 1e3 else f"{v:.0f}")
    return f"{s} {cur or ''}".strip()


def collect(code, today, days, log):
    since = today - dt.timedelta(days=days)
    relaunch = []
    if code == "FRA":
        relaunch += list(boamp.relaunched_calls(today=today, log=log))
    seen = {(x.get("deadline"), (x.get("procedureTitle") or "")[:40].lower()) for x in relaunch}
    for x in ted.relaunched_calls(today, [code], None, log=log):
        k = (x.get("deadline"), (x.get("procedureTitle") or "")[:40].lower())
        if k not in seen:
            seen.add(k)
            relaunch.append(x)
    failed = list(itertools.islice(ted.failed_lots(since, ["no-rece", "all-rej"], [code], None, log=log), 20000))
    # un avis = une ligne (les gros avis pharmaceutiques ont parfois des centaines de lots)
    by_notice = defaultdict(list)
    for f in failed:
        by_notice[f["noticeId"]].append(f)
    notices = []
    for nid, lots in by_notice.items():
        f0 = lots[0]
        val = sum(l["estimatedValue"] or 0 for l in lots)
        notices.append(dict(noticeId=nid, published=f0["published"], buyer=f0["buyer"], title=f0["procedureTitle"] or f0["noticeTitle"],
                            lots=[l["lotTitle"] for l in lots if l.get("lotTitle")][:3], n_lots=len(lots), cpv=f0["cpv"],
                            value=val or None, currency=f0["currency"], reasons=sorted({l["reasonCode"] for l in lots}),
                            relaunch_planned=any(l.get("relaunchPlanned") for l in lots), url=f0["url"],
                            department=f0.get("department")))
    relaunch.sort(key=lambda x: x.get("deadline") or "9999")
    notices.sort(key=lambda x: x["published"], reverse=True)
    return dict(relaunch=relaunch, failed=notices, n_failed_lots=len(failed))


L = {
    "en": dict(rel="Open calls that relaunch a failed procedure", fail="Recently failed procedures (no tenders or all rejected)",
               deadline="Deadline", buyer="Buyer", proc="Procedure", sector="Sector", value="Est. value", why="Why", notice="Notice",
               published="Published", lots="Lots", no_rece="no tenders", all_rej="all rejected", relaunch="relaunch",
               match_high="strong match", match_medium="likely match", boamp="mentions failure", open="open",
               more="more lots", planned="relaunch planned", none="Nothing this week.",
               cta="Get these opportunities for your sector every morning: run our Apify Actor with a daily schedule and send the results to email, Slack or Google Sheets.",
               cta_link="Failed & Relaunched Public Tenders on Apify", updated="Updated", sources="Sources: TED (EU Publications Office) and BOAMP (DILA, Licence Ouverte). Always check the official notice before acting.",
               nav_all="All countries", alerts_cta="Prefer email? Get the ones for your country and sector every Monday, free or Pro:",
               alerts_link="second-chance tender alerts", alerts_path="/alerts/"),
    "fr": dict(rel="Appels d'offres ouverts qui relancent une procédure infructueuse ou sans suite", fail="Procédures récentes infructueuses (aucune offre ou toutes rejetées)",
               deadline="Date limite", buyer="Acheteur", proc="Procédure", sector="Secteur", value="Valeur est.", why="Motif", notice="Avis",
               published="Publié", lots="Lots", no_rece="aucune offre", all_rej="offres rejetées", relaunch="relance",
               match_high="relance probable", match_medium="relance possible", boamp="mentionne l'infructuosité", open="ouvert",
               more="autres lots", planned="relance prévue", none="Rien cette semaine.",
               cta="Recevez ces opportunités pour votre secteur chaque matin : lancez notre Actor Apify avec une planification quotidienne et recevez les résultats par e-mail, Slack ou Google Sheets.",
               cta_link="Failed & Relaunched Public Tenders sur Apify", updated="Mise à jour", sources="Sources : TED (Office des publications de l'UE) et BOAMP (DILA, Licence Ouverte). Vérifiez toujours l'avis officiel avant d'agir.",
               nav_all="Tous les pays", alerts_cta="Plutôt par e-mail ? Recevez ceux de votre pays et de votre secteur chaque lundi, en gratuit ou en Pro :",
               alerts_link="alertes seconde chance", alerts_path="/fr/alertes/"),
    "de": dict(rel="Offene Ausschreibungen nach einem gescheiterten Verfahren", fail="Kürzlich gescheiterte Verfahren (kein Angebot oder alle ausgeschlossen)",
               deadline="Frist", buyer="Auftraggeber", proc="Verfahren", sector="Branche", value="Gesch. Wert", why="Grund", notice="Bekanntmachung",
               published="Veröffentlicht", lots="Lose", no_rece="kein Angebot", all_rej="alle ausgeschlossen", relaunch="Neuausschreibung",
               match_high="sehr wahrscheinlich", match_medium="wahrscheinlich", boamp="nennt das Scheitern", open="offen",
               more="weitere Lose", planned="Neuausschreibung geplant", none="Diese Woche nichts.",
               cta="Diese Chancen jeden Morgen für Ihre Branche: Starten Sie unseren Apify-Actor mit täglichem Zeitplan und erhalten Sie die Ergebnisse per E-Mail, Slack oder Google Sheets.",
               cta_link="Failed & Relaunched Public Tenders auf Apify", updated="Aktualisiert",
               sources="Quellen: TED (Amt für Veröffentlichungen der EU). Prüfen Sie vor jedem Schritt die offizielle Bekanntmachung.",
               nav_all="Alle Länder", alerts_cta="Lieber per E-Mail? Erhalten Sie die für Ihr Land und Ihre Branche jeden Montag, kostenlos oder Pro:",
               alerts_link="Ausschreibungs-Alerts", alerts_path="/de/alerts/", alerts_title="Alerts"),
    "es": dict(rel="Licitaciones abiertas que relanzan un procedimiento fallido", fail="Procedimientos fallidos recientes (sin ofertas o todas rechazadas)",
               deadline="Plazo", buyer="Órgano de contratación", proc="Procedimiento", sector="Sector", value="Valor est.", why="Motivo", notice="Anuncio",
               published="Publicado", lots="Lotes", no_rece="sin ofertas", all_rej="todas rechazadas", relaunch="nueva licitación",
               match_high="coincidencia alta", match_medium="coincidencia probable", boamp="menciona el fracaso", open="abierta",
               more="lotes más", planned="nueva licitación prevista", none="Nada esta semana.",
               cta="Reciba estas oportunidades de su sector cada mañana: ejecute nuestro Actor de Apify con una programación diaria y reciba los resultados por correo, Slack o Google Sheets.",
               cta_link="Failed & Relaunched Public Tenders en Apify", updated="Actualizado",
               sources="Fuentes: TED (Oficina de Publicaciones de la UE). Compruebe siempre el anuncio oficial antes de actuar.",
               nav_all="Todos los países", alerts_cta="¿Prefiere el correo? Reciba cada lunes los de su país y su sector, gratis o Pro:",
               alerts_link="alertas de licitaciones", alerts_path="/es/alerts/", alerts_title="Alertas"),
    "it": dict(rel="Gare aperte che ripropongono una procedura fallita", fail="Procedure fallite di recente (nessuna offerta o tutte escluse)",
               deadline="Scadenza", buyer="Stazione appaltante", proc="Procedura", sector="Settore", value="Valore stim.", why="Motivo", notice="Avviso",
               published="Pubblicato", lots="Lotti", no_rece="nessuna offerta", all_rej="tutte escluse", relaunch="nuova gara",
               match_high="corrispondenza forte", match_medium="corrispondenza probabile", boamp="cita l'esito negativo", open="aperta",
               more="altri lotti", planned="nuova gara prevista", none="Niente questa settimana.",
               cta="Riceva queste opportunità del suo settore ogni mattina: avvii il nostro Actor Apify con una pianificazione giornaliera e riceva i risultati via email, Slack o Google Sheets.",
               cta_link="Failed & Relaunched Public Tenders su Apify", updated="Aggiornato",
               sources="Fonti: TED (Ufficio delle pubblicazioni dell'UE). Verifichi sempre l'avviso ufficiale prima di agire.",
               nav_all="Tutti i paesi", alerts_cta="Preferisce l'email? Riceva ogni lunedì quelle del suo paese e del suo settore, gratis o Pro:",
               alerts_link="avvisi sulle gare", alerts_path="/it/alerts/", alerts_title="Avvisi"),
}
L["pl"] = dict(rel="Otwarte przetargi ponawiające nieudane postępowanie", fail="Niedawno unieważnione postępowania (brak ofert lub wszystkie odrzucone)",
               deadline="Termin", buyer="Zamawiający", proc="Postępowanie", sector="Branża", value="Szac. wartość", why="Powód", notice="Ogłoszenie",
               published="Opublikowano", lots="Części", no_rece="brak ofert", all_rej="wszystkie odrzucone", relaunch="ponowne ogłoszenie",
               match_high="duże dopasowanie", match_medium="prawdopodobne dopasowanie", boamp="wspomina o niepowodzeniu", open="otwarte",
               more="kolejnych części", planned="planowane ponowne ogłoszenie", none="W tym tygodniu brak.",
               cta="Otrzymuj te okazje ze swojej branży każdego ranka: uruchom nasz Actor w Apify z codziennym harmonogramem i odbieraj wyniki e-mailem, w Slacku lub w Arkuszach Google.",
               cta_link="Failed & Relaunched Public Tenders w Apify", updated="Aktualizacja",
               sources="Źródła: TED (Urząd Publikacji UE). Przed podjęciem działań zawsze sprawdź oficjalne ogłoszenie.",
               nav_all="Wszystkie kraje", alerts_cta="Wolisz e-mail? Co poniedziałek okazje z Twojego kraju i branży, bezpłatnie lub w wersji Pro (e-maile po angielsku):",
               alerts_link="alerty przetargowe", alerts_path="/alerts/", alerts_title="Alerty")
# Badge « 0 offre reçue » : la base juridique de la négociation directe après un échec sans aucune offre.
ZERO = {"fr": ("0 offre reçue — R2122-2",
               "« 0 offre reçue » : après un appel d'offres sans aucune offre, l'acheteur peut, sous conditions, passer le marché sans publicité "
               "ni mise en concurrence préalables (article R2122-2 du Code de la commande publique), s'il ne modifie pas substantiellement les "
               "conditions initiales. Un fournisseur qui se manifeste tôt peut donc être consulté directement."),
        "en": ("0 tenders — EU dir. art. 32(2)(a)",
               "“0 tenders”: when an open or restricted procedure receives no tender, the buyer may award the contract by negotiated procedure "
               "without prior publication, provided the initial conditions are not substantially altered (Directive 2014/24/EU, Article 32(2)(a)). "
               "A supplier who comes forward early can be approached directly."),
        "de": ("0 Angebote — RL 2014/24/EU Art. 32",
               "„0 Angebote“: Ist in einem offenen oder nicht offenen Verfahren kein Angebot eingegangen, darf der Auftraggeber ohne vorherige "
               "Bekanntmachung verhandeln, wenn die ursprünglichen Bedingungen nicht grundlegend geändert werden (Richtlinie 2014/24/EU, Art. 32 Abs. 2 "
               "Buchst. a). Wer sich früh meldet, kann direkt angesprochen werden."),
        "es": ("0 ofertas — Dir. UE art. 32.2.a",
               "«0 ofertas»: si un procedimiento abierto o restringido no recibe ofertas, el órgano de contratación puede adjudicar por procedimiento "
               "negociado sin publicidad previa, sin modificar sustancialmente las condiciones iniciales (Directiva 2014/24/UE, artículo 32.2.a). "
               "Un proveedor que se presenta pronto puede ser consultado directamente."),
        "it": ("0 offerte — dir. UE art. 32.2.a",
               "«0 offerte»: se una procedura aperta o ristretta non riceve offerte, la stazione appaltante può aggiudicare con procedura negoziata "
               "senza previa pubblicazione, senza modificare in modo sostanziale le condizioni iniziali (direttiva 2014/24/UE, articolo 32.2.a). "
               "Un fornitore che si fa avanti presto può essere consultato direttamente."),
        "pl": ("0 ofert — dyr. UE art. 32 ust. 2 lit. a",
               "„0 ofert”: jeśli w przetargu nieograniczonym lub ograniczonym nie złożono żadnej oferty, zamawiający może udzielić zamówienia w trybie "
               "negocjacyjnym bez uprzedniej publikacji, o ile pierwotne warunki nie zostaną istotnie zmienione (dyrektywa 2014/24/UE, art. 32 ust. 2 "
               "lit. a). Dostawca, który zgłosi się wcześnie, może zostać zaproszony bezpośrednio.")}
L["en"]["alerts_title"] = "Alerts"
L["fr"]["alerts_title"] = "Alertes"


PLUS_ECHECS = {"en": "+{n} more over 30 days: the first Pro email contains them all.",
               "fr": "+{n} autres sur 30 jours : le premier e-mail Pro les contient toutes.",
               "de": "+{n} weitere aus 30 Tagen: Die erste Pro-E-Mail enthält sie alle.",
               "es": "+{n} más en 30 días: el primer correo Pro los incluye todos.",
               "it": "+{n} altre in 30 giorni: la prima email Pro le contiene tutte.",
               "pl": "+{n} kolejnych z 30 dni: pierwszy e-mail Pro zawiera je wszystkie."}


DETAIL_ASSURANCE = ("<p>Commune par commune, avec la suite donnée et la part des lots sans offre par type d'assurance : "
                    f"<a href='/{assurance.CHEMIN}'>assurance des collectivités, les lots restés sans offre</a>.</p>")


FILTER = {  # filtre dans la page (assets/tender-filter.js)
    "en": dict(ph="Word or buyer: cleaning, school, software…", all="All sectors", zero="0 tenders received", n="{n} of {t}",
               mail="Get new ones by email every Monday", empty="No match in this list.",
               none="Nothing matches this week. The Monday email will tell you when something does."),
    "fr": dict(ph="Mot, acheteur, département ou région", all="Tous les secteurs", zero="0 offre reçue", n="{n} sur {t}",
               mail="Recevoir les prochains par e-mail, chaque lundi", empty="Aucun résultat dans cette liste.",
               none="Rien ne correspond cette semaine. L'e-mail du lundi vous préviendra dès qu'un avis correspond."),
    "de": dict(ph="Wort oder Auftraggeber: Reinigung, Schule, Software…", all="Alle Branchen", zero="0 Angebote", n="{n} von {t}",
               mail="Neue jeden Montag per E-Mail erhalten", empty="Kein Treffer in dieser Liste.",
               none="Diese Woche kein Treffer. Die E-Mail am Montag meldet sich, sobald etwas passt."),
    "es": dict(ph="Palabra u órgano: limpieza, colegio, software…", all="Todos los sectores", zero="0 ofertas", n="{n} de {t}",
               mail="Recibir los nuevos por correo cada lunes", empty="Sin resultados en esta lista.",
               none="Nada coincide esta semana. El correo del lunes le avisará en cuanto haya algo."),
    "it": dict(ph="Parola o ente: pulizie, scuola, software…", all="Tutti i settori", zero="0 offerte", n="{n} di {t}",
               mail="Ricevere i nuovi via email ogni lunedì", empty="Nessun risultato in questo elenco.",
               none="Nessun risultato questa settimana. L'email del lunedì la informerà appena c'è qualcosa."),
    "pl": dict(ph="Słowo lub zamawiający: sprzątanie, szkoła, szpital…", all="Wszystkie branże", zero="0 ofert", n="{n} z {t}",
               mail="Otrzymuj nowe e-mailem w każdy poniedziałek", empty="Brak wyników na tej liście.",
               none="W tym tygodniu brak wyników. Poniedziałkowy e-mail powiadomi, gdy coś się pojawi."),
}


def filter_box(code, lang, t, sector=None):
    d = dict(FILTER[lang], c=code, path=t["alerts_path"], s=sector[0] if sector else "")
    return f"<div id='tf' class='tf' data-t='{esc(json.dumps(d, ensure_ascii=False))}'></div>"


def notice_url(url, lang):
    """Avis TED dans la langue de la page."""
    return (url or "").replace("https://ted.europa.eu/en/", f"https://ted.europa.eu/{lang}/")


def head(lang, title, desc, canonical, noindex=False, alternates=None):
    rb = '<meta name="robots" content="noindex">' if noindex else ""
    rb += hreflang_links(alternates)
    return (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{esc(canonical)}">{rb}'
            f'<link rel="icon" href="/assets/favicon.png"><link rel="stylesheet" href="/assets/style.css">'
            f'<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"></head><body>'
            + site_header(lang, "tenders", alternates) + '<main>')


def foot(t, lang="en"):
    return '</main>' + site_footer(lang, esc(t["sources"])) + '</body></html>'


def acheteur(x):
    """« Commune X (33) » en France ; l'adresse de l'acheteur reste réservée aux alertes Pro et à l'avis officiel."""
    d = x.get("department")
    return f"{x.get('buyer') or ''} ({d})" if d else x.get("buyer")


def ligne(x):
    ou = lieu(x.get("department"))
    return f"<tr data-l='{esc(ou)}'>" if ou else "<tr>"


def table_relaunch(items, t, lang, limit=250):
    if not items:
        return f"<p class='small'>{t['none']}</p>"
    rows = []
    for x in items[:limit]:
        conf = x.get("relaunchConfidence")
        tag = (f"<span class='tag hot'>{t['match_high']}</span>" if conf == "high" else
               f"<span class='tag'>{t['match_medium']}</span>" if conf == "medium" else f"<span class='tag hot'>{t['relaunch']}</span>")
        preuve = x.get("relaunchEvidence")
        titre = x.get("procedureTitle") or x.get("noticeTitle") or ""
        if preuve and preuve.rstrip(".") not in titre:  # la phrase de l'avis qui le dit, sauf si le titre suffit
            tag += f"<div class='small'>« {esc(preuve)} »</div>"
        sec = sector_of(x.get("cpv"), x.get("procedureTitle") or x.get("noticeTitle"))
        rows.append(f"{ligne(x)}<td class='num'>{esc(x.get('deadline'))}</td><td>{esc(acheteur(x))}</td>"
                    f"<td><a href='{esc(notice_url(x.get('url'), lang))}' rel='nofollow noopener' target='_blank'>{esc((x.get('procedureTitle') or x.get('noticeTitle') or '')[:160])}</a><div>{tag}</div></td>"
                    f"<td data-s='{sec[0]}'>{esc(sector_name(sec, lang))}</td><td class='num'>{esc(money(x.get('estimatedValue'), x.get('currency')))}</td></tr>")
    extra = (f"<p class='small'>+{len(items) - limit} — <a href='{ACTOR}'>{esc(t['cta_link'])}</a></p>" if len(items) > limit else "")
    return (f"<div class='card'><table><thead><tr><th>{t['deadline']}</th><th>{t['buyer']}</th><th>{t['proc']}</th><th>{t['sector']}</th>"
            f"<th>{t['value']}</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>{extra}")


def table_failed(items, t, lang, limit=250):
    if not items:
        return f"<p class='small'>{t['none']}</p>"
    rows = []
    for x in items[:limit]:
        why = ", ".join(t["no_rece"] if r == "no-rece" else t["all_rej"] for r in x["reasons"])
        lots = "; ".join(esc(l[:70]) for l in x["lots"])
        more = f" (+{x['n_lots'] - len(x['lots'])} {t['more']})" if x["n_lots"] > len(x["lots"]) else ""
        planned = f" <span class='tag hot'>{t['planned']}</span>" if x["relaunch_planned"] else ""
        zero = f"<div><span class='tag zero'>{esc(ZERO[lang][0])}</span></div>" if "no-rece" in x["reasons"] else ""
        sec = sector_of(x.get("cpv"), x.get("title"))
        rows.append(f"{ligne(x)}<td class='num'>{esc(x['published'])}</td><td>{esc(acheteur(x))}</td>"
                    f"<td><a href='{esc(notice_url(x['url'], lang))}' rel='nofollow noopener' target='_blank'>{esc((x['title'] or '')[:150])}</a>"
                    f"<div class='small'>{lots}{esc(more)}</div></td><td data-s='{sec[0]}'>{esc(sector_name(sec, lang))}</td><td class='num'>{esc(money(x['value'], x['currency']))}</td>"
                    f"<td><span class='tag'>{esc(why)}</span>{planned}{zero}</td></tr>")
    note = f"<p class='small'>{esc(ZERO[lang][1])}</p>" if any("no-rece" in x["reasons"] for x in items[:limit]) else ""
    extra = (f"<p class='small'><a href='{t['alerts_path']}'>{esc(PLUS_ECHECS[lang].format(n=len(items) - limit))}</a></p>" if len(items) > limit else "")
    return note + (f"<div class='card'><table><thead><tr><th>{t['published']}</th><th>{t['buyer']}</th><th>{t['proc']} · {t['lots']}</th><th>{t['sector']}</th>"
            f"<th>{t['value']}</th><th>{t['why']}</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>{extra}")


def alerts_live():
    """Vrai quand les liens de paiement Polar des alertes e-mail existent (tools/alerts/config.json)."""
    try:
        links = json.loads((HERE.parent / "alerts" / "config.json").read_text()).get("checkout_links", {})
        return bool(links.get("free") and links.get("pro"))
    except (OSError, ValueError):
        return False


def cta(t):
    mail = (f"<p class='small'>{esc(t['alerts_cta'])} <a href='{t['alerts_path']}'>{esc(t['alerts_link'])}</a>.</p>"
            if alerts_live() else "")
    return f"<div class='cta'><b>{esc(t['alerts_title'])}</b>{mail}<p class='small'>{esc(t['cta'])} <a href='{ACTOR}'>{esc(t['cta_link'])}</a>.</p></div>"


def render_country(out, code, data, today, week, lang, sector=None):
    name, slug = COUNTRIES[code]
    t = L[lang]
    rel, fail = data["relaunch"], data["failed"]
    if sector:
        rel = [x for x in rel if sector_of(x.get("cpv"), x.get("procedureTitle") or x.get("noticeTitle"))[0] == sector[0]]
        fail = [x for x in fail if sector_of(x.get("cpv"), x.get("title"))[0] == sector[0]]
    if lang == "fr":
        scope = f" : {sector[1].lower()}" if sector else ""
        h1 = f"Appels d'offres relancés et infructueux en France{scope}"
        title = f"Appels d'offres infructueux et relancés en France{scope} (semaine {week})"
        desc = (f"{len(rel)} appels ouverts relançant une procédure infructueuse et {len(fail)} procédures sans offre ou aux offres rejetées "
                f"en France{scope}, mis à jour chaque semaine. Des marchés publics avec peu de concurrence.")
        lede = ("Quand un marché public ne reçoit aucune offre, il est souvent relancé, avec moins de concurrence. Après un appel d'offres infructueux, "
                "l'acheteur peut aussi, sous conditions, négocier directement. Voici les relances ouvertes et les échecs récents.")
    elif lang == "de":
        n = country_name(code, "de")
        scope = ""
        h1 = f"Aufgehobene und neu ausgeschriebene öffentliche Aufträge: {n}"
        title = f"Gescheiterte und neu ausgeschriebene Vergabeverfahren in {n} (Woche {week})"
        desc = (f"{len(rel)} offene Ausschreibungen nach einem gescheiterten Verfahren und {len(fail)} Verfahren ohne Angebot oder mit "
                f"ausgeschlossenen Angeboten in {n}, jede Woche aktualisiert. Öffentliche Aufträge mit wenig Wettbewerb.")
        lede = ("Wenn ein öffentlicher Auftrag kein Angebot erhält, wird er meist erneut ausgeschrieben, oft mit weniger Wettbewerb. Nach einem "
                "erfolglosen Verfahren darf der Auftraggeber laut EU-Richtlinie sogar direkt verhandeln. Hier sind die offenen Neuausschreibungen "
                "und die jüngsten gescheiterten Verfahren.")
    elif lang == "es":
        n = country_name(code, "es")
        scope = ""
        h1 = f"Licitaciones desiertas y relanzadas en {n}"
        title = f"Licitaciones públicas desiertas y relanzadas en {n} (semana {week})"
        desc = (f"{len(rel)} licitaciones abiertas que relanzan un procedimiento fallido y {len(fail)} procedimientos sin ofertas o con "
                f"todas rechazadas en {n}, actualizado cada semana. Contratos públicos con poca competencia.")
        lede = ("Cuando un contrato público no recibe ofertas, casi siempre vuelve a licitarse, a menudo con menos competencia. Tras un "
                "procedimiento desierto, la directiva europea permite incluso negociar directamente. Aquí están las nuevas licitaciones abiertas "
                "y los procedimientos fallidos recientes.")
    elif lang == "it":
        n = country_name(code, "it")
        scope = ""
        h1 = f"Gare deserte e ripubblicate in {n}"
        title = f"Gare d'appalto deserte e ripubblicate in {n} (settimana {week})"
        desc = (f"{len(rel)} gare aperte che ripropongono una procedura fallita e {len(fail)} procedure senza offerte o con tutte le "
                f"offerte escluse in {n}, aggiornato ogni settimana. Appalti pubblici con poca concorrenza.")
        lede = ("Quando un appalto pubblico non riceve offerte, quasi sempre torna in gara, spesso con meno concorrenza. Dopo una procedura "
                "andata deserta, la direttiva UE consente perfino di negoziare direttamente. Ecco le nuove gare aperte e le procedure fallite recenti.")
    elif lang == "pl":
        scope = ""
        h1 = "Unieważnione i ponownie ogłoszone przetargi publiczne w Polsce"
        title = f"Nieudane i ponownie ogłoszone przetargi publiczne w Polsce (tydzień {week})"
        desc = (f"Otwarte przetargi ponawiające nieudane postępowanie: {len(rel)}. Postępowania bez ofert lub z odrzuconymi ofertami: {len(fail)}. "
                "Aktualizacja co tydzień. Zamówienia publiczne z niewielką konkurencją.")
        lede = ("Gdy zamówienie publiczne nie otrzyma żadnej oferty, zwykle zostaje ogłoszone ponownie, często przy mniejszej konkurencji. "
                "Po nieudanym postępowaniu dyrektywa UE pozwala zamawiającemu nawet negocjować bezpośrednio. Oto otwarte ponowne przetargi "
                "i niedawne nieudane postępowania.")
    else:
        scope = f": {sector[2].lower()}" if sector else ""
        h1 = f"Second-chance public tenders in {name}{scope}"
        title = f"Failed and relaunched public tenders in {name}{scope} (week {week})"
        desc = (f"{len(rel)} open calls relaunching a failed procedure and {len(fail)} procedures with no tenders or all tenders rejected in {name}, "
                "updated weekly. Public contracts with little competition.")
        lede = ("When a public contract gets no tenders, it usually comes back, often with less competition. Under the EU directive, the buyer may even "
                "negotiate directly after an unsuccessful procedure. Here are the open relaunches and the recent failures.")
    path = (f"{lang}/" if lang in ("de", "es", "it", "pl") else "") + f"tenders/{slug}/" + (f"{sector[0]}/" if sector else "")
    alternates = None
    if code in LOCAL and not sector:
        alternates = {"en": f"/tenders/{slug}/", LOCAL[code]: f"/{LOCAL[code]}/tenders/{slug}/"}
    chips = ""
    if code == "FRA" and lang == "fr":
        chips = "<div class='chips'>" + "".join(
            f"<a href='/tenders/france/{s}/'>{esc(fr)}</a>" for s, fr, en, _ in SECTORS) + "<a href='/tenders/'>Autres pays</a></div>"
    body = (head(lang, title, desc, f"{SITE}/{path}", alternates=alternates) + f"<h1>{esc(h1)}</h1><p class='lede'>{esc(lede)}</p>{chips}"
            f"<div class='kpis'><div class='kpi'><b>{len(rel)}</b><span>{esc(t['rel'])}</span></div>"
            f"<div class='kpi'><b>{len(fail)}</b><span>{esc(t['fail'])}</span></div></div>"
            f"<p class='small'>{t['updated']} {today.isoformat()}.</p>"
            f"{DETAIL_ASSURANCE if code == 'FRA' and sector and sector[0] == 'assurance-finance' else ''}{filter_box(code, lang, t, sector)}"
            f"<h2>{esc(t['rel'])}</h2>{table_relaunch(rel, t, lang)}{cta(t)}"
            f"<h2>{esc(t['fail'])}</h2>{table_failed(fail, t, lang)}<script defer src='/assets/tender-filter.js'></script>" + foot(t, lang))
    p = out / path / "index.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8")
    return f"{SITE}/{path}"


def page_assurance(out, today):
    """Page détaillée des lots d'assurance sans offre (France). Une panne du BOAMP laisse la page de la semaine précédente."""
    try:
        print("assurance", assurance.publier(out, today), flush=True)
    except Exception as e:  # noqa: BLE001
        print("assurance ERROR", e, flush=True)
    return [f"{SITE}/{assurance.CHEMIN}"] if (Path(out) / assurance.CHEMIN / "index.html").exists() else []


def render_hub(out, stats, today, week):
    t = L["en"]
    tiles = "".join(
        f"<a class='tile' href='/tenders/{COUNTRIES[c][1]}/'><div class='k'>{esc(c)}</div><div class='t'>{esc(COUNTRIES[c][0])}</div>"
        f"<div class='s'>{s['relaunch']} open relaunch calls · {s['failed']} failed procedures (30 days)</div></a>"
        for c, s in stats.items())
    total_r = sum(s["relaunch"] for s in stats.values())
    total_f = sum(s["failed"] for s in stats.values())
    title = f"Second-chance public tenders in Europe: failed and relaunched contracts (week {week})"
    desc = f"{total_r} open calls relaunching failed public procurement procedures and {total_f} recent failed procedures in {len(stats)} European countries, updated weekly."
    body = (head("en", title, desc, f"{SITE}/tenders/") +
            "<h1>Second-chance public tenders in Europe</h1>"
            "<p class='lede'>Every week, thousands of public procurement lots in Europe close without a winner because nobody bid or every bid was rejected. "
            "Most come back, with fewer competitors. We list the open calls that relaunch them and the recent failures, country by country.</p>"
            f"<div class='kpis'><div class='kpi'><b>{total_r}</b><span>open relaunch calls</span></div><div class='kpi'><b>{total_f}</b><span>failed procedures, last 30 days</span></div></div>"
            f"<p class='small'>{t['updated']} {today.isoformat()}. Version française : <a href='/tenders/france/'>appels d'offres infructueux et relancés en France</a>.</p>"
            f"<div class='grid'>{tiles}</div>{cta(t)}" + foot(t))
    (out / "tenders").mkdir(parents=True, exist_ok=True)
    (out / "tenders" / "index.html").write_text(body, encoding="utf-8")
    return f"{SITE}/tenders/"


def write_sitemaps(out, urls, today):
    sm = "".join(f"<url><loc>{esc(u)}</loc><lastmod>{today}</lastmod></url>" for u in urls)
    (out / "tenders" / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    maps = [f"{SITE}/sitemap-home.xml", f"{SITE}/tenders/sitemap.xml"]
    for sub in ("ai-index", "metrology", "alerts", "games"):
        if (out / sub / "sitemap.xml").exists():
            maps.append(f"{SITE}/{sub}/sitemap.xml")
    root = "".join(f"<sitemap><loc>{m}</loc><lastmod>{today}</lastmod></sitemap>" for m in maps)
    home = f"{SITE}/"
    (out / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{root}</sitemapindex>')
    (out / "sitemap-home.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{home}</loc><lastmod>{today}</lastmod></url><url><loc>{home}pricing/</loc><lastmod>{today}</lastmod></url></urlset>')


def export_alert_items(out, code, data, today):
    """Données structurées pour les alertes e-mail (tools/alerts) : une ligne par appel relancé ou procédure infructueuse."""
    items = []
    for x in data["relaunch"]:
        title = x.get("procedureTitle") or x.get("noticeTitle") or ""
        items.append(dict(key=f"R|{x.get('source')}|{x.get('noticeId')}", kind="relaunch", country=code, source=x.get("source"),
                          title=title[:300], buyer=x.get("buyer"), deadline=x.get("deadline"), published=(x.get("published") or "")[:10],
                          cpv=x.get("cpv"), sector=sector_of(x.get("cpv"), title)[0], value=x.get("estimatedValue"),
                          currency=x.get("currency"), url=x.get("url"),
                          confidence=x.get("relaunchConfidence") or ("text" if x.get("source") == "BOAMP" else None),
                          evidence=x.get("relaunchEvidence"), previous=x.get("previousNoticeId"), department=x.get("department"), place=lieu(x.get("department"))))
    for n in data["failed"]:
        items.append(dict(key=f"F|{n['noticeId']}", kind="failed", country=code, source="TED", title=(n.get("title") or "")[:300],
                          buyer=n.get("buyer"), published=(n.get("published") or "")[:10], cpv=n.get("cpv"),
                          sector=sector_of(n.get("cpv"), n.get("title"))[0], value=n.get("value"), currency=n.get("currency"),
                          url=n.get("url"), reasons=n.get("reasons"), n_lots=n.get("n_lots"), lots=n.get("lots"),
                          relaunch_planned=n.get("relaunch_planned"), department=n.get("department"), place=lieu(n.get("department"))))
    d = out / "tools" / "alerts" / "data"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{code}.json").write_text(json.dumps(dict(date=today.isoformat(), country=code, items=items), ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE.parent.parent))
    ap.add_argument("--countries", nargs="*", default=list(COUNTRIES))
    ap.add_argument("--days", type=int, default=30)
    a = ap.parse_args()
    out = Path(a.out)
    today = dt.date.today()
    week = f"{today.isocalendar()[0]}-W{today.isocalendar()[1]:02d}"
    stats, urls, failures = {}, [], []
    for code in a.countries:
        try:
            data = collect(code, today, a.days, log=lambda m: print(code, m, flush=True))
        except Exception as e:  # un pays en erreur ne bloque pas les autres
            print(code, "ERROR", e, flush=True)
            failures.append(code)
            continue
        stats[code] = dict(relaunch=len(data["relaunch"]), failed=len(data["failed"]))
        export_alert_items(out, code, data, today)
        if code == "FRA":
            urls += page_assurance(out, today)
            urls.append(render_country(out, code, data, today, week, "fr"))
            for sec in SECTORS:
                urls.append(render_country(out, code, data, today, week, "fr", sector=sec))
        else:
            urls.append(render_country(out, code, data, today, week, "en"))
            if code in LOCAL:
                urls.append(render_country(out, code, data, today, week, LOCAL[code]))
        print(code, stats[code], flush=True)
    if not stats:
        raise SystemExit("no country could be built")
    urls.insert(0, render_hub(out, stats, today, week))
    write_sitemaps(out, urls, today.isoformat())
    (out / "tenders" / "stats.json").write_text(json.dumps(dict(date=today.isoformat(), stats=stats, failures=failures), indent=1))
    print("pages:", len(urls), "errors:", failures)


if __name__ == "__main__":
    main()
