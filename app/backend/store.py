"""Stockage local : une base SQLite et un dossier de PDF sous app/data/ (non versionné)."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PDF_DIR = DATA_DIR / "pdfs"
DB_PATH = DATA_DIR / "valexia.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS companies (
    id INTEGER PRIMARY KEY,
    siret TEXT NOT NULL,
    name TEXT NOT NULL,
    params TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    deleted_at TEXT
);
CREATE TABLE IF NOT EXISTS exercises (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    date_cloture TEXT NOT NULL,
    filename TEXT NOT NULL,
    pdf_file TEXT NOT NULL,
    bilan TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    deleted_at TEXT
);
CREATE TABLE IF NOT EXISTS retraitements (
    id INTEGER PRIMARY KEY,
    exercise_id INTEGER NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
    categorie TEXT NOT NULL,
    libelle TEXT NOT NULL,
    montant REAL NOT NULL,
    source TEXT,
    justification TEXT,
    statut TEXT NOT NULL DEFAULT 'propose',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS overrides_history (
    id INTEGER PRIMARY KEY,
    exercise_id INTEGER NOT NULL REFERENCES exercises(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    ancienne REAL,
    nouvelle REAL,
    motif TEXT,
    created_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init() -> None:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.executescript(SCHEMA)
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(exercises)")}
        if "overrides" not in columns:  # bases créées avant la saisie manuelle
            conn.execute("ALTER TABLE exercises ADD COLUMN overrides TEXT NOT NULL DEFAULT '{}'")
    purge_deleted()


def _remove_pdfs(names) -> None:
    for name in names:
        (PDF_DIR / name).unlink(missing_ok=True)


def purge_deleted(siret: str | None = None) -> None:
    """Supprime définitivement ce qui était dans la corbeille (annulation possible jusqu'au prochain démarrage)."""
    with db() as conn:
        where = "c.deleted_at IS NOT NULL" + (" AND c.siret = ?" if siret else "")
        args = (siret,) if siret else ()
        rows = conn.execute(
            f"SELECT e.pdf_file FROM exercises e JOIN companies c ON c.id = e.company_id WHERE {where}", args
        ).fetchall()
        conn.execute(f"DELETE FROM companies AS c WHERE {where}", args)
        if not siret:
            rows += conn.execute("SELECT pdf_file FROM exercises WHERE deleted_at IS NOT NULL").fetchall()
            conn.execute("DELETE FROM exercises WHERE deleted_at IS NOT NULL")
    _remove_pdfs(r["pdf_file"] for r in rows)


# ---------------------------------------------------------------- entreprises
def list_companies() -> list[dict]:
    with db() as conn:
        companies = conn.execute(
            "SELECT id, siret, name, created_at FROM companies WHERE deleted_at IS NULL ORDER BY created_at DESC, id DESC"
        ).fetchall()
        years = conn.execute(
            "SELECT company_id, date_cloture FROM exercises WHERE deleted_at IS NULL ORDER BY date_cloture"
        ).fetchall()
    return [
        {**dict(c), "exercices": [int(y["date_cloture"][:4]) for y in years if y["company_id"] == c["id"]]}
        for c in companies
    ]


def get_company(company_id: int) -> dict | None:
    with db() as conn:
        row = conn.execute("SELECT * FROM companies WHERE id = ? AND deleted_at IS NULL", (company_id,)).fetchone()
    return {**dict(row), "params": json.loads(row["params"])} if row else None


def find_company_by_siret(siret: str) -> dict | None:
    with db() as conn:
        row = conn.execute("SELECT * FROM companies WHERE siret = ? AND deleted_at IS NULL", (siret,)).fetchone()
    return {**dict(row), "params": json.loads(row["params"])} if row else None


def find_company_by_siren(siret: str) -> dict | None:
    """Entreprise de même SIREN (9 premiers chiffres) : le SIRET du siège change quand il déménage."""
    with db() as conn:
        row = conn.execute("SELECT * FROM companies WHERE substr(siret, 1, 9) = ? AND deleted_at IS NULL "
                           "ORDER BY id LIMIT 1", (siret[:9],)).fetchone()
    return {**dict(row), "params": json.loads(row["params"])} if row else None


def create_company(siret: str, name: str) -> int:
    purge_deleted(siret)
    with db() as conn:
        return conn.execute(
            "INSERT INTO companies (siret, name, created_at) VALUES (?, ?, ?)", (siret, name, now())
        ).lastrowid


def update_company(company_id: int, name: str | None = None, params: dict | None = None) -> None:
    with db() as conn:
        if name is not None:
            conn.execute("UPDATE companies SET name = ? WHERE id = ?", (name, company_id))
        if params is not None:
            conn.execute("UPDATE companies SET params = ? WHERE id = ?", (json.dumps(params), company_id))


def set_company_deleted(company_id: int, deleted: bool) -> bool:
    with db() as conn:
        cur = conn.execute(
            "UPDATE companies SET deleted_at = ? WHERE id = ? AND deleted_at IS " + ("NULL" if deleted else "NOT NULL"),
            (now() if deleted else None, company_id),
        )
    return cur.rowcount > 0


# ---------------------------------------------------------------- exercices
def _exercise(row: sqlite3.Row) -> dict:
    return {**dict(row), "bilan": json.loads(row["bilan"]), "notes": json.loads(row["notes"]),
            "overrides": json.loads(row["overrides"])}


def list_exercises(company_id: int) -> list[dict]:
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM exercises WHERE company_id = ? AND deleted_at IS NULL ORDER BY date_cloture", (company_id,)
        ).fetchall()
    return [_exercise(r) for r in rows]


