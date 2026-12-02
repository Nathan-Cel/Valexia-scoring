"""Rapport financier en PDF (SCRUM-100) : même contenu que la fenêtre de l'interface, mis en page en A4.

Chaque chiffre cité est un lien vers l'annexe « Sources des chiffres » : ligne de la liasse et page du PDF d'origine
pour une donnée lue, calcul pour un agrégat ou un ratio. Le PDF est construit à partir du rapport déjà rédigé :
aucun nouvel appel au modèle.

    from module_rapport.pdf import pdf
    octets = pdf(faits, rapport, controle, refs, glossaire, fichiers, modele, genere_le)
"""
from __future__ import annotations

import io
import re
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, KeepTogether, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

from . import CHIFFRES_CLES, REF, VERSION, Rapport

# police : Liberation Sans (Linux), Arial (Windows, macOS) ou DejaVu Sans ; à défaut Helvetica, sans « → » ni « ‑ »
POLICES = [
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
     "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]
# caractères absents de certaines polices : remplacés par un équivalent sûr
EQUIVALENTS = {"\u2011": "-", "\u2010": "-", "\u2012": "-", "\u202f": "\u00a0", "\u2009": " ", "\u200b": "",
               "\u2192": "->", "\u2190": "<-", "\u2248": "~", "\u2264": "<=", "\u2265": ">=", "\u2212": "-",
               "\u2713": "", "\u2714": ""}

ACCENT = "#00695C"
TEXTE, GRIS, LIGNE = "#1B1B1F", "#5F6368", "#D6DADC"
TONS = {"good": ("#E4F3EA", "#1E6B3C"), "medium": ("#FFF3D6", "#7A5200"), "bad": ("#FDE8E7", "#9B1C1C")}
CLASSE_TON = {"A": "good", "B": "good", "C": "medium", "D": "bad", "E": "bad"}
GRAVITE = {"critique": ("CRITIQUE", "#B3261E"), "majeur": ("MAJEUR", "#B26A00"), "attention": ("À SURVEILLER", GRIS)}
TENDANCE = {"amelioration": ("En amélioration", "#1E7B45"), "stable": ("Stable", GRIS),
            "degradation": ("En dégradation", "#B3261E"), "contraste": ("Contrasté", "#B26A00")}
NATURE = {"donnee": "Donnée de la liasse", "agregat": "Agrégat calculé", "ratio": "Ratio",
          "score": "Score du moteur", "famille": "Note de famille"}
APPRECIATION = {"good": "bon", "medium": "à surveiller", "bad": "faible"}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
        "décembre"]

_police: tuple[str, str, set[int] | None] | None = None


def _polices() -> tuple[str, str, set[int] | None]:
    """(normale, grasse, caractères disponibles) ; None : police standard Helvetica (Latin-1 seulement)."""
    global _police
    if _police is None:
        _police = ("Helvetica", "Helvetica-Bold", None)
        for normale, grasse in POLICES:
            if Path(normale).exists() and Path(grasse).exists():
                try:
                    police = TTFont("VX", normale)
                    pdfmetrics.registerFont(police)
                    pdfmetrics.registerFont(TTFont("VX-Bold", grasse))
                    pdfmetrics.registerFontFamily("VX", normal="VX", bold="VX-Bold", italic="VX", boldItalic="VX-Bold")
                    _police = ("VX", "VX-Bold", set(police.face.charToGlyph))
                    break
                except Exception:   # police illisible : on essaie la suivante
                    continue
    return _police


def _propre(texte: str) -> str:
    """Texte sans caractère que la police ne sait pas dessiner : équivalent sûr, ou « ? »."""
    _, _, glyphes = _polices()

    def dessinable(c: str) -> bool:
        if glyphes is not None:
            return ord(c) in glyphes
        try:
            c.encode("cp1252")
            return True
        except UnicodeEncodeError:
            return False

    return "".join(c if c in "\n\t" or dessinable(c) else EQUIVALENTS.get(c, "?") for c in str(texte))


def _ancre(ref: str) -> str:
    return "src_" + re.sub(r"[^A-Za-z0-9_]", "-", ref)


def _valeur(ref: dict) -> str:
    return escape(_propre(ref["valeur"])).replace(" ", "\u00a0")   # un montant ne se coupe pas en fin de ligne


