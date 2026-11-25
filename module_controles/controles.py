"""Contrôles comptables d'une liasse fiscale extraite par module_extraction.

Les montants de la liasse sont arrondis à l'euro ligne par ligne : une égalité entre k montants peut donc être
fausse de k × 0,5 € sans erreur de lecture (ENTREPRISE-A 2023, ligne AT : 58 358 − 26 279 est imprimé 32 078).
La tolérance d'un contrôle est de TOLERANCE_PAR_MONTANT € par montant comparé, total compris.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from module_ratios.model import CheckResult

TOLERANCE_PAR_MONTANT = 0.5

# Une ligne de la liasse : "section.colonne:code", ex. "actif.net:CO", "passif:DL" (colonne "valeur" par défaut)
Ligne = str

# ---------------------------------------------------------------------------------------------------------------
# Régime réel normal (2050 à 2053, 2058-C)
# (identifiant, description, total, [(signe, ligne)...]) : total = somme signée des lignes
# ---------------------------------------------------------------------------------------------------------------
_IMMOBILISATIONS = ["AB", "CX", "AF", "AH", "AJ", "AL", "AN", "AP", "AR", "AT", "AV", "AX", "CS", "CU", "BB", "BD",
                    "BF", "BH"]
_ACTIF_CIRCULANT = ["BL", "BN", "BP", "BR", "BT", "BV", "BX", "BZ", "CB", "CD", "CF", "CH"]


def _plus(section: str, codes: Iterable[str]) -> list[tuple[int, Ligne]]:
    return [(1, f"{section}:{c}") for c in codes]


SOMMES_NORMAL: list[tuple[str, str, Ligne, list[tuple[int, Ligne]]]] = [
    *[(f"actif_{col}_immobilise", f"Total de l'actif immobilisé ({col})", f"actif.{col}:BJ",
       _plus(f"actif.{col}", _IMMOBILISATIONS)) for col in ("brut", "net")],
    *[(f"actif_{col}_circulant", f"Total de l'actif circulant ({col})", f"actif.{col}:CJ",
       _plus(f"actif.{col}", _ACTIF_CIRCULANT)) for col in ("brut", "net")],
    *[(f"actif_{col}_total", f"Total général de l'actif ({col})", f"actif.{col}:CO",
       _plus(f"actif.{col}", ["AA", "BJ", "CJ", "CW", "CM", "CN"])) for col in ("brut", "net")],
    ("capitaux_propres", "Total des capitaux propres", "passif:DL",
     _plus("passif", ["DA", "DB", "DC", "DD", "DE", "DF", "DG", "DH", "DI", "DJ", "DK"])),
    ("autres_fonds_propres", "Total des autres fonds propres", "passif:DO", _plus("passif", ["DM", "DN"])),
    ("provisions", "Total des provisions pour risques et charges", "passif:DR", _plus("passif", ["DP", "DQ"])),
    ("dettes", "Total des dettes", "passif:EC",
     _plus("passif", ["DS", "DT", "DU", "DV", "DW", "DX", "DY", "DZ", "EA", "EB"])),
    ("passif_total", "Total général du passif", "passif:EE", _plus("passif", ["DL", "DO", "DR", "EC", "ED"])),
    ("chiffre_affaires", "Chiffre d'affaires net", "compte_resultat:FL", _plus("compte_resultat", ["FC", "FF", "FI"])),
    ("produits_exploitation", "Total des produits d'exploitation", "compte_resultat:FR",
     _plus("compte_resultat", ["FL", "FM", "FN", "FO", "FP", "FQ"])),
    ("charges_exploitation", "Total des charges d'exploitation", "compte_resultat:GF",
     _plus("compte_resultat", ["FS", "FT", "FU", "FV", "FW", "FX", "FY", "FZ", "GA", "GB", "GC", "GD", "GE"])),
    ("resultat_exploitation", "Résultat d'exploitation", "compte_resultat:GG",
     [(1, "compte_resultat:FR"), (-1, "compte_resultat:GF")]),
    ("produits_financiers", "Total des produits financiers", "compte_resultat:GP",
     _plus("compte_resultat", ["GJ", "GK", "GL", "GM", "GN", "GO"])),
    ("charges_financieres", "Total des charges financières", "compte_resultat:GU",
     _plus("compte_resultat", ["GQ", "GR", "GS", "GT"])),
    ("resultat_financier", "Résultat financier", "compte_resultat:GV",
     [(1, "compte_resultat:GP"), (-1, "compte_resultat:GU")]),
    ("resultat_courant", "Résultat courant avant impôts", "compte_resultat:GW",
     [(1, "compte_resultat:GG"), (1, "compte_resultat:GH"), (-1, "compte_resultat:GI"), (1, "compte_resultat:GV")]),
    ("resultat_exceptionnel", "Résultat exceptionnel", "compte_resultat:HI",
     [(1, "compte_resultat:HD"), (-1, "compte_resultat:HH")]),
    ("resultat_net", "Résultat net", "compte_resultat:HN",
     [(1, "compte_resultat:GW"), (1, "compte_resultat:HI"), (-1, "compte_resultat:HJ"), (-1, "compte_resultat:HK")]),
    ("produits_moins_charges", "Résultat net = total des produits − total des charges", "compte_resultat:HN",
     [(1, "compte_resultat:HL"), (-1, "compte_resultat:HM")]),
    ("affectation_origines", "Total des origines du résultat à affecter (2058-C)", "annexes:ØF",
     _plus("annexes", ["ØC", "ØD", "ØE"])),
    ("affectation_equilibre", "Origines = affectations du résultat (2058-C)", "annexes:ØF",
     _plus("annexes", ["ZB", "ZD", "ZE", "ZF", "ZG"])),
]

EGALITES_NORMAL: list[tuple[str, str, Ligne, Ligne]] = [
    ("bilan_equilibre", "Total actif = total passif", "actif.net:CO", "passif:EE"),
    ("resultat_bilan", "Résultat du compte de résultat = résultat inscrit au bilan", "compte_resultat:HN", "passif:DI"),
]

# Régime simplifié (2033-A / B) : seules les égalités sûres
EGALITES_SIMPLIFIE: list[tuple[str, str, Ligne, Ligne]] = [
    ("bilan_equilibre", "Total actif = total passif", "actif.net:110", "passif:180"),
    ("resultat_bilan", "Résultat du compte de résultat = résultat inscrit au bilan", "compte_resultat:310",
     "passif:136"),
]


# ---------------------------------------------------------------------------------------------------------------
# Lecture des lignes et mise en forme
# ---------------------------------------------------------------------------------------------------------------
def _valeur(bilan: Mapping[str, Any], ligne: Ligne) -> float | None:
    section, code = ligne.split(":")
    section, _, colonne = section.partition(".")
    return bilan.get(section, {}).get(code, {}).get(colonne or "valeur")


def _code(ligne: Ligne) -> str:
    return ligne.split(":")[1]


def _euros(x: float) -> str:
    return f"{x:,.0f} €".replace(",", " ").replace("-", "−")


def _tolerance(nb_montants: int) -> float:
    return nb_montants * TOLERANCE_PAR_MONTANT


def _comparer(id_: str, description: str, attendu_lib: str, attendu: float | None, calcule_lib: str,
              calcule: float | None, nb_montants: int, niveau: str = "error") -> CheckResult:
    if attendu is None or calcule is None:
        return CheckResult(id_, description, None, "contrôle impossible : montant absent de l'extraction", niveau)
    ecart = attendu - calcule
    ok = abs(ecart) <= _tolerance(nb_montants)
    detail = f"{attendu_lib} = {_euros(attendu)}, {calcule_lib} = {_euros(calcule)}"
    if not ok:
        detail += f", écart {_euros(ecart)}"
    return CheckResult(id_, description, ok, detail, niveau)


def _somme(bilan, id_, description, total, termes) -> CheckResult:
    valeurs = [_valeur(bilan, ligne) for _, ligne in termes]
    calcule = None if None in valeurs else sum(s * v for (s, _), v in zip(termes, valeurs))
    lignes = " ".join(("+ " if s > 0 else "− ") + _code(ligne) for s, ligne in termes).removeprefix("+ ")
    return _comparer(id_, description, _code(total), _valeur(bilan, total), lignes, calcule, len(termes) + 1)


def _egalite(bilan, id_, description, gauche, droite) -> CheckResult:
    return _comparer(id_, description, _code(gauche), _valeur(bilan, gauche), _code(droite), _valeur(bilan, droite), 2)


# ---------------------------------------------------------------------------------------------------------------
# Contrôles
# ---------------------------------------------------------------------------------------------------------------
def _controles_internes(bilan: Mapping[str, Any]) -> list[CheckResult]:
    if bilan.get("regime", "normal") == "simplifie":
        return [_egalite(bilan, *e) for e in EGALITES_SIMPLIFIE]
    resultats = [_egalite(bilan, *e) for e in EGALITES_NORMAL]
    resultats += [_somme(bilan, *s) for s in SOMMES_NORMAL]
    # chaque ligne de l'actif : brut − amortissements = net
    ecarts = []
    for code, ligne in bilan.get("actif", {}).items():
        brut, amort, net = ligne.get("brut"), ligne.get("amort"), ligne.get("net")
        if None not in (brut, amort, net) and abs(brut - amort - net) > _tolerance(3):
            ecarts.append(f"{code} : {_euros(brut)} − {_euros(amort)} ≠ {_euros(net)}")
    resultats.append(CheckResult("actif_brut_amort_net", "Actif : brut − amortissements = net", not ecarts,
                                 "; ".join(ecarts) or "toutes les lignes de l'actif sont cohérentes"))
    return resultats


def _controles_n1(bilan: Mapping[str, Any], precedent: Mapping[str, Any]) -> list[CheckResult]:
    """Cohérence entre la liasse N et celle de l'exercice précédent."""
    an_n, an_p = bilan.get("exercice"), precedent.get("exercice")
    resultats = [_doublon(bilan, precedent)]
    if "simplifie" in (bilan.get("regime", "normal"), precedent.get("regime", "normal")):
        return resultats
    # le 2058-C de la liasse N reprend le résultat et le report à nouveau de l'exercice N-1
    resultats.append(_comparer(
        "n1_resultat", f"Résultat {an_p} repris au 2058-C {an_n} = résultat de la liasse {an_p}",
        f"ØD ({an_n})", _valeur(bilan, "annexes:ØD"), f"HN ({an_p})", _valeur(precedent, "compte_resultat:HN"), 2,
        "warning"))
    resultats.append(_comparer(
        "n1_report_a_nouveau", f"Report à nouveau {an_p} repris au 2058-C {an_n} = report à nouveau du bilan {an_p}",
        f"ØC ({an_n})", _valeur(bilan, "annexes:ØC"), f"DH ({an_p})", _valeur(precedent, "passif:DH"), 2, "warning"))
    # capitaux propres hors capital, primes, réévaluation, subventions et provisions réglementées :
    # ils varient du résultat N, moins ce qui a été distribué sur le résultat N-1 (dividendes, autres répartitions)
    hors = ["DA", "DB", "DC", "DJ", "DK"]

    def reserves(b):
        valeurs = [_valeur(b, f"passif:{c}") for c in ["DL", *hors]]
        return None if None in valeurs else valeurs[0] - sum(valeurs[1:])

    r_n, r_p = reserves(bilan), reserves(precedent)
    termes = [_valeur(bilan, "passif:DI"), _valeur(bilan, "annexes:ZE"), _valeur(bilan, "annexes:ZF")]
    attendu = None if r_p is None or None in termes else r_p + termes[0] - termes[1] - termes[2]
    resultats.append(_comparer(
        "n1_capitaux_propres",
        f"Capitaux propres {an_n} = capitaux propres {an_p} + résultat {an_n} − distributions "
        "(hors capital, primes, subventions et provisions réglementées)",
        f"réserves et résultat {an_n}", r_n, f"{an_p} + résultat − dividendes", attendu, 2 * (len(hors) + 1) + 3,
        "warning"))
    return resultats


