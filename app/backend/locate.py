"""Où chercher une donnée manquante dans le PDF : rapprochement approximatif (distance de Levenshtein)
entre les intitulés connus de la donnée et chaque ligne de texte du document.

Pour chaque ligne, on fait glisser une fenêtre de la taille de l'intitulé recherché et on garde la meilleure
similarité (1 − distance de Levenshtein / longueur la plus grande), pondérée par la similarité avec la ligne entière. Les lignes les plus ressemblantes sont
proposées avec leur page et les montants lus sur la même ligne.
"""
from __future__ import annotations

import html
import re
import subprocess
import unicodedata

from rapidfuzz.distance import Levenshtein

from module_extraction import extract as ex
from module_ratios import AGGREGATES, FIELDS
from module_ratios.liasse import MAPPING, MAPPING_N1

SEUIL = 0.72          # similarité minimale pour proposer une ligne
MAX_CANDIDATS = 4
LINE_TOLERANCE = 3    # écart vertical (pt) entre deux mots d'une même ligne

# Intitulés supplémentaires, tels qu'on les trouve dans une plaquette ou un mémorandum
SYNONYMES: dict[str, list[str]] = {
    "PRIX": ["prix de cession", "prix d'acquisition", "prix de vente", "valeur des titres"],
    "WACC": ["coût moyen pondéré du capital", "taux d'actualisation", "coût du capital"],
    "FCF_PREV": ["flux de trésorerie prévisionnels", "free cash flow", "flux de trésorerie disponibles", "prévisionnel"],
    "CB": ["redevances de crédit-bail", "crédit-bail mobilier", "crédit-bail immobilier"],
    "EFF": ["effectif moyen", "effectif moyen du personnel", "nombre de salariés"],
    "CAPEX": ["acquisitions d'immobilisations", "acquisitions créations apports", "investissements de l'exercice"],
    "DIV": ["dividendes", "dividendes distribués", "distribution de dividendes"],
    "ACTIF_1AN": ["créances à un an au plus", "état des échéances des créances"],
    "DETTES_1AN": ["dettes à un an au plus", "état des échéances des dettes"],
    "EBE": ["excédent brut d'exploitation"],
}
# Explication quand une donnée ne figure normalement pas dans un bilan
HORS_BILAN: dict[str, str] = {
    "PRIX": "Le prix d'acquisition ne figure pas dans un bilan : il se trouve dans le mémorandum du cédant.",
    "WACC": "Le WACC n'est pas une donnée comptable : c'est une hypothèse à fixer avec le porteur du projet.",
    "FCF_PREV": "Les flux prévisionnels ne figurent pas dans un bilan : ils viennent du plan d'affaires du repreneur.",
}

_LIASSE_LABELS = {
    **{code: label for code, (_, label) in ex.ACTIF.items()},
    **ex.PASSIF, **ex.COMPTE_RESULTAT, **ex.COMPTE_RESULTAT_SUITE,
    **{code: label for codes in ex.ANNEXES.values() for code, label in codes.items()},
}


def normaliser(text: str) -> str:
    """Minuscules, sans accents ni ponctuation : « Chiffre d'affaires nets* » -> « chiffre d affaires nets »."""
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z]+", text))


def composition(key: str) -> list[str]:
    """Lignes de liasse additionnées pour obtenir la donnée, quand il y en a plusieurs (ex. les stocks)."""
    base = MAPPING_N1.get(key, key)
    codes = MAPPING[base][2] if base in MAPPING else ()
    return [_LIASSE_LABELS[c] for c in codes] if len(codes) > 1 else []


def intitules(key: str) -> tuple[list[str], bool]:
    """Intitulés à rechercher pour une donnée, et True si elle porte sur l'exercice précédent (colonne N-1)."""
    n1 = key in MAPPING_N1
    base = MAPPING_N1.get(key, key)
    labels = list(SYNONYMES.get(base, []))
    if base in FIELDS:
        labels.append(FIELDS[base].label)
    if base in AGGREGATES:
        labels.append(AGGREGATES[base].label)
    if base in MAPPING:  # intitulés officiels des lignes de liasse
        labels += [_LIASSE_LABELS[code] for code in MAPPING[base][2]]
    cleaned = []
    for label in labels:
        label = re.sub(r"\(.*?\)", " ", label).split(" - ")[0]
        norm = normaliser(label)
        if norm and norm not in cleaned:
            cleaned.append(norm)
    return cleaned, n1


