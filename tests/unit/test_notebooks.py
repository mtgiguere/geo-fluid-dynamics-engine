"""Published means reproducible: every notebook is saved as it was last run.

A finding points at a notebook, and a reader opens the executed copy. If the
source changed after the run, or was never run, the numbers on the screen came
from code nobody can see. Three published results once had no notebook at all.
The data is not in the repository, so this cannot re-run them; it checks that
the saved run is of this exact code, start to finish, with no errors.
"""

from pathlib import Path

import jupytext
import pytest

NOTEBOOKS = Path(__file__).resolve().parents[2] / "notebooks"
SOURCES = sorted(NOTEBOOKS.glob("*.py"))


@pytest.mark.parametrize("source", SOURCES, ids=lambda p: p.stem)
def test_the_saved_run_is_of_the_code_in_the_source(source: Path) -> None:
    """Code cells of the `.py` source, in order, against those of the executed
    `.ipynb`. Equal text means the outputs came from this code; a run number on
    every cell means none was skipped. The prose must match too: the two files
    are one document."""
    written = jupytext.read(source).cells
    saved = jupytext.read(source.with_suffix(".ipynb")).cells

    assert [(c.cell_type, c.source.strip()) for c in saved] == [
        (c.cell_type, c.source.strip()) for c in written
    ]
    code = [c for c in saved if c.cell_type == "code"]
    assert [c.source for c in code if c.execution_count is None] == []
    assert [o for c in code for o in c.outputs if o.output_type == "error"] == []
