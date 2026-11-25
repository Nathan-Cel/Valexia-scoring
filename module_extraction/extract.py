"""Extract the balance sheet, income statement and a few annex lines of a French "bilan comptable" PDF.

Relies on the DGFiP tax forms (liasse fiscale 2050 to 2059) included in the PDF:
every line of these forms has a fixed code (e.g. FL = chiffre d'affaires net),
so the output is the same whatever accounting software produced the document.

The extraction returns Python dicts (no file is written): extract_bilan for one PDF, extract_folder for a folder.

Usage: python extract.py <file.pdf | folder>
Prints the extracted data as JSON on stdout.
"""

import html
import itertools
import json
import os
import re
import subprocess
import sys

# 2050 - Bilan actif: brut code -> (amortissements code, label).
# Lines with no amortissements code have their value in the net column only.
ACTIF = {
    "AA": (None, "Capital souscrit non appelé"),
    "AB": ("AC", "Frais d'établissement"),
    "CX": ("CQ", "Frais de développement"),
    "AF": ("AG", "Concessions, brevets et droits similaires"),
    "AH": ("AI", "Fonds commercial"),
    "AJ": ("AK", "Autres immobilisations incorporelles"),
    "AL": ("AM", "Avances et acomptes sur immobilisations incorporelles"),
    "AN": ("AO", "Terrains"),
    "AP": ("AQ", "Constructions"),
    "AR": ("AS", "Installations techniques, matériel et outillage industriels"),
    "AT": ("AU", "Autres immobilisations corporelles"),
    "AV": ("AW", "Immobilisations en cours"),
    "AX": ("AY", "Avances et acomptes"),
    "CS": ("CT", "Participations évaluées selon la méthode de mise en équivalence"),
    "CU": ("CV", "Autres participations"),
    "BB": ("BC", "Créances rattachées à des participations"),
    "BD": ("BE", "Autres titres immobilisés"),
    "BF": ("BG", "Prêts"),
    "BH": ("BI", "Autres immobilisations financières"),
    "BJ": ("BK", "TOTAL (II) Actif immobilisé"),
    "BL": ("BM", "Matières premières, approvisionnements"),
    "BN": ("BO", "En cours de production de biens"),
    "BP": ("BQ", "En cours de production de services"),
    "BR": ("BS", "Produits intermédiaires et finis"),
    "BT": ("BU", "Marchandises"),
    "BV": ("BW", "Avances et acomptes versés sur commandes"),
    "BX": ("BY", "Clients et comptes rattachés"),
    "BZ": ("CA", "Autres créances"),
    "CB": ("CC", "Capital souscrit et appelé, non versé"),
    "CD": ("CE", "Valeurs mobilières de placement"),
    "CF": ("CG", "Disponibilités"),
    "CH": ("CI", "Charges constatées d'avance"),
    "CJ": ("CK", "TOTAL (III) Actif circulant"),
    "CW": (None, "Frais d'émission d'emprunt à étaler"),
    "CM": (None, "Primes de remboursement des obligations"),
    "CN": (None, "Écarts de conversion actif"),
    "CO": ("1A", "TOTAL GÉNÉRAL ACTIF"),
}

# 2051 - Bilan passif
PASSIF = {
    "DA": "Capital social ou individuel",
    "DB": "Primes d'émission, de fusion, d'apport",
    "DC": "Écarts de réévaluation",
    "DD": "Réserve légale",
    "DE": "Réserves statutaires ou contractuelles",
    "DF": "Réserves réglementées",
    "DG": "Autres réserves",
    "DH": "Report à nouveau",
    "DI": "Résultat de l'exercice",
    "DJ": "Subventions d'investissement",
    "DK": "Provisions réglementées",
    "DL": "TOTAL (I) Capitaux propres",
    "DM": "Produit des émissions de titres participatifs",
    "DN": "Avances conditionnées",
    "DO": "TOTAL (II) Autres fonds propres",
    "DP": "Provisions pour risques",
    "DQ": "Provisions pour charges",
    "DR": "TOTAL (III) Provisions pour risques et charges",
    "DS": "Emprunts obligataires convertibles",
    "DT": "Autres emprunts obligataires",
    "DU": "Emprunts et dettes auprès des établissements de crédit",
    "DV": "Emprunts et dettes financières divers",
    "DW": "Avances et acomptes reçus sur commandes en cours",
    "DX": "Dettes fournisseurs et comptes rattachés",
    "DY": "Dettes fiscales et sociales",
    "DZ": "Dettes sur immobilisations et comptes rattachés",
    "EA": "Autres dettes",
    "EB": "Produits constatés d'avance",
    "EC": "TOTAL (IV) Dettes",
    "ED": "Écarts de conversion passif",
    "EE": "TOTAL GÉNÉRAL PASSIF",
    "EH": "dont concours bancaires courants (renvoi 5)",
}

