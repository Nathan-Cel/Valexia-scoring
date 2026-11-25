"""Confidence Score : à quel point peut-on se fier au VALEXIA score d'un exercice ?

Quatre dimensions (pondérations proposées par M. Akbi, à tester) :
  - complétude (35 %)                : part du poids des ratios réellement calculés (l'ancien « indice de confiance ») ;
  - fiabilité de l'extraction (25 %) : part des données de la liasse lues dans le PDF (ni absentes, ni saisies à la main) ;
  - cohérence comptable (25 %)       : part des contrôles comptables réussis (bilan équilibré, résultat identique...) ;
  - actualité (15 %)                 : nombre d'exercices disponibles, durée de 12 mois, ancienneté de la clôture.

Une donnée critique manquante ou un contrôle bloquant en échec suspend la recommandation.
Fonctions pures, sans accès à la base ni au PDF : testées dans tests/test_confiance.py.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from datetime import date

VERSION = "0.1.0"

POIDS = {"completude": 35, "fiabilite": 25, "coherence": 25, "actualite": 15}

# (score minimal, niveau, libellé), du meilleur au moins bon
NIVEAUX = [
    (0.90, "elevee", "Confiance élevée"),
    (0.75, "satisfaisante", "Confiance satisfaisante"),
    (0.60, "indicative", "Analyse indicative"),
    (0.0, "insuffisante", "Données insuffisantes"),
]

# Sans ces données, le diagnostic n'a pas de sens : la recommandation est suspendue.
DONNEES_CRITIQUES = {"CA": "chiffre d'affaires", "RN": "résultat net", "CP": "capitaux propres"}

EXERCICES_ATTENDUS = 3
ANCIENNETE_MAX_MOIS = 18      # au-delà, les comptes sont jugés anciens
TOLERANCE = 1.0               # écart (€) toléré par les contrôles d'égalité (arrondis de la liasse)


@dataclass
class Controle:
    id: str
    libelle: str
    statut: str            # "ok", "echec", "non_verifiable"
    detail: str
    bloquant: bool = False


@dataclass
class Confiance:
    score: float                       # 0-1
    niveau: str
    libelle: str
    dimensions: dict[str, float]       # 0-1 par dimension
    poids: dict[str, int]
    controles: list[Controle]
    bloquants: list[str]               # raisons de suspendre la recommandation
    remarques: list[str] = field(default_factory=list)
    version: str = VERSION

    def to_dict(self) -> dict:
        return asdict(self)


def _valeur(bilan: Mapping, section: str, code: str, colonne: str = "valeur"):
    return (bilan.get(section, {}).get(code) or {}).get(colonne)


def _egalite(id_: str, libelle: str, a, b, nom_a: str, nom_b: str, bloquant: bool = False) -> Controle:
    if a is None or b is None:
        return Controle(id_, libelle, "non_verifiable", f"{nom_a} ou {nom_b} non lu.", bloquant)
    if abs(a - b) <= TOLERANCE:
        return Controle(id_, libelle, "ok", f"{nom_a} = {nom_b} = {a:,.0f} €".replace(",", " "), bloquant)
    return Controle(id_, libelle, "echec", f"{nom_a} = {a:,.0f} € mais {nom_b} = {b:,.0f} € (écart {a - b:,.0f} €)"
                    .replace(",", " "), bloquant)


def controles_comptables(bilan: Mapping) -> list[Controle]:
    """Contrôles de cohérence interne d'une liasse 2050-2053."""
    controles = [
        _egalite("bilan_equilibre", "Bilan équilibré (total actif = total passif)",
                 _valeur(bilan, "actif", "CO", "net"), _valeur(bilan, "passif", "EE"),
                 "total actif", "total passif", bloquant=True),
        _egalite("resultat", "Résultat identique au bilan et au compte de résultat",
                 _valeur(bilan, "passif", "DI"), _valeur(bilan, "compte_resultat", "HN"),
                 "résultat au bilan (DI)", "résultat au compte de résultat (HN)"),
    ]
    parts = [_valeur(bilan, "compte_resultat", c) for c in ("FC", "FF", "FI")]
    controles.append(_egalite("chiffre_affaires", "Chiffre d'affaires = ventes + production vendue",
                              None if any(p is None for p in parts) else sum(parts),
                              _valeur(bilan, "compte_resultat", "FL"), "FC + FF + FI", "chiffre d'affaires (FL)"))
    return controles


def controles_depuis(resultats) -> list[Controle]:
    """Convertit les contrôles de module_controles (SCRUM-92) : un contrôle de niveau « error » (extraction
    probablement fausse) qui échoue est bloquant ; un « warning » baisse la cohérence sans bloquer."""
    statut = {True: "ok", False: "echec", None: "non_verifiable"}
    return [Controle(r.id, r.description, statut[r.passed], r.detail, bloquant=r.niveau == "error") for r in resultats]


