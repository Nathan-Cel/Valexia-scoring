"""module_risques – Risk Engine (SCRUM-99) : alertes classées Critical, Major et Warning, sur les 3 derniers exercices.

Chaque alerte dit ce qui l'a déclenchée (données et exercices) et la vérification à mener. Les règles sur le
dernier exercice s'appliquent quel que soit l'historique : un risque récent n'est jamais compensé par de bonnes
années précédentes. Les règles pluriannuelles ajoutent les risques qui ne se voient que dans la durée.

    from module_risques import detecter
    alertes = detecter(serie)   # serie : [{"exercice": 2023, "valeurs": {"CA": ..., "R05.1": ...}}, ...]
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass

NIVEAUX = ("critical", "major", "warning")   # du plus grave au moins grave

DELAI_CLIENTS_MAX = 90         # jours
HAUSSE_DELAI_CLIENTS = 20      # jours en un an
HAUSSE_BFR_JOURS = 15          # jours de CA en un an


@dataclass
class Alerte:
    niveau: str                  # "critical", "major" ou "warning"
    code: str
    titre: str
    explication: str
    donnees: list[dict]          # [{"cle", "exercice", "valeur"}] : ce qui a déclenché l'alerte
    verification: str

    def to_dict(self) -> dict:
        return asdict(self)


def _fmt(x: float) -> str:
    return f"{x:,.0f} €".replace(",", " ")


def _serie(serie: Sequence[Mapping], cle: str) -> list[tuple[int, float]]:
    return [(e["exercice"], e["valeurs"][cle]) for e in serie if e["valeurs"].get(cle) is not None]


def _donnees(points: list[tuple[int, float]], cle: str) -> list[dict]:
    return [{"cle": cle, "exercice": ex, "valeur": v} for ex, v in points]


# ---------------------------------------------------------------- règles sur le dernier exercice
# (code, niveau, titre, condition(valeurs), explication(valeurs), clés déclenchantes, vérification)
Regle = tuple[str, str, str, Callable[[Mapping], bool], Callable[[Mapping], str], tuple[str, ...], str]

REGLES_ANNUELLES: list[Regle] = [
    ("cp_negatifs", "critical", "Capitaux propres négatifs",
     lambda v: v["R05.1"] < 0,
     lambda v: "Les pertes cumulées dépassent les apports : l'entreprise doit plus qu'elle ne possède.",
     ("R05.1",), "Demander le plan de reconstitution des capitaux propres et la situation intermédiaire."),
    ("cp_moitie_capital", "critical", "Capitaux propres inférieurs à la moitié du capital social",
     lambda v: v["R05.9"] < 0.5,
     lambda v: f"Capitaux propres = {v['R05.9']:.2f} × capital social : obligation légale de consulter les associés "
               "sur la poursuite de l'activité (art. L223-42 / L225-248 du Code de commerce).",
     ("R05.9",), "Demander le procès-verbal de l'assemblée sur la poursuite de l'activité."),
    ("tresorerie_crise", "critical", "Trésorerie nette négative et liquidité générale inférieure à 1",
     lambda v: v["R10.3"] < 0 and v["R06.2"] < 1,
     lambda v: f"Trésorerie nette {_fmt(v['R10.3'])} et actifs à court terme insuffisants pour payer les dettes "
               f"à court terme (liquidité {v['R06.2']:.2f}).",
     ("R10.3", "R06.2"), "Demander un plan de trésorerie sur 12 mois et l'état des concours bancaires."),
    ("ebe_negatif", "major", "EBE négatif",
     lambda v: v["EBE"] < 0,
     lambda v: f"EBE {_fmt(v['EBE'])} : l'activité courante ne couvre pas ses charges d'exploitation.",
     ("EBE",), "Comprendre la cause : charges exceptionnelles, perte d'un client, hausse des coûts."),
    ("dette_ebe", "major", "Dette nette supérieure à 6 années d'EBE",
     lambda v: v["R05.4"] > 6,
     lambda v: f"Dette nette = {v['R05.4']:.1f} années d'EBE : remboursement difficile sans dégrader l'activité.",
     ("R05.4",), "Demander le tableau d'endettement et les échéanciers bancaires."),
    ("caf_negative", "major", "Capacité d'autofinancement négative",
     lambda v: v["CAF"] < 0,
     lambda v: f"CAF {_fmt(v['CAF'])} : l'entreprise consomme de la trésorerie au lieu d'en générer.",
     ("CAF",), "Vérifier le financement des pertes : apports, découverts, retards de paiement."),
    ("resultat_negatif", "warning", "Résultat net négatif",
     lambda v: v["RN"] < 0,
     lambda v: f"Résultat net {_fmt(v['RN'])}.",
     ("RN",), "Identifier la part exceptionnelle de la perte."),
    ("delai_clients", "warning", "Délai de paiement des clients élevé",
     lambda v: v["R07.3"] > DELAI_CLIENTS_MAX,
     lambda v: f"Les clients paient en {v['R07.3']:.0f} jours (plus de {DELAI_CLIENTS_MAX} jours) : créances "
               "douteuses ou litiges possibles.",
     ("R07.3",), "Demander la balance âgée clients et le détail des créances de plus de 90 jours."),
]


def _annuelles(dernier: Mapping) -> list[Alerte]:
    v, ex = dernier["valeurs"], dernier["exercice"]
    alertes = []
    for code, niveau, titre, condition, explication, cles, verification in REGLES_ANNUELLES:
        if any(v.get(k) is None for k in cles) or not condition(v):
            continue
        alertes.append(Alerte(niveau, code, titre, f"{ex} : {explication(v)}",
                              [{"cle": k, "exercice": ex, "valeur": v[k]} for k in cles], verification))
    return alertes


# ---------------------------------------------------------------- règles pluriannuelles


def _en_baisse_continue(points: list[tuple[int, float]]) -> bool:
    return len(points) >= 3 and all(b < a for (_, a), (_, b) in zip(points, points[1:]))


def _pluriannuelles(serie: Sequence[Mapping]) -> list[Alerte]:
    alertes = []
    ca = _serie(serie, "CA")
    if _en_baisse_continue(ca):
        alertes.append(Alerte("major", "ca_baisse_continue", "Chiffre d'affaires en baisse continue",
                              " → ".join(f"{ex} : {_fmt(v)}" for ex, v in ca) + f" ({(ca[-1][1] - ca[0][1]) / max(abs(ca[0][1]), 1):+.0%})"
                              .replace("%", " %"), _donnees(ca, "CA"),
                              "Demander le chiffre d'affaires par client et par activité, et le carnet de commandes."))
    ebe = _serie(serie, "EBE")
    negatifs = [(ex, v) for ex, v in ebe if v < 0]
    # récurrent : négatif sur le dernier exercice et au moins un autre des 3 derniers
    if len(negatifs) >= 2 and negatifs[-1] == ebe[-1] and ebe[-1][0] == serie[-1]["exercice"]:
        alertes.append(Alerte("critical", "ebe_negatif_recurrent", "EBE négatif récurrent",
                              f"EBE négatif sur {len(negatifs)} des {len(ebe)} derniers exercices : "
                              + ", ".join(f"{ex} ({_fmt(v)})" for ex, v in negatifs) + ".",
                              _donnees(negatifs, "EBE"),
                              "Vérifier si le modèle économique est viable : plan de retour à l'équilibre, "
                              "prévisionnel."))
    dette = _serie(serie, "DETTE_NETTE")
    if len(dette) >= 3 and all(b > a for (_, a), (_, b) in zip(dette, dette[1:])) and dette[-1][1] > 0:
        alertes.append(Alerte("warning", "dette_hausse_continue", "Endettement net en hausse continue",
                              " → ".join(f"{ex} : {_fmt(v)}" for ex, v in dette) + ".", _donnees(dette, "DETTE_NETTE"),
                              "Demander l'objet des nouveaux emprunts et les échéanciers."))
    bfr = _serie(serie, "R07.2")
    if len(bfr) >= 2 and bfr[-1][1] - bfr[-2][1] >= HAUSSE_BFR_JOURS:
        alertes.append(Alerte("warning", "bfr_degradation", "Dégradation du BFR",
                              f"Le BFR passe de {bfr[-2][1]:.0f} à {bfr[-1][1]:.0f} jours de CA entre {bfr[-2][0]} "
                              f"et {bfr[-1][0]} : plus de trésorerie immobilisée dans le cycle d'exploitation.",
                              _donnees(bfr[-2:], "R07.2"), "Analyser l'évolution des stocks, des créances clients et "
                              "des dettes fournisseurs."))
    dso = _serie(serie, "R07.3")
    if len(dso) >= 2 and dso[-1][1] - dso[-2][1] >= HAUSSE_DELAI_CLIENTS:
        alertes.append(Alerte("warning", "creances_hausse", "Créances clients en forte hausse",
                              f"Le délai clients passe de {dso[-2][1]:.0f} à {dso[-1][1]:.0f} jours entre {dso[-2][0]} "
                              f"et {dso[-1][0]}.", _donnees(dso[-2:], "R07.3"),
                              "Demander la balance âgée clients : créances anciennes, litiges, client en difficulté."))
    return alertes


def detecter(serie: Sequence[Mapping]) -> list[Alerte]:
    """Alertes du dernier exercice, de la plus grave à la moins grave.

    serie : exercices du plus ancien au plus récent, chacun {"exercice": int, "valeurs": {clé: valeur ou None}} ;
            clés utilisées : CA, EBE, CAF, RN, DETTE_NETTE et les ratios R05.1, R05.4, R05.9, R06.2, R07.2,
            R07.3, R10.3. Seuls les exercices des 3 dernières années sont lus.
    """
    if not serie:
        return []
    dernier = serie[-1]["exercice"]
    serie = [e for e in serie if dernier - e["exercice"] < 3]
    alertes = _annuelles(serie[-1]) + _pluriannuelles(serie)
    # l'EBE négatif récurrent remplace l'alerte de l'exercice seul
    if any(a.code == "ebe_negatif_recurrent" for a in alertes):
        alertes = [a for a in alertes if a.code != "ebe_negatif"]
    return sorted(alertes, key=lambda a: NIVEAUX.index(a.niveau))
