"""Contrôle d'une série de liasses d'une même entreprise (SCRUM-93) : les 3 derniers exercices sont-ils tous là,
de la même entreprise et comparables entre eux ?

L'analyse porte sur les EXERCICES_ATTENDUS derniers exercices, comptés à partir de la clôture la plus récente :
pour une clôture au 30/09/2023, on attend celles du 30/09/2021, du 30/09/2022 et du 30/09/2023.

Limite : un changement de périmètre (fusion, apport ou cession d'une activité) ne se voit pas dans les montants de
la liasse seule ; seuls l'entreprise (SIREN), le régime fiscal, la durée et la date de clôture sont contrôlés.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from module_ratios.model import CheckResult

EXERCICES_ATTENDUS = 3


def _siren(siret: str | None) -> str | None:
    return siret[:9] if siret and len(siret) >= 9 else None


def _annee_precedente(cloture: str, n: int) -> str:
    annee, reste = cloture.split("-", 1)
    return f"{int(annee) - n}-{reste}"


def _date_fr(cloture: str) -> str:
    annee, mois, jour = cloture.split("-")
    return f"{jour}/{mois}/{annee}"


def derniers_exercices(bilans: Iterable[Mapping[str, Any]], attendus: int = EXERCICES_ATTENDUS) -> list[Mapping]:
    """Les liasses des `attendus` derniers exercices (clôtures sur les `attendus` dernières années), triées."""
    tous = sorted((b for b in bilans if b.get("date_cloture")), key=lambda b: b["date_cloture"])
    if not tous:
        return []
    plus_ancienne = _annee_precedente(tous[-1]["date_cloture"], attendus - 1)
    return [b for b in tous if b["date_cloture"] >= plus_ancienne]


def verifier_exercices(bilans: Iterable[Mapping[str, Any]], attendus: int = EXERCICES_ATTENDUS) -> list[CheckResult]:
    """Contrôles de la série : même entreprise, exercices manquants, durée de 12 mois, date de clôture, régime."""
    serie = derniers_exercices(bilans, attendus)
    if not serie:
        return [CheckResult("exercices_presents", "Exercices à analyser", False, "aucune liasse datée", "error")]
    resultats = []
    derniere = serie[-1]["date_cloture"]

    # 1. même entreprise : le SIREN identifie l'entreprise ; le SIRET (établissement) change si le siège déménage
    sirens = {_siren(b.get("siret")) for b in serie}
    sirets = {b.get("siret") for b in serie}
    if len(sirens) > 1:
        detail = ", ".join(f"{b.get('exercice')} : SIREN {_siren(b.get('siret'))}" for b in serie)
        resultats.append(CheckResult("meme_entreprise", "Toutes les liasses sont de la même entreprise", False,
                                     detail + " : liasses d'entreprises différentes", "error"))
    else:
        resultats.append(CheckResult("meme_entreprise", "Toutes les liasses sont de la même entreprise", True,
                                     f"SIREN {next(iter(sirens))}"))
        if len(sirets) > 1:
            detail = ", ".join(f"{b.get('exercice')} : {b.get('siret')}" for b in serie)
            resultats.append(CheckResult("meme_siret", "Même établissement siège", False,
                                         f"même entreprise, mais SIRET du siège différent ({detail}) : "
                                         "déménagement du siège ?", "warning"))

    # 2. exercices manquants parmi les `attendus` dernières clôtures
    presentes = {b["date_cloture"] for b in serie}
    attendues = [_annee_precedente(derniere, n) for n in reversed(range(attendus))]
    manquantes = [c for c in attendues if c not in presentes]
    if manquantes:
        detail = (f"{len(attendues) - len(manquantes)} exercice(s) sur les {attendus} attendus ; "
                  "liasse(s) manquante(s) : clôture(s) " + ", ".join(_date_fr(c) for c in manquantes))
    else:
        detail = f"les {attendus} derniers exercices sont présents"
    resultats.append(CheckResult("exercices_presents", f"Les {attendus} derniers exercices sont présents",
                                 not manquantes, detail, "warning"))

    # 3. comparabilité : durée de 12 mois
    durees = [b for b in serie if b.get("duree_mois") != 12]
    resultats.append(CheckResult(
        "duree_12_mois", "Tous les exercices durent 12 mois", not durees,
        ", ".join(f"{b.get('exercice')} : {b.get('duree_mois') or 'durée illisible'}"
                  f"{' mois' if b.get('duree_mois') else ''}" for b in durees)
        + " : montants non comparables à ceux d'un exercice de 12 mois" if durees else "oui", "warning"))

    # 4. comparabilité : même date de clôture (sinon un exercice a été allongé ou raccourci)
    jours = {b["date_cloture"][5:] for b in serie}
    resultats.append(CheckResult(
        "meme_date_cloture", "Même date de clôture chaque année", len(jours) == 1,
        "changement de date de clôture : " + ", ".join(_date_fr(b["date_cloture"]) for b in serie)
        if len(jours) > 1 else f"clôture au {_date_fr(derniere)[:5]}", "warning"))

    # 5. comparabilité : même régime fiscal (les postes du régime simplifié sont moins détaillés)
    regimes = {b.get("regime", "normal") for b in serie}
    resultats.append(CheckResult(
        "meme_regime", "Même régime fiscal sur tous les exercices", len(regimes) == 1,
        ", ".join(f"{b.get('exercice')} : régime {b.get('regime', 'normal')}" for b in serie)
        + " : certains ratios ne sont pas calculables sur tous les exercices" if len(regimes) > 1
        else f"régime {next(iter(regimes))}", "warning"))
    return resultats
