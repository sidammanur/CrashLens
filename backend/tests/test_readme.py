"""The README stays short (docs/redesign/kit/MASTER_PROMPT.md, part 5): under 600 words, with Sid's paragraph slot."""

from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"


def test_readme_is_under_600_words_and_keeps_sids_slot():
    text = README.read_text()
    assert len(text.split()) < 600
    assert "<!-- Sid: why I built it -->" in text
    assert "—" not in text  # no em dashes
