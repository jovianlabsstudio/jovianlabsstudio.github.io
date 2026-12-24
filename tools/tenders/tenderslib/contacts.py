"""Adresse de service de l'acheteur (marches@, vergabestelle@…) et département français, tirés des avis officiels.

Une adresse au nom d'une personne est une donnée personnelle : elle n'est jamais reprise, le lecteur ouvre l'avis officiel."""
import re

_EXACT = ("info|infos|contacts?|contacto|contactos|kontakt|office|post|accueil|mairie|direction|juridique|finances?|gare|gara|geral|gmina|gemeinde|"
          "sekretariat|cao|dgs|dzp|zp|bzp|ozp|biuro|urzad|starostwo|kancelaria|poczta|achats?|marches?|mp|appalti|bandi")
_DEBUT = ("marchespublic|marchepublic|servicemarche|servicedesmarche|servicesmarche|servicemp|commandepublique|commande|secretariat|segreteria|vergabe|"
          "zentralevergabe|evergabe|einkauf|ausschreibung|submission|poststelle|beschaffung|verdingung|zamowien|zampub|przetarg|protocollo|acquisti|"
          "approvvigion|procurement|contratac|contractac|licitac|compras|achiziti|serviciulachizitii|licitati|aprovizion|inkoop|inkopen|aanbested|"
          "aankoop|overheidsopdracht|tender|purchas|aprovisionam|concurso|podatelna|zakazk|verejnezakazk|upphandling|inkop|kirjaamo|hankin|"
          "kilpailut|tarjous|udbud|indkob|promith|promhth")
_SERVICE = re.compile(rf"^(?:(?:{_EXACT})$|(?:{_DEBUT}))")
_PLATEFORMES = ("aws-france.com", "aws-achat.fr", "aws-achat.com", "e-marchespublics.com", "marches-publics.info", "achatpublic.com", "klekoon.com")


def adresse_service(mel):
    """L'adresse en minuscules si c'est celle d'un service de l'acheteur, sinon None."""
    m = (mel or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}", m):
        return None
    local, domaine = m.split("@")
    if domaine.endswith(_PLATEFORMES):
        return None
    mots = [x for x in re.split(r"[._\-+]+|\d+", local) if x]
    return m if any(_SERVICE.match(x) for x in mots) else None


# NUTS 3 -> département (métropole et outre-mer)
_NUTS = {c: d for bloc in """
FR101 75 FR102 77 FR103 78 FR104 91 FR105 92 FR106 93 FR107 94 FR108 95
FRB01 18 FRB02 28 FRB03 36 FRB04 37 FRB05 41 FRB06 45
FRC11 21 FRC12 58 FRC13 71 FRC14 89 FRC21 25 FRC22 39 FRC23 70 FRC24 90
FRD11 14 FRD12 50 FRD13 61 FRD21 27 FRD22 76
FRE11 59 FRE12 62 FRE21 02 FRE22 60 FRE23 80
FRF11 67 FRF12 68 FRF21 08 FRF22 10 FRF23 51 FRF24 52 FRF31 54 FRF32 55 FRF33 57 FRF34 88
FRG01 44 FRG02 49 FRG03 53 FRG04 72 FRG05 85
FRH01 22 FRH02 29 FRH03 35 FRH04 56
FRI11 24 FRI12 33 FRI13 40 FRI14 47 FRI15 64 FRI21 19 FRI22 23 FRI23 87 FRI31 16 FRI32 17 FRI33 79 FRI34 86
FRJ11 11 FRJ12 30 FRJ13 34 FRJ14 48 FRJ15 66 FRJ21 09 FRJ22 12 FRJ23 31 FRJ24 32 FRJ25 46 FRJ26 65 FRJ27 81 FRJ28 82
FRK11 03 FRK12 15 FRK13 43 FRK14 63 FRK21 01 FRK22 07 FRK23 26 FRK24 38 FRK25 42 FRK26 69 FRK27 73 FRK28 74
FRL01 04 FRL02 05 FRL03 06 FRL04 13 FRL05 83 FRL06 84
FRM01 2A FRM02 2B FRY10 971 FRY20 972 FRY30 973 FRY40 974 FRY50 976
""".strip().splitlines() for c, d in zip(bloc.split()[::2], bloc.split()[1::2])}


