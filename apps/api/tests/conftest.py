import os
import tempfile
from pathlib import Path

ROOT = Path(tempfile.mkdtemp(prefix="shorecast-tests-"))
os.environ["PERSISTENCE"] = "file"
os.environ["SHORECAST_DATA_DIR"] = str(ROOT)
os.environ["SENTINEL_EMBEDDED"] = "false"
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["JWT_SECRET"] = "test-secret-value"
os.environ["APP_ENV"] = "development"
os.environ["GROQ_API_KEY"] = ""

import pytest

from persistence.store import FileStore, set_store


@pytest.fixture(autouse=True)
def fresh_store():
    for path in ROOT.glob("*"):
        if path.is_file():
            path.unlink()
    set_store(FileStore(str(ROOT)))
    yield
