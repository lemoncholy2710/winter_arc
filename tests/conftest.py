import sys
from pathlib import Path

# Let the tests import pipeline/ and evaluation/ when pytest is run from the repo's root folder.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
