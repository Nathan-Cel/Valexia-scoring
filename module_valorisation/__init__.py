"""module_valorisation – valorisation approfondie et faisabilité du financement de la reprise (SCRUM-106).

Fonctions pures, testées dans tests/test_valorisation.py. Tous les montants sont en euros, les taux en fractions.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from module_ratios.finance import irr

# seuils usuels d'un financement bancaire de reprise de PME (à valider avec M. Akbi)
APPORT_MIN = 0.30      # apport / besoin total
LEVIER_MAX = 4.0       # dette d'acquisition / EBE normatif
DSCR_MIN = 1.25        # cash-flow disponible / service de la dette : confortable au-dessus
DSCR_TENDU = 1.0       # en dessous, la dette n'est pas remboursable par l'activité


def valorisation(prix: float, dette_nette: float | None, ebes: Mapping[str, float | None],
                 wacc: float | None = None, fcf_prev: Sequence[float] | None = None) -> dict:
    """Prix des titres, valeur d'entreprise, multiples sur chaque EBE et VAN détaillée.

    ebes : {"EBE comptable": ..., "EBE retraité": ..., "EBE normatif": ...} ; un EBE nul ou négatif n'a pas de multiple.
    """
    ve = None if dette_nette is None else prix + dette_nette
    multiples = [{"ebe": nom, "montant": e,
                  "prix_sur_ebe": prix / e if e and e > 0 else None,
                  "ve_sur_ebe": ve / e if e and e > 0 and ve is not None else None} for nom, e in ebes.items()]
    van = None
    if wacc is not None and fcf_prev:
        flux = [{"annee": t, "flux": f, "facteur": 1 / (1 + wacc) ** t, "actualise": f / (1 + wacc) ** t}
                for t, f in enumerate(fcf_prev, start=1)]
        somme = sum(f["actualise"] for f in flux)
        van = {"taux": wacc, "flux": flux, "somme_actualisee": somme, "investissement": prix, "van": somme - prix,
               "tri": irr([-prix, *fcf_prev])}
    return {"prix_titres": prix, "dette_nette": dette_nette, "valeur_entreprise": ve, "multiples": multiples, "van": van}


def annuite(capital: float, taux: float, duree: int) -> float:
    """Annuité constante d'un emprunt (intérêts compris)."""
    if capital <= 0:
        return 0.0
    if taux == 0:
        return capital / duree
    return capital * taux / (1 - (1 + taux) ** -duree)


def cash_flow_disponible(ebe: float, dotations: float, taux_is: float) -> float:
    """Cash-flow disponible pour rembourser la dette : EBE − impôt théorique − investissements de maintien
    (estimés égaux aux dotations aux amortissements)."""
    return ebe - taux_is * max(0.0, ebe - dotations) - dotations


def financement(prix: float, apport: float, dette: float, taux: float, duree: int, credit_vendeur: float = 0.0,
                duree_credit_vendeur: int = 1, besoin_bfr: float = 0.0, investissements: float = 0.0,
                ebe_normatif: float | None = None, dotations: float = 0.0, taux_is: float = 0.25) -> dict:
    """Plan de financement de la reprise et capacité de remboursement.

    Le crédit vendeur est supposé sans intérêt, remboursé par parts égales.
    """
    besoin = prix + besoin_bfr + investissements
    ressources = apport + dette + credit_vendeur
    service = annuite(dette, taux, duree) + (credit_vendeur / duree_credit_vendeur if credit_vendeur else 0.0)
    cfd = None if ebe_normatif is None else cash_flow_disponible(ebe_normatif, dotations, taux_is)
    dscr = cfd / service if cfd is not None and service else None
    levier = dette / ebe_normatif if ebe_normatif and ebe_normatif > 0 else None

    controles = [
        _controle("Ressources = besoins", ressources >= besoin - 1,
                  f"besoins {_eur(besoin)}, ressources {_eur(ressources)} (écart {'+' if ressources >= besoin else ''}"
                  f"{_eur(ressources - besoin)})"),
        _controle(f"Apport ≥ {_dec(100 * APPORT_MIN, 0)} % des besoins", apport / besoin >= APPORT_MIN if besoin else None,
                  f"apport = {_dec(100 * apport / besoin, 0)} % des besoins" if besoin else "besoins nuls"),
        _controle(f"Dette d'acquisition ≤ {_dec(LEVIER_MAX, 0)} années d'EBE normatif",
                  None if levier is None else levier <= LEVIER_MAX,
                  "EBE normatif inconnu ou négatif" if levier is None else f"{_dec(levier, 1)} années d'EBE normatif"),
        _controle(f"Capacité de remboursement (DSCR ≥ {_dec(DSCR_MIN, 2)})", None if dscr is None else dscr >= DSCR_MIN,
                  "cash-flow disponible inconnu" if dscr is None else
                  f"DSCR {_dec(dscr, 2)} : " + ("confortable" if dscr >= DSCR_MIN else "tendu" if dscr >= DSCR_TENDU
                                                else "l'activité ne couvre pas le service de la dette")),
    ]
    return {"besoins": {"prix": prix, "bfr": besoin_bfr, "investissements": investissements, "total": besoin},
            "ressources": {"apport": apport, "dette": dette, "credit_vendeur": credit_vendeur, "total": ressources},
            "service_dette": service, "cash_flow_disponible": cfd, "dscr": dscr, "levier": levier,
            "controles": controles, "faisable": all(c["ok"] is not False for c in controles)}


def _controle(libelle: str, ok: bool | None, detail: str) -> dict:
    return {"libelle": libelle, "ok": ok, "detail": detail}


def _dec(x: float, decimales: int) -> str:
    return f"{x:.{decimales}f}".replace(".", ",")


def _eur(x: float) -> str:
    return f"{x:,.0f} €".replace(",", " ")
