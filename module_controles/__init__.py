"""module_controles – contrôles comptables automatiques d'une liasse extraite (SCRUM-92).

Utilisation, juste après l'extraction :

    from module_controles import controler, controler_ensemble

    resultats = controler(bilan)                       # cohérence interne d'une liasse
    resultats = controler(bilan, precedent=bilan_n1)   # + cohérence avec la liasse de l'exercice précédent
    resultats = controler_ensemble(bilans)             # doublons dans un lot de liasses
    resultats = verifier_exercices(bilans)             # les 3 derniers exercices : présents, même entreprise,
                                                       # comparables (durée, date de clôture, régime)
    [r for r in resultats if r.passed is False]        # incohérences à signaler

Chaque contrôle renvoie un CheckResult : passed = True (cohérent), False (incohérent) ou None (impossible : donnée
absente). niveau = "error" quand l'extraction est probablement fausse, "warning" quand l'écart peut avoir une
explication comptable et doit être vérifié.
"""
from .controles import TOLERANCE_PAR_MONTANT, controler, controler_ensemble
from .exercices import EXERCICES_ATTENDUS, derniers_exercices, verifier_exercices

__all__ = ["EXERCICES_ATTENDUS", "TOLERANCE_PAR_MONTANT", "controler", "controler_ensemble", "derniers_exercices",
           "verifier_exercices"]