def departement(nuts3):
    return _NUTS.get(nuts3)


_REGIONS = {
    "Auvergne-Rhône-Alpes": "01 Ain|03 Allier|07 Ardèche|15 Cantal|26 Drôme|38 Isère|42 Loire|43 Haute-Loire|63 Puy-de-Dôme|69 Rhône|73 Savoie|74 Haute-Savoie",
    "Bourgogne-Franche-Comté": "21 Côte-d'Or|25 Doubs|39 Jura|58 Nièvre|70 Haute-Saône|71 Saône-et-Loire|89 Yonne|90 Territoire de Belfort",
    "Bretagne": "22 Côtes-d'Armor|29 Finistère|35 Ille-et-Vilaine|56 Morbihan",
    "Centre-Val de Loire": "18 Cher|28 Eure-et-Loir|36 Indre|37 Indre-et-Loire|41 Loir-et-Cher|45 Loiret",
    "Corse": "2A Corse-du-Sud|2B Haute-Corse",
    "Grand Est": "08 Ardennes|10 Aube|51 Marne|52 Haute-Marne|54 Meurthe-et-Moselle|55 Meuse|57 Moselle|67 Bas-Rhin|68 Haut-Rhin|88 Vosges",
    "Hauts-de-France": "02 Aisne|59 Nord|60 Oise|62 Pas-de-Calais|80 Somme",
    "Île-de-France": "75 Paris|77 Seine-et-Marne|78 Yvelines|91 Essonne|92 Hauts-de-Seine|93 Seine-Saint-Denis|94 Val-de-Marne|95 Val-d'Oise",
    "Normandie": "14 Calvados|27 Eure|50 Manche|61 Orne|76 Seine-Maritime",
    "Nouvelle-Aquitaine": "16 Charente|17 Charente-Maritime|19 Corrèze|23 Creuse|24 Dordogne|33 Gironde|40 Landes|47 Lot-et-Garonne|64 Pyrénées-Atlantiques|"
                          "79 Deux-Sèvres|86 Vienne|87 Haute-Vienne",
    "Occitanie": "09 Ariège|11 Aude|12 Aveyron|30 Gard|31 Haute-Garonne|32 Gers|34 Hérault|46 Lot|48 Lozère|65 Hautes-Pyrénées|66 Pyrénées-Orientales|"
                 "81 Tarn|82 Tarn-et-Garonne",
    "Pays de la Loire": "44 Loire-Atlantique|49 Maine-et-Loire|53 Mayenne|72 Sarthe|85 Vendée",
    "Provence-Alpes-Côte d'Azur": "04 Alpes-de-Haute-Provence|05 Hautes-Alpes|06 Alpes-Maritimes|13 Bouches-du-Rhône|83 Var|84 Vaucluse",
    "Guadeloupe": "971 Guadeloupe", "Martinique": "972 Martinique", "Guyane": "973 Guyane", "La Réunion": "974 La Réunion", "Mayotte": "976 Mayotte",
}
_LIEUX = {}
for _region, _deps in _REGIONS.items():
    for _d in _deps.split("|"):
        _code, _nom = _d.split(" ", 1)
        _LIEUX[_code] = _nom if _nom == _region else f"{_nom}, {_region}"


def code_departement(code):
    """Code du BOAMP (« 6 », « 20A ») vers l'écriture habituelle (« 06 », « 2A »)."""
    if not code:
        return None
    return {"20A": "2A", "20B": "2B"}.get(code, code.zfill(2))


def lieu(departement_):
    """« Gironde, Nouvelle-Aquitaine » : le filtre par mot des pages et des alertes accepte ainsi un département ou une région."""
    return _LIEUX.get(departement_)
