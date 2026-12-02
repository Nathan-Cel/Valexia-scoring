"""La documentation générée à partir du code est à jour (python documentation/generer.py)."""
import importlib.util
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / "documentation"


def test_documentation_generee_a_jour():
    spec = importlib.util.spec_from_file_location("generer", DOC / "generer.py")
    generer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generer)
    assert (DOC / "donnees.md").read_text(encoding="utf-8") == generer.donnees()
    assert (DOC / "ratios.md").read_text(encoding="utf-8") == generer.ratios()