def lire_lignes(pdf_path: str) -> list[dict]:
    """Lignes de texte du PDF : page, position verticale relative et mots (x_min, x_max, texte)."""
    xhtml = subprocess.run(["pdftotext", "-bbox", pdf_path, "-"], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    lines = []
    for number, page in enumerate(xhtml.split("<page ")[1:], start=1):
        height = float(m.group(1)) if (m := re.search(r'height="([\d.]+)"', page)) else 842.0
        words = sorted(
            ((float(y0) + float(y1)) / 2, float(x0), float(x1), html.unescape(t))
            for x0, y0, x1, y1, t in ex.WORD_RE.findall(page)
        )
        current: list[tuple] = []
        for word in words:
            if current and abs(word[0] - current[-1][0]) > LINE_TOLERANCE:
                lines.append({"page": number, "y": current[0][0] / height, "words": sorted(current, key=lambda w: w[1])})
                current = []
            current.append(word)
        if current:
            lines.append({"page": number, "y": current[0][0] / height, "words": sorted(current, key=lambda w: w[1])})
    return lines


def _montants(words: list[tuple], after_x: float) -> list[int]:
    """Montants à droite de l'intitulé ; les groupes de milliers séparés par une espace sont recollés."""
    numbers: list[dict] = []
    for _, x0, x1, text in words:
        if x0 < after_x or not ex.NUMBER_RE.match(text):
            continue
        if text.startswith("(") and len(text) <= 4:  # renvoi de bas de page « (3) », pas un montant
            continue
        digits = text.strip("()-")
        if numbers and len(digits) == 3 and x0 - numbers[-1]["x1"] < ex.THOUSANDS_GAP:
            numbers[-1]["digits"] += digits
            numbers[-1]["x1"] = x1
        else:
            numbers.append({"digits": digits, "x1": x1, "neg": text[0] in "(-"})
    return [-int(n["digits"]) if n["neg"] else int(n["digits"]) for n in numbers][:4]


def _meilleure_fenetre(line: dict, query: str) -> tuple[float, float]:
    """(similarité, x de fin de l'intitulé) de la fenêtre de mots de la ligne la plus proche de `query`."""
    tokens = [(normaliser(w[3]), w[2]) for w in line["words"]]
    tokens = [(t, x1) for t, x1 in tokens if t]
    size = len(query.split())
    label = " ".join(t for t, _ in tokens)
    best = (0.0, 0.0)
    for n in {max(1, size - 1), size, size + 1}:
        for i in range(max(1, len(tokens) - n + 1)):
            window = tokens[i:i + n]
            if not window:
                continue
            score = Levenshtein.normalized_similarity(query, " ".join(t for t, _ in window))
            # une ligne qui ne contient que l'intitulé (« Marchandises 34 000 ») passe avant une ligne
            # qui le contient parmi d'autres mots (« Ventes de marchandises »)
            score = 0.7 * score + 0.3 * Levenshtein.normalized_similarity(query, label)
            if score > best[0]:
                best = (score, window[-1][1])
    return best


def localiser(pdf_path: str, key: str) -> dict:
    """Passages du PDF qui ressemblent le plus aux intitulés de la donnée `key`."""
    queries, n1 = intitules(key)
    parts = composition(key)
    candidates = []
    for line in lire_lignes(pdf_path):
        score, end_x, matched = 0.0, 0.0, ""
        for query in queries:
            s, x = _meilleure_fenetre(line, query)
            if s > score:
                score, end_x, matched = s, x, query
        if score >= SEUIL:
            candidates.append({
                "page": line["page"],
                "position": "haut" if line["y"] < 0.33 else "milieu" if line["y"] < 0.66 else "bas",
                "texte": " ".join(w[3] for w in line["words"])[:160],
                "score": round(score, 3),
                "intitule": matched,
                "montants": _montants(line["words"], end_x),
            })
    # une ligne avec des montants est plus utile qu'un titre : à similarité proche, elle passe devant
    candidates.sort(key=lambda c: (-(c["score"] + (0.05 if c["montants"] else 0)), c["page"]))
    return {
        "key": key,
        "n1": n1,
        "recherche": queries,
        "hors_bilan": HORS_BILAN.get(key),
        "composition": parts,
        "candidats": candidates[:MAX_CANDIDATS + len(parts)],
    }
