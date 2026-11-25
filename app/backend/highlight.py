"""Montrer une donnée dans son PDF : page rendue en image et rectangles à surligner (montant, code, intitulé).

Les positions viennent de `pdftotext -bbox` (en points, origine en haut à gauche) ; l'interface les convertit
en pourcentages de la page pour les poser sur l'image, quelle que soit sa taille d'affichage.
"""
from __future__ import annotations

import html
import re
import subprocess
import tempfile
from pathlib import Path

from module_extraction import extract as ex
from module_ratios import AGGREGATES
from module_ratios.liasse import MAPPING, MAPPING_N1

PAGE_RE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', re.S)
WORD_RE = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
ROW_TOLERANCE = 4   # écart vertical (pt) entre un code et les mots de sa ligne
GAP = 4             # écart horizontal (pt) entre deux groupes de chiffres d'un même montant
RESOLUTION = 110    # dpi de l'image de page

_LABELS = {
    **{code: label for code, (_, label) in ex.ACTIF.items()},
    **ex.PASSIF, **ex.COMPTE_RESULTAT, **ex.COMPTE_RESULTAT_SUITE,
    **{code: label for codes in ex.ANNEXES.values() for code, label in codes.items()},
}
_FORMS = ex.code_forms()
_CODES = set(_LABELS) | {a for a, _ in ex.ACTIF.values() if a}


class HighlightError(Exception):
    pass


def lire_page(pdf_path: str, page: int) -> tuple[float, float, list[tuple[float, float, float, float, str]]]:
    """(largeur, hauteur, mots) d'une page (1-based) ; chaque mot : (x0, y0, x1, y1, texte)."""
    out = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf_path, "-"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    m = PAGE_RE.search(out)
    if not m:
        raise HighlightError(f"Page {page} introuvable dans le PDF.")
    words = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in WORD_RE.findall(m.group(3))]
    return float(m.group(1)), float(m.group(2)), words


def rendre_page(pdf_path: str, page: int) -> bytes:
    """Image PNG d'une page (1-based)."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "page"
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", str(RESOLUTION), "-png", "-singlefile",
                        pdf_path, str(root)], capture_output=True, check=True)
        out = root.with_suffix(".png")
        return out.read_bytes() if out.is_file() else b""


def _box(words) -> dict:
    return {"x0": min(w[0] for w in words), "y0": min(w[1] for w in words),
            "x1": max(w[2] for w in words), "y1": max(w[3] for w in words)}


def _ligne(words, code: str):
    """Mot du code (le plus à droite : un code peut aussi apparaître dans un intitulé) et mots de sa ligne."""
    candidates = [w for w in words if w[4] == code]
    if not candidates:
        return None, []
    cw = max(candidates, key=lambda w: w[0])
    yc = (cw[1] + cw[3]) / 2
    return cw, sorted((w for w in words if abs((w[1] + w[3]) / 2 - yc) < ROW_TOLERANCE), key=lambda w: w[0])


def _montants(row, code_word) -> list[dict]:
    """Montants à droite du code, jusqu'au code suivant : [{box, value}] (mêmes règles que l'extraction)."""
    codes = _CODES
    groups: list[dict] = []
    for w in row:
        if w[0] <= code_word[2]:
            continue
        if w[4] in codes:
            break
        if not ex.NUMBER_RE.match(w[4]):
            continue
        digits = w[4].strip("()-")
        last = groups[-1] if groups else None
        if last and len(digits.split(",")[0]) == 3 and "," not in last["digits"] and w[0] - last["words"][-1][2] < GAP:
            last["digits"] += digits
            last["words"].append(w)
        else:
            groups.append({"digits": digits, "words": [w]})
    return [{"box": _box(g["words"]), "value": abs(ex.parse_number(g["digits"]))} for g in groups]


def _cibles(key: str) -> tuple[str, str, tuple[str, ...]]:
    """(section, colonne, codes) d'une donnée ; une donnée *_N1 se lit comme sa donnée N dans le PDF précédent."""
    source = MAPPING_N1.get(key, key)
    if source in AGGREGATES or source not in MAPPING:
        raise HighlightError("Cette donnée est calculée : elle ne se lit pas directement dans le PDF.")
    return MAPPING[source]


def surligner(pdf_path: str, bilan: dict, key: str | None = None, section: str | None = None,
              code: str | None = None, column: str | None = None) -> dict:
    """Page à afficher et rectangles à surligner, pour une donnée (`key`) ou une ligne de la liasse (`section`, `code`)."""
    if key:
        section, column, codes = _cibles(key)
    elif section and code:
        codes = (code,)
        column = column or ("net" if section == "actif" else "valeur")
    else:
        raise HighlightError("Donnée ou ligne de liasse manquante.")

    lines = []
    page = None
    for c in codes:
        line = bilan.get(section, {}).get(c)
        if line is None:
            continue
        page = page or line.get("page") or bilan.get("pages", {}).get(_FORMS.get((section, c)))
        lines.append((c, line))
    if not page:
        raise HighlightError("La page de cette donnée n'est pas connue.")

    width, height, words = lire_page(pdf_path, page)
    boxes = []
    for c, line in lines:
        if (line.get("page") or page) != page:
            continue  # une somme de lignes sur plusieurs pages : on montre la première page
        code_word, row = _ligne(words, c)
        if code_word is None:
            continue
        # le libellé est à gauche du code, sur la même ligne
        # (on s'arrête au premier montant ou au premier autre code : d'autres colonnes peuvent précéder le code)
        label_words = []
        for w in row:
            if w[2] > code_word[0] or w[4] in _CODES or ex.NUMBER_RE.match(w[4]):
                break
            if w[4].strip():
                label_words.append(w)
        if label_words:
            boxes.append({**_box(label_words), "kind": "label", "code": c})
        boxes.append({**_box([code_word]), "kind": "code", "code": c})
        # au bilan actif, l'amortissement et le net sont sur la ligne du second code (AC pour AB...)
        value_code = c
        if section == "actif" and column in ("amort", "net"):
            value_code = ex.ACTIF.get(c, (None,))[0] or c
        vword, vrow = _ligne(words, value_code) if value_code != c else (code_word, row)
        montants = _montants(vrow, vword) if vword else []
        target = line.get(column)
        hits = [m for m in montants if target is not None and m["value"] == abs(target)]
        for m in hits or montants:
            boxes.append({**m["box"], "kind": "value", "code": c})

    return {
        "page": page, "width": width, "height": height, "boxes": boxes,
        "codes": [{"code": c, "label": line.get("label") or _LABELS.get(c), "value": line.get(column)} for c, line in lines],
        "form": _FORMS.get((section, codes[0])),
    }


def pdf_path(pdf_dir: Path, pdf_file: str) -> str:
    path = pdf_dir / pdf_file
    if not path.is_file():
        raise HighlightError("Le PDF de cet exercice est introuvable sur le disque.")
    return str(path)
