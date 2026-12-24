"""The README stays short (docs/redesign/kit/MASTER_PROMPT.md, part 5): under 600 words, with Sid's own paragraph
on why he built it, and no unfilled placeholders."""

from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"


def test_readme_is_under_600_words_and_keeps_sids_paragraph():
    text = README.read_text()
    assert len(text.split()) < 600
    assert "CrashLens started at HackTX" in text
    assert "<!-- Sid:" not in text  # every placeholder for Sid is filled in
    assert "—" not in text  # no em dashes