def get_exercise(exercise_id: int, include_deleted: bool = False) -> dict | None:
    with db() as conn:
        row = conn.execute("SELECT * FROM exercises WHERE id = ?", (exercise_id,)).fetchone()
    if row is None or (row["deleted_at"] and not include_deleted):
        return None
    return _exercise(row)


def find_exercise(company_id: int, date_cloture: str) -> dict | None:
    with db() as conn:
        row = conn.execute(
            "SELECT * FROM exercises WHERE company_id = ? AND date_cloture = ? AND deleted_at IS NULL",
            (company_id, date_cloture),
        ).fetchone()
    return _exercise(row) if row else None


def add_exercise(company_id: int, bilan: dict, filename: str, pdf_file: str, notes: list[dict]) -> int:
    with db() as conn:
        return conn.execute(
            "INSERT INTO exercises (company_id, date_cloture, filename, pdf_file, bilan, notes, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (company_id, bilan["date_cloture"], filename, pdf_file, json.dumps(bilan, ensure_ascii=False),
             json.dumps(notes, ensure_ascii=False), now()),
        ).lastrowid


def set_overrides(exercise_id: int, overrides: dict, change: dict | None = None) -> None:
    """Valeurs saisies à la main pour un exercice : {donnée: valeur}.

    `change` = {key, ancienne, nouvelle, motif} : la modification est ajoutée à l'historique, dans la même transaction.
    """
    with db() as conn:
        conn.execute("UPDATE exercises SET overrides = ? WHERE id = ?", (json.dumps(overrides), exercise_id))
        if change:
            conn.execute(
                "INSERT INTO overrides_history (exercise_id, key, ancienne, nouvelle, motif, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (exercise_id, change["key"], change["ancienne"], change["nouvelle"], change.get("motif"), now()),
            )


def overrides_history(exercise_id: int) -> list[dict]:
    """Historique des valeurs saisies à la main, la plus récente en premier."""
    with db() as conn:
        rows = conn.execute(
            "SELECT key, ancienne, nouvelle, motif, created_at FROM overrides_history WHERE exercise_id = ? "
            "ORDER BY id DESC", (exercise_id,)
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- retraitements de l'EBE
RETRAITEMENT_FIELDS = ("categorie", "libelle", "montant", "source", "justification", "statut")


def list_retraitements(exercise_id: int) -> list[dict]:
    with db() as conn:
        rows = conn.execute("SELECT * FROM retraitements WHERE exercise_id = ? ORDER BY id", (exercise_id,)).fetchall()
    return [dict(r) for r in rows]


def get_retraitement(retraitement_id: int) -> dict | None:
    with db() as conn:
        row = conn.execute("SELECT * FROM retraitements WHERE id = ?", (retraitement_id,)).fetchone()
    return dict(row) if row else None


def add_retraitement(exercise_id: int, values: dict) -> int:
    with db() as conn:
        return conn.execute(
            "INSERT INTO retraitements (exercise_id, categorie, libelle, montant, source, justification, statut, "
            "created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (exercise_id, values["categorie"], values["libelle"], values["montant"], values.get("source"),
             values.get("justification"), values.get("statut", "propose"), now(), now()),
        ).lastrowid


def update_retraitement(retraitement_id: int, values: dict) -> None:
    fields = {k: v for k, v in values.items() if k in RETRAITEMENT_FIELDS}
    if not fields:
        return
    with db() as conn:
        conn.execute(f"UPDATE retraitements SET {', '.join(f'{k} = ?' for k in fields)}, updated_at = ? WHERE id = ?",
                     (*fields.values(), now(), retraitement_id))


def delete_retraitement(retraitement_id: int) -> None:
    with db() as conn:
        conn.execute("DELETE FROM retraitements WHERE id = ?", (retraitement_id,))


def set_bilan(exercise_id: int, bilan: dict) -> None:
    with db() as conn:
        conn.execute("UPDATE exercises SET bilan = ? WHERE id = ?", (json.dumps(bilan, ensure_ascii=False), exercise_id))


def exercises_without_pages() -> list[dict]:
    """Exercices importés avant l'enregistrement des pages (traçabilité)."""
    with db() as conn:
        rows = conn.execute("SELECT * FROM exercises WHERE bilan NOT LIKE '%\"pages\"%'").fetchall()
    return [_exercise(r) for r in rows]


def remove_exercise(exercise_id: int) -> None:
    """Suppression définitive (remplacement d'un exercice)."""
    with db() as conn:
        row = conn.execute("SELECT pdf_file FROM exercises WHERE id = ?", (exercise_id,)).fetchone()
        conn.execute("DELETE FROM exercises WHERE id = ?", (exercise_id,))
    if row:
        _remove_pdfs([row["pdf_file"]])


def set_exercise_deleted(exercise_id: int, deleted: bool) -> bool:
    with db() as conn:
        cur = conn.execute(
            "UPDATE exercises SET deleted_at = ? WHERE id = ? AND deleted_at IS " + ("NULL" if deleted else "NOT NULL"),
            (now() if deleted else None, exercise_id),
        )
    return cur.rowcount > 0
