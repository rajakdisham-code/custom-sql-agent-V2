"""Point the app at a temporary database before it is imported."""

import os
import tempfile
from pathlib import Path

os.environ["SQL_AGENT_DB"] = str(Path(tempfile.mkdtemp()) / "test.db")

from tests.sample_db import build  # noqa: E402

build(os.environ["SQL_AGENT_DB"])