def _riche(texte: str, refs: dict[str, dict], cites: list[str]) -> str:
    """Texte du modèle en mini-HTML de reportlab : chaque référence devient la valeur exacte, liée à sa source."""
    morceaux, debut = [], 0
    for m in REF.finditer(texte):
        morceaux.append(escape(_propre(texte[debut:m.start()])))
        ref = refs.get(m.group(1))
        if ref is None:
            morceaux.append('<font color="#9B1C1C">[donnée inconnue]</font>')
        else:
            if m.group(1) not in cites:
                cites.append(m.group(1))
            morceaux.append(f'<a href="#{_ancre(m.group(1))}" color="{ACCENT}"><b>{_valeur(ref)}</b></a>')
        debut = m.end()
    morceaux.append(escape(_propre(texte[debut:])))
    return "".join(morceaux)


def _date(iso: str | None) -> str:
    try:
        d = datetime.fromisoformat(iso) if iso else datetime.now()
    except ValueError:
        return iso or ""
    return f"{d.day} {MOIS[d.month - 1]} {d.year} à {d:%H:%M}"


class _Signet(Flowable):
    """Entrée du sommaire du lecteur PDF (panneau latéral)."""

    def __init__(self, titre: str, cle: str):
        super().__init__()
        self.titre, self.cle = titre, cle

    def wrap(self, *args):
        return 0, 0

    def draw(self):
        self.canv.bookmarkPage(self.cle)
        self.canv.addOutlineEntry(self.titre, self.cle, level=0)


def _canevas(entreprise: str, police: str):
    """Canevas qui numérote les pages (« page 2 / 5 ») et pose l'en-tête et le pied de page."""

    class Canevas(canvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._pages: list[dict] = []

        def showPage(self):
            self._pages.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._pages)
            for etat in self._pages:
                self.__dict__.update(etat)
                self._habillage(total)
                super().showPage()
            super().save()

        def _habillage(self, total: int):
            largeur, hauteur = A4
            self.setFont(police, 7.5)
            self.setFillColor(colors.HexColor(GRIS))
            self.setStrokeColor(colors.HexColor(LIGNE))
            if self._pageNumber > 1:
                self.drawString(18 * mm, hauteur - 12 * mm, _propre(f"VALEXIA · Rapport financier · {entreprise}"))
                self.line(18 * mm, hauteur - 13.5 * mm, largeur - 18 * mm, hauteur - 13.5 * mm)
            self.line(18 * mm, 13 * mm, largeur - 18 * mm, 13 * mm)
            self.drawString(18 * mm, 9 * mm, _propre("Rédigé par IA à partir des seuls calculs du moteur VALEXIA. "
                                                     "À relire avant diffusion."))
            self.drawRightString(largeur - 18 * mm, 9 * mm, f"Page {self._pageNumber} / {total}")

    return Canevas


def _formule_lisible(formule: str, glossaire: dict) -> str:
    termes = glossaire.get("terms", {})
    return re.sub(r"[A-Z][A-Z0-9_]*(?:\.\d+)?", lambda m: termes.get(m.group(0), {}).get("label", m.group(0)), formule)


def _origine(ref: dict, glossaire: dict) -> str:
    """D'où vient le chiffre, commun à tous les exercices : ligne de la liasse, ou calcul."""
    terme = glossaire.get("terms", {}).get(ref["cle"], {})
    if ref["nature"] == "donnee":
        return f"Liasse fiscale, ligne {terme['liasse']}" if terme.get("liasse") else "Liasse fiscale"
    if ref["nature"] in ("agregat", "ratio"):
        formule = {"TRESO_NETTE": "TRESO − CBC"}.get(ref["cle"], terme.get("formula"))
        texte = f"= {_formule_lisible(formule, glossaire)}" if formule else "Calcul du moteur"
        return f"Ratio {ref['cle']} {texte}" if ref["nature"] == "ratio" else texte
    if ref["cle"] == "CONFIANCE":
        return "Confidence Score : complétude des données, qualité de l'extraction, cohérence comptable, actualité"
    return f"Moteur VALEXIA (paramètres versionnés, rapport {VERSION})"


def _detail_exercice(ref: dict, fichiers: dict[int, str]) -> str:
    """Ce qui change d'un exercice à l'autre : page et fichier pour une donnée lue, appréciation pour un ratio."""
    if ref["nature"] == "donnee" and ref.get("page"):
        fichier = fichiers.get(ref.get("pdf_exercise") or ref["exercise_id"])
        return f"page {ref['page']}" + (f" de {fichier}" if fichier else "")
    if ref.get("appreciation") in APPRECIATION:
        return APPRECIATION[ref["appreciation"]]
    return ""