def _doublon(bilan: Mapping[str, Any], autre: Mapping[str, Any]) -> CheckResult:
    """Deux liasses aux montants identiques : le même document importé sous deux exercices."""
    lignes = ["compte_resultat:FL", "compte_resultat:HN", "actif.net:CO", "passif:EE", "passif:DL"]
    a = [_valeur(bilan, ligne) for ligne in lignes]
    b = [_valeur(autre, ligne) for ligne in lignes]
    description = f"Liasses {bilan.get('exercice')} et {autre.get('exercice')} différentes (pas de doublon)"
    if None in a or None in b or not any(a):
        return CheckResult("doublon_n1", description, None, "contrôle impossible : montants absents")
    identique = a == b
    detail = ("chiffre d'affaires, résultat, total du bilan et capitaux propres identiques : "
              "le même document a probablement été importé deux fois") if identique else "montants différents"
    return CheckResult("doublon_n1", description, not identique, detail)


def controler(bilan: Mapping[str, Any], precedent: Mapping[str, Any] | None = None) -> list[CheckResult]:
    """Contrôles d'une liasse, et de sa cohérence avec la liasse de l'exercice précédent si elle est fournie."""
    resultats = _controles_internes(bilan)
    if precedent is not None:
        resultats += _controles_n1(bilan, precedent)
    return resultats


def controler_ensemble(bilans: Iterable[Mapping[str, Any]]) -> list[CheckResult]:
    """Doublons dans un lot de liasses : deux liasses de la même entreprise pour le même exercice."""
    vus: dict[tuple, Mapping[str, Any]] = {}
    resultats = []
    for b in bilans:
        cle = (b.get("siret"), b.get("date_cloture"))
        if None in cle:
            continue
        if cle in vus:
            resultats.append(CheckResult(
                "doublon_exercice", "Une seule liasse par exercice", False,
                f"{vus[cle].get('fichier')} et {b.get('fichier')} : même SIRET {cle[0]}, même clôture {cle[1]}"))
        else:
            vus[cle] = b
    return resultats