def fiabilite_extraction(donnees: Mapping[str, Mapping]) -> tuple[float, list[str]]:
    """Part des données issues de la liasse réellement lues dans le PDF (ni absentes, ni saisies à la main)."""
    liasse = {k: d for k, d in donnees.items() if d.get("code") or d.get("note") == "Saisi à la main"}
    if not liasse:
        return 0.0, ["Aucune donnée lue dans la liasse."]
    manuelles = [k for k, d in liasse.items() if d.get("note") == "Saisi à la main"]
    absentes = [k for k, d in liasse.items() if d.get("value") is None]
    remarques = []
    if manuelles:
        remarques.append(f"{len(manuelles)} donnée(s) saisie(s) à la main.")
    if absentes:
        remarques.append(f"{len(absentes)} donnée(s) de la liasse non lue(s).")
    return (len(liasse) - len(manuelles) - len(absentes)) / len(liasse), remarques


def actualite(nb_exercices: int, duree_mois: int | None, date_cloture: str | None,
              aujourd_hui: date | None = None) -> tuple[float, list[str]]:
    """Nombre d'exercices (sur 3 attendus), durée de 12 mois et ancienneté de la clôture."""
    remarques = []
    couverture = min(nb_exercices, EXERCICES_ATTENDUS) / EXERCICES_ATTENDUS
    if nb_exercices < EXERCICES_ATTENDUS:
        remarques.append(f"{nb_exercices} exercice(s) sur les {EXERCICES_ATTENDUS} attendus.")
    duree = 1.0
    if duree_mois is None:
        duree = 0.5
        remarques.append("Durée de l'exercice illisible.")
    elif duree_mois != 12:
        duree = 0.5
        remarques.append(f"Exercice de {duree_mois} mois : non comparable à une année pleine.")
    recence = 0.5
    if date_cloture:
        y, m, _ = (int(x) for x in date_cloture.split("-"))
        ref = aujourd_hui or date.today()
        age = (ref.year - y) * 12 + ref.month - m
        recence = 1.0 if age <= ANCIENNETE_MAX_MOIS else max(0.0, 1 - (age - ANCIENNETE_MAX_MOIS) / 12)
        if age > ANCIENNETE_MAX_MOIS:
            remarques.append(f"Comptes clos il y a {age} mois.")
    else:
        remarques.append("Date de clôture inconnue.")
    return 0.5 * couverture + 0.25 * duree + 0.25 * recence, remarques


def niveau(score: float) -> tuple[str, str]:
    for minimum, code, libelle in NIVEAUX:
        if score >= minimum - 1e-9:
            return code, libelle
    return NIVEAUX[-1][1], NIVEAUX[-1][2]


def evaluer_confiance(completude: float, donnees: Mapping[str, Mapping], bilan: Mapping, nb_exercices: int,
                      aujourd_hui: date | None = None, controles: list[Controle] | None = None) -> Confiance:
    """Confidence Score d'un exercice.

    completude   : part du poids des ratios calculés (ScoreResult.confiance de module_score)
    donnees      : données d'entrée des ratios {clé: {value, code, note...}} (donnees_depuis_liasse + saisies)
    bilan        : liasse extraite de l'exercice
    nb_exercices : nombre d'exercices disponibles pour l'entreprise
    controles    : contrôles comptables déjà faits (module_controles, via controles_depuis) ; à défaut, les trois
                   contrôles de base de controles_comptables
    """
    if controles is None:
        controles = controles_comptables(bilan)
    verifiables = [c for c in controles if c.statut != "non_verifiable"]
    coherence = (sum(c.statut == "ok" for c in verifiables) / len(verifiables)) if verifiables else 0.0
    fiab, rem_fiab = fiabilite_extraction(donnees)
    actu, rem_actu = actualite(nb_exercices, bilan.get("duree_mois"), bilan.get("date_cloture"), aujourd_hui)

    dimensions = {"completude": max(0.0, min(1.0, completude)), "fiabilite": fiab, "coherence": coherence,
                  "actualite": actu}
    score = sum(POIDS[k] * v for k, v in dimensions.items()) / sum(POIDS.values())

    bloquants = [f"{c.libelle} : {c.detail}" for c in controles if c.bloquant and c.statut == "echec"]
    for key, label in DONNEES_CRITIQUES.items():
        if (donnees.get(key) or {}).get("value") is None:
            bloquants.append(f"Donnée critique manquante : {label}.")
    if not verifiables:
        rem_fiab.append("Aucun contrôle comptable n'a pu être vérifié.")

    code, libelle = niveau(score)
    return Confiance(score=round(score, 3), niveau=code, libelle=libelle,
                     dimensions={k: round(v, 3) for k, v in dimensions.items()}, poids=dict(POIDS),
                     controles=controles, bloquants=bloquants, remarques=rem_fiab + rem_actu)
