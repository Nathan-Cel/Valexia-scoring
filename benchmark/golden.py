"""Golden Dataset synthétique (SCRUM-101) : entreprises fictives sur 3 exercices, une par profil demandé par M. Akbi,
avec le comportement attendu du moteur (classe, alertes, tendance).

Les liasses réelles disponibles (ENTREPRISE-A, ENTREPRISE-B) ne couvrent pas tous les profils : ces cas fictifs vérifient
que le moteur réagit comme un analyste l'attend. Ils ne remplacent pas des liasses réelles.

    python -m benchmark.golden        # tableau des résultats par profil
"""
from __future__ import annotations

from module_ratios import DEFAULT_PARAMS, calculer_tout
from module_ratios.model import Datum
from module_ratios.registry import Context, MissingData, NotSignificant
from module_risques import detecter
from module_score import calculer_score
from module_score.pluriannuel import score_global
from module_score.tendance import tendance


def entreprise(ca: float, ebe: float, dette: float, dispo: float, cbc: float = 0, dso: float = 45,
               immo: float = 400_000) -> dict:
    """Données d'un exercice cohérentes entre elles (bilan équilibré, résultat cohérent) à partir de quelques
    paramètres : CA, EBE, emprunts, disponibilités, concours bancaires courants, délai clients (jours),
    immobilisations nettes.
    Les capitaux propres équilibrent le bilan."""
    ach, ace, impots, dot = 0.30 * ca, 0.20 * ca, 0.02 * ca, 50_000
    personnel = ca - ach - ace - impots - ebe
    re = ebe - dot
    interets = 0.04 * dette
    rcai = re - interets
    impot = max(0.0, 0.25 * rcai)
    stocks, clients, fourn, fisc = 0.10 * ca, ca * dso / 365, 0.10 * ca, 0.10 * ca
    actif = immo + stocks + clients + 20_000 + dispo
    cp = actif - dette - cbc - fourn - fisc
    return {
        "CA": ca, "VM": 0, "ACH_M": 0, "VAR_M": 0, "PROD_STK": 0, "PROD_IMM": 0,
        "SUBV": 0, "REPRISES": 0, "TRANSFERTS": 0, "AUTRES_PR": 0,
        "ACH_MP": ach, "VAR_MP": 0, "ACE": ace, "IMPOTS": impots,
        "SAL": personnel * 5 / 7, "CHSOC": personnel * 2 / 7,
        "DOT_AM": dot, "DOT_PR": 0, "AUTRES_CH": 0, "RE": re,
        "PFIN": 0, "REP_FIN": 0, "INT": interets, "DOT_FIN": 0, "CFIN": interets, "RCAI": rcai,
        "PEXC_CAP": 0, "REP_EXC": 0, "CEXC_CAP": 0, "DOT_EXC": 0, "IS": impot, "RN": rcai - impot,
        "CB": 0, "DIV": 0, "EFF": 10,
        "IMMO_BRUT": 600_000, "AMORT": 200_000, "IMMO_CORP": 500_000, "AMORT_CORP": 200_000,
        "STOCKS": stocks, "CLIENTS": clients, "AUTRES_CR": 20_000, "VMP": 0, "DISPO": dispo,
        "ACTIF_CIRC": actif - immo, "TOTAL_ACTIF": actif,
        "CAPITAL": 100_000, "CP": cp, "AUTRES_FP": 0, "PROV_RC": 0,
        "EMPR_OBLIG": 0, "EMPR_ETAB": dette, "CBC": cbc, "EMPR_DIV": 0, "AVANCES": 0,
        "FOURN": fourn, "FISC_SOC": fisc, "DETTES_IMMO": 0, "AUTRES_DETTES": 0, "PCA": 0,
        "TOTAL_DETTES": dette + cbc + fourn + fisc, "TOTAL_PASSIF": actif,
        "ACTIF_1AN": clients + 20_000, "DETTES_1AN": fourn + fisc + cbc, "CAPEX": dot,
    }


def serie(*exercices: dict) -> list[dict]:
    """Relie chaque exercice au précédent (données *_N1), comme la liaison N-1 de module_ratios."""
    sortie = []
    for i, d in enumerate(exercices):
        d = dict(d)
        if i:
            p = exercices[i - 1]
            d.update({"CA_N1": p["CA"], "RN_N1": p["RN"], "EBE_N1": p["CA"] - p["ACH_MP"] - p["ACE"] - p["IMPOTS"]
                      - p["SAL"] - p["CHSOC"], "CP_N1": p["CP"], "STOCKS_N1": p["STOCKS"],
                      "CLIENTS_N1": p["CLIENTS"], "FOURN_N1": p["FOURN"]})
        sortie.append(d)
    return sortie


