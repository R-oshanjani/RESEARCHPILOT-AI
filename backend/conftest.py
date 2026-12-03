import os
import pytest

# Prevent Windows OpenMP duplicate-library crash and ensure FAISS DLL initializes before DRF/cryptography
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
import faiss  # noqa: E402,F401

# Force SQLite and eager Celery for fast, isolated unit testing unless overridden
os.environ.setdefault("DB_ENGINE", "sqlite")
os.environ.setdefault("CELERY_TASK_ALWAYS_EAGER", "True")


@pytest.fixture(autouse=True)
def _isolated_media_and_checkpoints(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.FAISS_INDEX_DIR = tmp_path / "media" / "faiss_indexes"
    settings.LANGGRAPH_CHECKPOINT_DB = tmp_path / "media" / "checkpoints" / "langgraph.sqlite"
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