# 2052 - Compte de résultat
COMPTE_RESULTAT = {
    "FA": "Ventes de marchandises - France",
    "FB": "Ventes de marchandises - Export",
    "FC": "Ventes de marchandises - Total",
    "FD": "Production vendue biens - France",
    "FE": "Production vendue biens - Export",
    "FF": "Production vendue biens - Total",
    "FG": "Production vendue services - France",
    "FH": "Production vendue services - Export",
    "FI": "Production vendue services - Total",
    "FJ": "Chiffre d'affaires net - France",
    "FK": "Chiffre d'affaires net - Export",
    "FL": "Chiffre d'affaires net - Total",
    "FM": "Production stockée",
    "FN": "Production immobilisée",
    "FO": "Subventions d'exploitation",
    "FP": "Reprises sur amortissements et provisions, transferts de charges",
    "FQ": "Autres produits",
    "FR": "TOTAL DES PRODUITS D'EXPLOITATION (I)",
    "FS": "Achats de marchandises",
    "FT": "Variation de stocks (marchandises)",
    "FU": "Achats de matières premières et autres approvisionnements",
    "FV": "Variation de stocks (matières premières et approvisionnements)",
    "FW": "Autres achats et charges externes",
    "FX": "Impôts, taxes et versements assimilés",
    "FY": "Salaires et traitements",
    "FZ": "Charges sociales",
    "GA": "Dotations aux amortissements sur immobilisations",
    "GB": "Dotations aux provisions sur immobilisations",
    "GC": "Dotations aux provisions sur actif circulant",
    "GD": "Dotations aux provisions pour risques et charges",
    "GE": "Autres charges",
    "GF": "TOTAL DES CHARGES D'EXPLOITATION (II)",
    "GG": "RÉSULTAT D'EXPLOITATION",
    "GH": "Bénéfice attribué ou perte transférée",
    "GI": "Perte supportée ou bénéfice transféré",
    "GJ": "Produits financiers de participations",
    "GK": "Produits des autres valeurs mobilières et créances de l'actif immobilisé",
    "GL": "Autres intérêts et produits assimilés",
    "GM": "Reprises sur provisions et transferts de charges (financiers)",
    "GN": "Différences positives de change",
    "GO": "Produits nets sur cessions de valeurs mobilières de placement",
    "GP": "TOTAL DES PRODUITS FINANCIERS (V)",
    "GQ": "Dotations financières aux amortissements et provisions",
    "GR": "Intérêts et charges assimilées",
    "GS": "Différences négatives de change",
    "GT": "Charges nettes sur cessions de valeurs mobilières de placement",
    "GU": "TOTAL DES CHARGES FINANCIÈRES (VI)",
    "GV": "RÉSULTAT FINANCIER",
    "GW": "RÉSULTAT COURANT AVANT IMPÔTS",
}

# 2053 - Compte de résultat (suite)
COMPTE_RESULTAT_SUITE = {
    "HA": "Produits exceptionnels sur opérations de gestion",
    "HB": "Produits exceptionnels sur opérations en capital",
    "HC": "Reprises sur provisions et transferts de charges (exceptionnels)",
    "HD": "Total des produits exceptionnels (VII)",
    "HE": "Charges exceptionnelles sur opérations de gestion",
    "HF": "Charges exceptionnelles sur opérations en capital",
    "HG": "Dotations exceptionnelles aux amortissements et provisions",
    "HH": "Total des charges exceptionnelles (VIII)",
    "HI": "RÉSULTAT EXCEPTIONNEL",
    "HJ": "Participation des salariés aux résultats de l'entreprise",
    "HK": "Impôts sur les bénéfices",
    "HL": "TOTAL DES PRODUITS",
    "HM": "TOTAL DES CHARGES",
    "HN": "BÉNÉFICE OU PERTE",
    "A1": "dont transferts de charges (renvoi 9)",
}

# Annex forms: form -> {code: label}
ANNEXES = {
    "2054": {"ØJ": "Acquisitions, créations, apports et virements - Total général"},
    "2057": {"VU": "Créances à 1 an au plus - Total", "VZ": "Dettes à 1 an au plus - Total"},
    "2058-C": {"ZE": "Dividendes"},
    "2059-E": {"YP": "Effectif moyen du personnel"},
}

