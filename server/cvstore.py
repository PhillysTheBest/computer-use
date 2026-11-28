"""Save the user's CV PDF once; every run then puts it on the H cloud browser to upload.

POST /api/cv {"name": "cv.pdf", "content_base64": "..."} saves it (PDF only, max 5 MiB);
GET /api/cv -> {"saved": bool, "name": str | None}; DELETE /api/cv forgets it.
The file stays on this machine in user-cv/ (gitignored) and is only sent to the H session of a run.
"""
import base64
import binascii
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

try:
    from hai_client import REPO_ROOT
except ImportError:  # imported as server.cvstore
    from server.hai_client import REPO_ROOT

router = APIRouter()
CV_DIR = REPO_ROOT / "user-cv"
MAX_BYTES = 5 * 1024 * 1024
REMOTE_PATH = "~/Downloads/cv.pdf"  # the only writable place on the H cloud browser


class CvIn(BaseModel):
    name: str = "cv.pdf"
    content_base64: str


def _safe(name: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._ -]", "_", name.rsplit("/", 1)[-1].rsplit("\\", 1)[-1])[:80] or "cv.pdf"
    return stem if stem.lower().endswith(".pdf") else stem + ".pdf"


def saved_cv():
    """(display name, bytes) of the saved CV, or None."""
    pdf, meta = CV_DIR / "cv.pdf", CV_DIR / "name.txt"
    if not pdf.is_file():
        return None
    return (meta.read_text(encoding="utf-8").strip() if meta.is_file() else "cv.pdf"), pdf.read_bytes()


@router.post("/api/cv")
def save_cv(body: CvIn) -> dict:
    try:
        data = base64.b64decode(body.content_base64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, "not valid base64")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "the CV must be a PDF file")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "the CV must be under 5 MB")
    CV_DIR.mkdir(exist_ok=True)
    (CV_DIR / "cv.pdf").write_bytes(data)
    (CV_DIR / "name.txt").write_text(_safe(body.name), encoding="utf-8")
    return {"saved": True, "name": _safe(body.name)}


@router.get("/api/cv")
def cv_status() -> dict:
    found = saved_cv()
    return {"saved": bool(found), "name": found[0] if found else None}


@router.delete("/api/cv")
def forget_cv() -> dict:
    for f in (CV_DIR / "cv.pdf", CV_DIR / "name.txt"):
        f.unlink(missing_ok=True)
    return {"saved": False, "name": None}
