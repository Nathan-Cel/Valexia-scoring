"""Calcul du VALEXIA score à partir des résultats de module_ratios.calculer_tout."""
from __future__ import annotations

import operator
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field

from module_ratios import RATIOS, RatioResult, Status

from . import config

_OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}


@dataclass
class NoteRatio:
    id: str
    nom: str
    famille: int
    priorite: str
    valeur: float | None
    note: float | None      # None : ratio hors score ou non calculé
    statut: str             # "notée", "hors score", "manquant", "non significatif (note imposée)", "non significatif"


@dataclass
class NoteFamille:
    numero: int
    nom: str
    poids: float
    note: float | None      # None : aucun ratio P1 calculé dans la famille
    ratios_notes: int
    ratios_notables: int


@dataclass
class ScoreResult:
    score: float | None
    classe: str | None
    appreciation: str | None          # Excellent / Bon / Moyen / Fragile / Critique
    confiance: float                  # part du poids total réellement calculée (0-1)
    indicatif: bool                   # True si confiance < SEUIL_CONFIANCE
    score_avant_plafond: float | None
    plafonds_appliques: list[str]
    note_prix: float | None           # None si le prix d'acquisition n'est pas renseigné
    recommandation: str
    familles: list[NoteFamille]
    ratios: list[NoteRatio] = field(repr=False)
    version: str = config.VERSION
    ponderation: str = config.PONDERATION_ACTIVE   # jeu de poids des familles utilisé ("personnalisée" sinon)

    def to_dict(self) -> dict:
        return asdict(self)


def _numero_famille(ratio_id: str) -> int:
    return int(RATIOS[ratio_id].family.split(".")[0])


def noter_ratio(ratio_id: str, res: RatioResult) -> tuple[float | None, str]:
    """Note 0-100 d'un ratio et son statut."""
    bornes = config.BORNES.get(ratio_id)
    if bornes is None:
        return None, "hors score"
    if res.status is Status.MISSING:
        return None, "manquant"
    if res.status is Status.NOT_SIGNIFICANT:
        if ratio_id in config.NOTE_SI_NON_SIGNIFICATIF:
            return float(config.NOTE_SI_NON_SIGNIFICATIF[ratio_id]), "non significatif (note imposée)"
        return None, "non significatif"
    x = res.value
    if bornes == "signe":
        return (100.0 if x > 0 else 0.0), "notée"
    x0, x100 = bornes
    t = (x - x0) / (x100 - x0)
    return 100.0 * min(1.0, max(0.0, t)), "notée"


def _moyenne_famille(notes: list[NoteRatio]) -> tuple[float | None, float, float]:
    """(note de la famille, poids des ratios notés, poids des ratios notables)."""
    notables = [n for n in notes if n.statut != "hors score"]
    notes_ok = [n for n in notables if n.note is not None]
    poids_tot = sum(config.POIDS_PRIORITE[n.priorite] for n in notables)
    poids_ok = sum(config.POIDS_PRIORITE[n.priorite] for n in notes_ok)
    if not any(n.priorite == "P1" for n in notes_ok) or poids_ok == 0:
        return None, 0.0, poids_tot
    note = sum(config.POIDS_PRIORITE[n.priorite] * n.note for n in notes_ok) / poids_ok
    return note, poids_ok, poids_tot


def _classe(score: float) -> tuple[str, str]:
    for minimum, classe, appreciation in config.CLASSES:
        if score >= minimum:
            return classe, appreciation
    return config.CLASSES[-1][1], config.CLASSES[-1][2]


def _plafonds(resultats: Mapping[str, RatioResult]) -> list[tuple[str, float]]:
    actifs = []
    for p in config.PLAFONDS:
        ok = True
        for rid, op, seuil in p["conditions"]:
            r = resultats.get(rid)
            if r is None or r.status is not Status.OK or not _OPS[op](r.value, seuil):
                ok = False
                break
        if ok:
            actifs.append((p["regle"], p["plafond"]))
    return actifs


