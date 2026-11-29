"""kmn_exact.py ist eine Kopie des Moduls zur exakten Überdeckung aus der Demo orthogonale-quadrate-demo: nach der Kopfzeile muss der Code bis auf den
Import des Zufallsgenerators mit der Quelle übereinstimmen. Liegt die Quelle nicht neben diesem Repository (CI), wird der Test übersprungen."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT.parent / "orthogonale-quadrate-demo" / "ogq_exact.py"


def body(text: str) -> str:
    return text[text.index('"""', 3) + 3:]


def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden():
    if not SOURCE.exists():
        pytest.skip("Quelle liegt nicht neben diesem Repository")
    source = body(SOURCE.read_text(encoding="utf-8")).replace("from ogq_rng import SplitMix64", "from kmn_rng import SplitMix64")
    assert body((ROOT / "kmn_exact.py").read_text(encoding="utf-8")) == source


def test_zufallsgenerator_gleich_der_quelle_falls_vorhanden():
    source = ROOT.parent / "orthogonale-quadrate-demo" / "ogq_rng.py"
    if not source.exists():
        pytest.skip("Quelle liegt nicht neben diesem Repository")
    assert (ROOT / "kmn_rng.py").read_text(encoding="utf-8") == source.read_text(encoding="utf-8")
