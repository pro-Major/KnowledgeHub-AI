import uuid
from pathlib import Path

from knowledgehub_api.config import settings


def _root() -> Path:
    root = Path(settings.storage_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def save_bytes(filename: str, data: bytes) -> tuple[Path, uuid.UUID]:
    doc_id = uuid.uuid4()
    suffix = Path(filename).suffix.lower()
    path = _root() / f"{doc_id}{suffix}"
    path.write_bytes(data)
    return path, doc_id


def delete_file(path: str | Path) -> None:
    p = Path(path)
    if p.is_file():
        p.unlink()