def _recommandation(classe: str | None, note_prix: float | None, indicatif: bool) -> str:
    if classe is None:
        return "Score impossible : données insuffisantes"
    if classe in ("D", "E"):
        reco = "Défavorable"
    elif note_prix is None:
        reco = "Favorable, sous réserve du prix" if classe in ("A", "B") else "À approfondir"
    elif note_prix < config.SEUIL_PRIX:
        reco = "À négocier : prix élevé"
    else:
        reco = "Favorable" if classe in ("A", "B") else "À approfondir"
    return reco + (" (indicatif : données incomplètes)" if indicatif else "")


def calculer_score(resultats: Mapping[str, RatioResult],
                   ponderation: str | Mapping[int, float] | None = None) -> ScoreResult:
    """VALEXIA score à partir de {id: RatioResult} (sortie de module_ratios.calculer_tout).

    ponderation : poids des familles, par nom (clé de config.PONDERATIONS) ou {numéro de famille: poids}.
    Par défaut, config.FAMILLES (pondération active). Sert à comparer plusieurs jeux de poids (SCRUM-96).
    """
    poids_familles = config.FAMILLES if ponderation is None else config.familles(
        ponderation if isinstance(ponderation, str) else dict(ponderation))
    notes: list[NoteRatio] = []
    for rid, res in resultats.items():
        spec = RATIOS[rid]
        note, statut = noter_ratio(rid, res)
        notes.append(NoteRatio(rid, spec.name, _numero_famille(rid), spec.priority, res.value, note, statut))

    familles: list[NoteFamille] = []
    somme, somme_poids, conf_num, conf_den = 0.0, 0.0, 0.0, 0.0
    for num, (nom, poids) in poids_familles.items():
        notes_f = [n for n in notes if n.famille == num]
        note_f, poids_ok, poids_tot = _moyenne_famille(notes_f)
        familles.append(NoteFamille(num, nom, poids, None if note_f is None else round(note_f, 1),
                                    sum(n.note is not None for n in notes_f),
                                    sum(n.statut != "hors score" for n in notes_f)))
        if poids_tot:
            conf_den += poids
            conf_num += poids * (poids_ok / poids_tot)
        if note_f is not None:
            somme += poids * note_f
            somme_poids += poids

    confiance = conf_num / conf_den if conf_den else 0.0
    indicatif = confiance < config.SEUIL_CONFIANCE
    brut = somme / somme_poids if somme_poids else None

    actifs = _plafonds(resultats)
    score = brut
    if brut is not None and actifs:
        score = min(brut, min(p for _, p in actifs))
    # la classe se lit sur le score affiché (arrondi) : sinon 49,99999 s'affiche 50,0 mais tombe en D
    score = None if score is None else round(score, 1)
    classe, appreciation = _classe(score) if score is not None else (None, None)

    # note de prix : moyenne pondérée des ratios de valorisation calculés (None si PRIX n'est pas renseigné)
    prix_ok = [n for n in notes if n.famille == config.FAMILLE_PRIX and n.note is not None]
    note_prix = None
    if prix_ok:
        note_prix = sum(config.POIDS_PRIORITE[n.priorite] * n.note for n in prix_ok) / \
            sum(config.POIDS_PRIORITE[n.priorite] for n in prix_ok)

    return ScoreResult(
        score=score,
        classe=classe,
        appreciation=appreciation,
        confiance=round(confiance, 3),
        indicatif=indicatif,
        score_avant_plafond=None if brut is None else round(brut, 1),
        plafonds_appliques=[r for r, _ in actifs],
        note_prix=None if note_prix is None else round(note_prix, 1),
        recommandation=_recommandation(classe, note_prix, indicatif),
        familles=familles,
        ratios=notes,
        ponderation=config.PONDERATION_ACTIVE if ponderation is None else (
            ponderation if isinstance(ponderation, str) else "personnalisée"),
    )
