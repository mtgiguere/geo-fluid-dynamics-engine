"""The committed pages are exactly what their builders produce.

The site serves the committed HTML. A page edited by hand, or a builder changed
without a rebuild, would publish something no code stands behind. The two
builders here need only files in the repository, so CI can rebuild them.
"""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    ("builder", "page"),
    [
        ("build_prediction_receipt", "forecast.html"),
        ("build_blueprint", "blueprint.html"),
    ],
)
def test_the_published_page_is_what_its_builder_makes(
    builder: str, page: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Build the page again into a scratch folder and compare it with the one
    on the site. read_text treats Windows and Linux line endings alike, so a
    difference here is a difference a reader could see."""
    spec = importlib.util.spec_from_file_location(builder, ROOT / f"scripts/{builder}.py")
    assert spec is not None
    assert spec.loader is not None
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    rebuilt = tmp_path / page
    monkeypatch.setattr(script, "HTML_OUT", rebuilt)

    script.main()

    published = (ROOT / "web/public" / page).read_text(encoding="utf-8")
    assert rebuilt.read_text(encoding="utf-8") == published
