import re
from pathlib import Path

ROOT = Path(__file__).parent.parent


def test_every_marker_has_its_section():
    sources = (ROOT / "src/loglens").rglob("*.py")
    markers = {
        number
        for source in sources
        for number in re.findall(r"MATURIN-(\d{2})", source.read_text(encoding="utf-8"))
    }
    guide = (ROOT / "MIGRATION.md").read_text(encoding="utf-8")
    sections = set(re.findall(r'^<a id="(\d{2})"></a>$', guide, flags=re.MULTILINE))
    # L'exercice 00 porte sur la configuration, pas sur du code Python.
    assert sections == markers | {"00"}