WORD_RE = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
NUMBER_RE = re.compile(r"^[(-]?\d+(,\d+)?\)?$")
ROW_TOLERANCE = 4  # max vertical gap (pt) between a code and its values
THOUSANDS_GAP = 4  # max horizontal gap (pt) between digit groups of the same number


def read_pages(pdf_path):
    """Return each page as a list of words (x_min, y_center, x_max, text)."""
    xhtml = subprocess.run(["pdftotext", "-bbox", pdf_path, "-"], capture_output=True, text=True, check=True).stdout
    return [
        [(float(x0), (float(y0) + float(y1)) / 2, float(x1), html.unescape(t)) for x0, y0, x1, y1, t in WORD_RE.findall(page)]
        for page in xhtml.split("<page ")[1:]
    ]


def find_form_index(pages, form):
    """Index (0-based) of the page holding `form`, or None."""
    pattern = str(form).replace("-", r"\s*-\s*")  # some software writes "2058 - C"
    for i, words in enumerate(pages):
        if re.search(rf"DGFiP\s+N°\s*{pattern}\b", " ".join(w[3] for w in words)):
            return i
    return None


def find_form_page(pages, form):
    i = find_form_index(pages, form)
    if i is None:
        raise ValueError(f"Form {form} not found")
    return pages[i]


def form_page_or_none(pages, form):
    i = find_form_index(pages, form)
    return None if i is None else pages[i]


ALL_FORMS = (2050, 2051, 2052, 2053, *ANNEXES)


def form_pages(pages):
    """{form: page number (1-based) or None}: where each form was found, for traceability."""
    return {str(form): (None if (i := find_form_index(pages, form)) is None else i + 1) for form in ALL_FORMS}


def code_forms():
    """(section, code) -> form, to tell on which page each line of the liasse was read."""
    forms = {("actif", code): "2050" for code in ACTIF}
    forms.update({("passif", code): "2051" for code in PASSIF})
    forms.update({("compte_resultat", code): "2052" for code in COMPTE_RESULTAT})
    forms.update({("compte_resultat", code): "2053" for code in COMPTE_RESULTAT_SUITE})
    forms.update({("annexes", code): str(form) for form, codes in ANNEXES.items() for code in codes})
    return forms


def annotate_pages(bilan, pages_by_form):
    """Write the page of each line into the liasse (in place) and keep the form -> page map."""
    bilan["pages"] = pages_by_form
    for (section, code), form in code_forms().items():
        line = bilan.get(section, {}).get(code)
        if line is not None:
            line["page"] = pages_by_form.get(form)
    return bilan


def numbers_after(words, code, codes):
    """Numbers on the same row as `code`, right of it and before the next code: [(x_max, value)]."""
    # Rightmost occurrence: a code can also appear as a word in a label (e.g. "DE").
    code_word = max((w for w in words if w[3] == code), key=lambda w: w[0])
    row = sorted((w for w in words if abs(w[1] - code_word[1]) < ROW_TOLERANCE and w[0] > code_word[2]), key=lambda w: w[0])
    numbers = []
    minus_end = None  # x_max of a minus sign printed as its own word
    for x0, _, x1, text in row:
        if text in codes:
            break
        if text == "-":
            minus_end = x1
            continue
        if not NUMBER_RE.match(text):
            continue
        digits = text.strip("()-")
        last = numbers[-1] if numbers else None
        # "1 234,56" is split into "1" and "234,56": only a group of 3 integer digits continues a number.
        if last and len(digits.split(",")[0]) == 3 and "," not in last["digits"] and x0 - last["x_max"] < THOUSANDS_GAP:
            last["digits"] += digits
            last["x_max"] = x1
            last["negative"] |= text.endswith(")")
        else:
            glued_minus = minus_end is not None and x0 - minus_end < THOUSANDS_GAP
            numbers.append({"digits": digits, "x_max": x1, "negative": text[0] in "(-" or glued_minus})
    return [(n["x_max"], -parse_number(n["digits"]) if n["negative"] else parse_number(n["digits"])) for n in numbers]


def parse_number(digits):
    """"1234" -> 1234, "4,00" -> 4.0 (French decimal comma)."""
    return float(digits.replace(",", ".")) if "," in digits else int(digits)


