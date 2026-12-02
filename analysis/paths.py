"""Where the analysis finds things. Run data defaults to data/runs/ (extract the
archives there, see data/README.md); set RUNS_ROOT to read a cleanroom work
directory instead, e.g. RUNS_ROOT=$TMPDIR/cleanroom."""
import os
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("RUNS_ROOT", os.path.join(REPO, "data", "runs"))
STUDY1 = os.path.join(REPO, "studies", "1-index-format")
STUDY2 = os.path.join(REPO, "studies", "2-confirmation")
OUT = os.path.join(REPO, "analysis", "out")
os.makedirs(OUT, exist_ok=True)

def runs(experiment):
    """The runs/ folder of one cleanroom experiment, by its [experiment] name."""
    return os.path.join(DATA, experiment, "runs")