def pdf(faits: dict, rapport: Rapport, controle: dict, refs: dict[str, dict], glossaire: dict,
        fichiers: dict[int, str], modele: str = "modèle de langage", genere_le: str | None = None) -> bytes:
    """Le rapport en PDF (octets). fichiers : nom du PDF d'origine de chaque exercice, par identifiant."""
    normale, grasse, _ = _polices()
    largeur = A4[0] - 36 * mm
    cites: list[str] = []
    r = lambda texte: _riche(texte, refs, cites)  # noqa: E731

    base = ParagraphStyle("base", fontName=normale, fontSize=9.5, leading=13.6, textColor=colors.HexColor(TEXTE))
    petit = ParagraphStyle("petit", parent=base, fontSize=8, leading=10.5, textColor=colors.HexColor(GRIS))
    etiquette = ParagraphStyle("etiquette", parent=petit, fontName=grasse, fontSize=7.5, leading=9.5)
    titre_doc = ParagraphStyle("titre_doc", parent=base, fontName=grasse, fontSize=21, leading=25)
    section = ParagraphStyle("section", parent=base, fontName=grasse, fontSize=12.5, leading=16, spaceBefore=14,
                             spaceAfter=6, textColor=colors.HexColor(ACCENT))
    sous_section = ParagraphStyle("sous_section", parent=base, fontName=grasse, fontSize=10.5, leading=14,
                                  spaceBefore=8, spaceAfter=3)
    fort = ParagraphStyle("fort", parent=base, fontName=grasse, fontSize=11.5, leading=15)
    droite = ParagraphStyle("droite", parent=base, alignment=TA_RIGHT)

    moteur = faits["moteur"]
    exercices = faits["exercices_analyses"]
    classe = (moteur.get("score_global") or {}).get("niveau") or refs.get(f"SCORE_{exercices[-1]}", {}).get(
        "valeur", "")[-2:-1]
    fond, encre = TONS.get(CLASSE_TON.get(classe, ""), ("#E6F2F0", ACCENT))

    def bloc(contenu, fond_bloc, bordure=None, marge=10):
        t = Table([[contenu]], colWidths=[largeur])
        style = [("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(fond_bloc)),
                 ("LEFTPADDING", (0, 0), (-1, -1), marge + 2), ("RIGHTPADDING", (0, 0), (-1, -1), marge + 2),
                 ("TOPPADDING", (0, 0), (-1, -1), marge), ("BOTTOMPADDING", (0, 0), (-1, -1), marge),
                 ("ROUNDEDCORNERS", [6, 6, 6, 6])]
        if bordure:
            style.append(("LINEBEFORE", (0, 0), (0, -1), 3, colors.HexColor(bordure)))
        t.setStyle(TableStyle(style))
        return t

    def titre_section(texte: str, cle: str):
        return [CondPageBreak(30 * mm), _Signet(texte, cle), Paragraph(escape(texte), section)]

    histoire: list = []
    # ---- en-tête
    histoire += [
        _Signet("Synthèse", "synthese"),
        Paragraph(f'<font color="{ACCENT}">VALEXIA · RAPPORT FINANCIER</font>', etiquette),
        Spacer(1, 3),
        Paragraph(escape(_propre(faits["entreprise"])), titre_doc),
        Paragraph(escape(_propre(f"Exercices {', '.join(map(str, exercices))} · rédigé par IA ({modele}) "
                                 f"le {_date(genere_le)}")), petit),
        Spacer(1, 10),
    ]
    # ---- verdict
    histoire.append(bloc([Paragraph(f'<font color="{encre}">VERDICT</font>', etiquette), Spacer(1, 3),
                          Paragraph(r(rapport.titre), ParagraphStyle("verdict", parent=fort, fontSize=13.5,
                                                                     leading=17, textColor=colors.HexColor(encre))),
                          Spacer(1, 5), Paragraph(r(rapport.synthese), base)], fond, marge=12))
    histoire.append(Spacer(1, 8))
    # ---- indicateurs du moteur
    cellule = lambda libelle, valeur: [Paragraph(escape(libelle), petit), Paragraph(valeur, fort)]  # noqa: E731
    score = refs.get("SCORE_GLOBAL") or refs.get(f"SCORE_{exercices[-1]}")
    confiance = refs.get("CONFIANCE")
    indicateurs = [
        cellule("Score global", f'<font color="{encre}">{_valeur(score)}</font>' if score else "—"),
        cellule("Recommandation du moteur", escape(_propre(moteur["recommandation"]))),
        cellule("Confidence Score", _valeur(confiance) if confiance else "—"),
        cellule("Exercices", " · ".join(map(str, exercices))),
    ]
    if score:
        cites.append(score["id"])
    if confiance:
        cites.append("CONFIANCE")
    t = Table([indicateurs], colWidths=[largeur * 0.22, largeur * 0.34, largeur * 0.2, largeur * 0.24])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3F5F5")),
                           ("LINEAFTER", (0, 0), (-2, -1), 0.6, colors.white), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("ROUNDEDCORNERS", [6, 6, 6, 6])]))
    histoire.append(t)
    # ---- contrôle
    anomalies = []
    if controle.get("references_inconnues"):
        anomalies.append("références inconnues : " + ", ".join(controle["references_inconnues"]))
    if controle.get("nombres_non_verifies"):
        anomalies.append("nombres écrits par l'IA au lieu d'être cités : " + ", ".join(controle["nombres_non_verifies"]))
    if anomalies:
        histoire += [Spacer(1, 8), bloc(Paragraph("<b>À vérifier</b> : " + escape(_propre(" ; ".join(anomalies))) + ".",
                                                  base), TONS["medium"][0], TONS["medium"][1], marge=8)]
    histoire += [Spacer(1, 6), Paragraph(escape(_propre(
        "Chaque chiffre en couleur vient du moteur VALEXIA, pas de l'IA : un clic mène à sa source en annexe "
        "(ligne et page de la liasse, ou calcul).")), petit)]

    # ---- chiffres clés
    histoire += titre_section("Chiffres clés", "chiffres")
    lignes = [[Paragraph("", petit)] + [Paragraph(f"<b>{ex}</b>", ParagraphStyle("e", parent=petit, alignment=TA_RIGHT))
                                        for ex in exercices]]
    for cle, libelle in CHIFFRES_CLES.items():
        cellules, present = [], False
        for ex in exercices:
            ref = refs.get(f"{cle}_{ex}")
            if ref is None:
                cellules.append(Paragraph("—", droite))
                continue
            present = True
            if ref["id"] not in cites:
                cites.append(ref["id"])
            couleur = "#B3261E" if ref["brut"] < 0 else TEXTE
            cellules.append(Paragraph(f'<a href="#{_ancre(ref["id"])}" color="{couleur}">{_valeur(ref)}</a>', droite))
        if present:
            lignes.append([Paragraph(escape(libelle), base)] + cellules)
    t = Table(lignes, colWidths=[largeur * 0.34] + [largeur * 0.66 / len(exercices)] * len(exercices), repeatRows=1)
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor(ACCENT)),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8F8")]),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    histoire.append(t)

    # ---- points forts et de vigilance
    def points(liste, couleur_de, etiquette_de):
        lignes, style = [], [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (1, 0), (1, -1), 10),
                             ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                             ("LINEBELOW", (1, 0), (1, -2), 0.4, colors.HexColor(LIGNE)),
                             ("LINEBELOW", (0, 0), (0, -2), 4, colors.white)]   # coupe la barre entre deux points
        for i, p in enumerate(liste):
            tag = etiquette_de(p)
            entete = f"<b>{r(p.titre)}</b>" + (f'  <font size="7.5" color="{couleur_de(p)}"><b>{tag}</b></font>'
                                                if tag else "")
            lignes.append(["", Paragraph(entete + "<br/>" + r(p.detail), base)])
            style.insert(0, ("BACKGROUND", (0, i), (0, i), colors.HexColor(couleur_de(p))))
        if not lignes:
            return Paragraph("Aucun.", petit)
        t = Table(lignes, colWidths=[3, largeur - 3])
        t.setStyle(TableStyle(style))
        return t

    histoire += titre_section("Points forts", "forts")
    histoire.append(points(rapport.points_forts, lambda p: "#1E7B45", lambda p: ""))
    histoire += titre_section("Points de vigilance", "vigilance")
    histoire.append(points(rapport.points_de_vigilance, lambda p: GRAVITE.get(p.gravite, GRAVITE["attention"])[1],
                           lambda p: GRAVITE.get(p.gravite, GRAVITE["attention"])[0]))

    # ---- analyse par thème
    histoire += titre_section("Analyse par thème", "analyse")
    for theme in rapport.analyse:
        libelle, couleur = TENDANCE.get(theme.tendance, TENDANCE["stable"])
        histoire.append(KeepTogether([
            Paragraph(f'{escape(_propre(theme.theme))}  <font size="8.5" color="{couleur}">{libelle}</font>',
                      sous_section),
            Paragraph(r(theme.analyse), base)]))

    # ---- préparer la suite
    histoire += titre_section("Préparer la suite", "suite")
    for titre, items in (("Questions à poser au cédant", rapport.questions_cedant),
                         ("Documents à demander", rapport.documents_a_demander),
                         ("Prochaines actions, dans l'ordre", rapport.prochaines_actions)):
        histoire.append(Paragraph(escape(titre), sous_section))
        if not items:
            histoire.append(Paragraph("Rien à signaler.", petit))
            continue
        t = Table([[Paragraph(f'<font color="{ACCENT}"><b>{i}</b></font>', base), Paragraph(r(x), base)]
                   for i, x in enumerate(items, 1)], colWidths=[16, largeur - 16])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (0, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5)]))
        histoire.append(t)

    # ---- annexe : sources des chiffres
    histoire += titre_section("Annexe · Sources des chiffres", "sources")
    histoire.append(Paragraph(escape(_propre(
        "Tous les chiffres du rapport sont calculés par le moteur VALEXIA à partir des liasses fiscales importées. "
        "Une donnée de la liasse se retrouve à la ligne et à la page indiquées ; un agrégat ou un ratio, par son "
        "calcul. Dans l'interface, chaque chiffre s'ouvre surligné dans son PDF.")), petit))
    histoire.append(Spacer(1, 6))
    ordre = {"donnee": 0, "agregat": 1, "ratio": 2, "score": 3, "famille": 4}
    groupes: dict[tuple, list[dict]] = {}
    for c in dict.fromkeys(cites):
        if c in refs:
            groupes.setdefault((refs[c]["nature"], refs[c]["cle"], refs[c]["libelle"]), []).append(refs[c])
    entete = [Paragraph(f"<b>{t}</b>", petit) for t in ("Chiffre", "Valeurs", "Origine")]
    lignes = [entete]
    for (nature, _, libelle), liste in sorted(groupes.items(), key=lambda g: (ordre.get(g[0][0], 9), g[0][2])):
        liste.sort(key=lambda x: x["exercice"] or 0)
        valeurs = "<br/>".join(
            f'<a name="{_ancre(x["id"])}"/>' + (f'<font color="{GRIS}">{x["exercice"]}</font>  ' if x["exercice"] else "")
            + f"<b>{_valeur(x)}</b>" for x in liste)
        details = [(x["exercice"], _detail_exercice(x, fichiers)) for x in liste]
        origine = escape(_propre(_origine(liste[0], glossaire)))
        if any(d for _, d in details):
            origine += "<br/>" + "<br/>".join(f'<font color="{GRIS}">{ex or ""}</font> {escape(_propre(d))}'
                                              for ex, d in details if d)
        lignes.append([Paragraph(escape(_propre(libelle)) + f'<br/><font size="7" color="{GRIS}">{NATURE.get(nature, "")}'
                                 "</font>", base), Paragraph(valeurs, base), Paragraph(origine, petit)])
    t = Table(lignes, colWidths=[largeur * 0.27, largeur * 0.25, largeur * 0.48], repeatRows=1)
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor(ACCENT)),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8F8")]),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 5),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    histoire.append(t)
    histoire += [Spacer(1, 12), Paragraph(escape(_propre(
        f"Texte rédigé par IA ({modele}) à partir des seuls calculs du moteur VALEXIA : l'IA interprète, elle ne "
        f"calcule pas. Rapport version {VERSION}.")), petit)]

    tampon = io.BytesIO()
    doc = BaseDocTemplate(tampon, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=20 * mm,
                          bottomMargin=19 * mm, title=_propre(f"Rapport financier – {faits['entreprise']}"),
                          author="VALEXIA", subject="Rapport financier rédigé par IA à partir du moteur VALEXIA",
                          creator="VALEXIA")
    doc.addPageTemplates([PageTemplate(id="page", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width,
                                                                doc.height, id="corps")])])
    doc.build(histoire, canvasmaker=_canevas(_propre(faits["entreprise"]), normale))
    return tampon.getvalue()