def first_value(words, code, codes):
    """Value of `code`'s row: 0 if the cell is blank, None if the code isn't on the page."""
    if not any(w[3] == code for w in words):
        return None
    numbers = numbers_after(words, code, codes)
    return numbers[0][1] if numbers else 0


def extract_actif(words):
    codes = set(ACTIF) | {amort for amort, _ in ACTIF.values() if amort}
    # Right-aligned net values end after the centered "Net" header, amortissements values before it.
    net_header_end = next(w for w in words if w[3] == "Net")[2]
    actif = {}
    for brut_code, (amort_code, label) in ACTIF.items():
        brut = first_value(words, brut_code, codes)
        if amort_code is None:
            actif[brut_code] = {"label": label, "brut": brut, "amort": 0, "net": brut}
            continue
        if not any(w[3] == amort_code for w in words):
            actif[brut_code] = {"label": label, "brut": brut, "amort": None, "net": None}
            continue
        numbers = numbers_after(words, amort_code, codes)
        amort = next((v for x_max, v in numbers if x_max <= net_header_end), 0)
        net = next((v for x_max, v in numbers if x_max > net_header_end), 0)
        actif[brut_code] = {"label": label, "brut": brut, "amort": amort, "net": net}
    return actif


def extract_simple(words, codes):
    return {code: {"label": label, "valeur": first_value(words, code, codes)} for code, label in codes.items()}


def words_right_of(words, anchor):
    anchor_word = next(w for w in words if w[3] == anchor)
    return [w[3] for w in sorted(words, key=lambda w: w[0]) if abs(w[1] - anchor_word[1]) < ROW_TOLERANCE and w[0] > anchor_word[2]]


def extract_metadata(words):
    name = []
    for word in words_right_of(words, "l'entreprise"):
        if word in ("Durée", "Néant"):
            break
        if word != ":":
            name.append(word)
    siret = "".join(w for w in words_right_of(words, next(w[3] for w in words if w[3].startswith("SIRET"))) if w.isdigit())
    date = re.search(r"clos le,?\s*(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", " ".join(w[3] for w in words))
    closing = date.group(1) if date else None
    if closing and "/" in closing:
        day, month, year = closing.split("/")
        closing = f"{year}-{month}-{day}"
    # The number of months is printed digit by digit ("1 2") and followed by the previous exercise's duration.
    months = "".join(itertools.takewhile(lambda w: w != "Durée", (w for w in words_right_of(words, "mois*") if w != "*")))
    return {
        "entreprise": " ".join(name),
        "siret": siret[:14],
        "date_cloture": closing,
        "exercice": int(closing[:4]) if closing else None,
        "duree_mois": int(months) if months.isdigit() else None,
    }


def extract_bilan(pdf_path):
    """Missing forms are listed in "formulaires_manquants" and their values are None."""
    pages = read_pages(pdf_path)
    forms = {str(form): form_page_or_none(pages, form) for form in ALL_FORMS}
    actif_page = forms["2050"]
    if actif_page:
        metadata, actif = extract_metadata(actif_page), extract_actif(actif_page)
    else:
        metadata = dict.fromkeys(("entreprise", "siret", "date_cloture", "exercice", "duree_mois"))
        actif = {code: {"label": label, "brut": None, "amort": None, "net": None} for code, (_, label) in ACTIF.items()}
    # A missing page is read as an empty one: every code comes out as None.
    return annotate_pages({
        "fichier": pdf_path,
        **metadata,
        "formulaires_manquants": [form for form, words in forms.items() if words is None],
        "actif": actif,
        "passif": extract_simple(forms["2051"] or [], PASSIF),
        "compte_resultat": {
            **extract_simple(forms["2052"] or [], COMPTE_RESULTAT),
            **extract_simple(forms["2053"] or [], COMPTE_RESULTAT_SUITE),
        },
        "annexes": {
            code: value
            for form, codes in ANNEXES.items()
            for code, value in extract_simple(forms[form] or [], codes).items()
        },
    }, form_pages(pages))


def extract_folder(folder):
    """Extract every PDF of `folder`, sorted by company then closing date."""
    pdfs = sorted(os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(".pdf"))
    return sorted((extract_bilan(pdf) for pdf in pdfs), key=lambda b: (b["siret"] or "", b["date_cloture"] or ""))


if __name__ == "__main__":
    source = sys.argv[1]
    bilans = extract_folder(source) if os.path.isdir(source) else [extract_bilan(source)]
    json.dump(bilans, sys.stdout, ensure_ascii=False, indent=2)