M = 1_000_000
PROFILS: dict[str, list[dict]] = {
    "saine": serie(entreprise(M, 150_000, 300_000, 200_000), entreprise(1.03 * M, 155_000, 250_000, 220_000),
                   entreprise(1.05 * M, 160_000, 200_000, 250_000)),
    "croissance": serie(entreprise(M, 120_000, 300_000, 150_000), entreprise(1.25 * M, 170_000, 300_000, 200_000),
                        entreprise(1.55 * M, 240_000, 300_000, 280_000)),
    # investissements lourds financés par emprunt : solvable, mais dette nette > 6 années d'EBE
    "endettee": serie(entreprise(M, 100_000, 700_000, 100_000, immo=1_200_000),
                      entreprise(M, 100_000, 800_000, 100_000, immo=1_300_000),
                      entreprise(M, 100_000, 900_000, 100_000, immo=1_400_000)),
    "tension_tresorerie": serie(entreprise(M, 80_000, 200_000, 50_000, dso=70),
                                entreprise(M, 60_000, 200_000, 10_000, cbc=80_000, dso=85),
                                entreprise(M, 40_000, 200_000, 0, cbc=250_000, dso=110)),
    "degradation": serie(entreprise(M, 150_000, 300_000, 200_000), entreprise(0.85 * M, 60_000, 350_000, 120_000),
                         entreprise(0.70 * M, -40_000, 400_000, 40_000)),
    "redressement": serie(entreprise(M, -50_000, 400_000, 50_000), entreprise(1.05 * M, 40_000, 350_000, 90_000),
                          entreprise(1.10 * M, 130_000, 300_000, 160_000)),
    # données incomplètes : un seul exercice, sans annexes ni dettes à moins d'un an
    "incomplete": [{k: v for k, v in entreprise(M, 120_000, 300_000, 150_000).items()
                    if k not in ("ACTIF_1AN", "DETTES_1AN", "CAPEX", "STOCKS", "CLIENTS")}],
}


def _valeur(ctx: Context, key: str) -> float | None:
    try:
        return ctx[key]
    except (MissingData, NotSignificant):
        return None


def analyser(exercices: list[dict], premiere_annee: int = 2021) -> dict:
    """Le moteur complet sur une série : score de chaque exercice, score global, tendance, alertes."""
    annees = []
    for i, data in enumerate(exercices):
        resultats = calculer_tout(data)
        s = calculer_score(resultats)
        ctx = Context({k: Datum.coerce(v) for k, v in data.items()}, dict(DEFAULT_PARAMS))
        kpis = {k: _valeur(ctx, k) for k in ("CA", "EBE", "RN", "CAF", "FCF", "DETTE_NETTE", "BFR_EXP")}
        kpis["TRESO_NETTE"] = data["DISPO"] + data["VMP"] - data["CBC"]
        annees.append({"exercice": premiere_annee + i, "score": s, "kpis": kpis,
                       "ratios": {rid: r.value for rid, r in resultats.items()}})
    g = score_global([(a["exercice"], a["score"].score, bool(a["score"].plafonds_appliques)) for a in annees])
    t = tendance([{"exercice": a["exercice"], "score": a["score"].score, "plafonds": a["score"].plafonds_appliques,
                   "indicateurs": a["kpis"]} for a in annees])
    alertes = detecter([{"exercice": a["exercice"], "valeurs": {**a["kpis"], **a["ratios"]}} for a in annees])
    dernier = annees[-1]["score"]
    return {"scores": [a["score"].score for a in annees], "classe": dernier.classe, "completude": dernier.confiance,
            "global": g, "tendance": t and t["niveau"], "alertes": {a.code: a.niveau for a in alertes}}


def main() -> None:
    print(f"{'Profil':<20} {'Scores':<20} {'Cl.':<4} {'Global':>7} {'Complét.':>8}  {'Tendance':<20} Alertes")
    for nom, exercices in PROFILS.items():
        r = analyser(exercices)
        scores = " / ".join("—" if s is None else f"{s:.0f}" for s in r["scores"])
        g = "—" if r["global"] is None else f"{r['global'].score:.1f}"
        alertes = ", ".join(f"{c} ({n})" for c, n in r["alertes"].items()) or "—"
        print(f"{nom:<20} {scores:<20} {r['classe'] or '—':<4} {g:>7} {r['completude']:>8.2f}  "
              f"{r['tendance'] or '—':<20} {alertes}")


if __name__ == "__main__":
    main()
