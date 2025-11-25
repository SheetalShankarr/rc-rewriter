# rc_agent.py
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional, Dict
import re, json, argparse

app = FastAPI(title="RC Rewriter", version="1.0")

# -- normalize bullets
def normalize_bullet(b: str) -> str:
    if not b or not b.strip(): return ""
    s = b.strip()
    s = re.sub(r"^[\-\*\d\.\)\s]+", "", s)       # remove bullets/numbering
    s = re.sub(r"\s+", " ", s)                   # collapse spaces
    if not re.search(r"[.!?]$", s): s += "."
    return s[0].upper() + s[1:]

def join_bullets(bullets):
    return [normalize_bullet(b) for b in bullets if b and b.strip()]

# -- paragraph makers
def root_cause_paragraph(rc_bullets: List[str]) -> str:
    s = join_bullets(rc_bullets)
    if not s: return "No root cause provided."
    if len(s) == 1: return "The root cause was that " + s[0][0].lower() + s[0][1:]
    summary = "The root cause was primarily due to " + ", ".join([x.rstrip(".") for x in s[:2]]) + "."
    details = " ".join(s[2:]) if len(s) > 2 else ""
    return (summary + " " + details).strip()

def fix_paragraph(fix_bullets: List[str]) -> str:
    s = join_bullets(fix_bullets)
    if not s: return "No root cause fix provided."
    first = s[0]
    rest = " ".join(s[1:]) if len(s) > 1 else ""
    return "To address the issue, " + first[0].lower() + first[1:] + (" " + rest if rest else "")

def learning_measures_from_keywords(rc_bullets: List[str], fix_bullets: List[str]) -> List[str]:
    text = " ".join(rc_bullets + fix_bullets).lower()
    measures = []
    if any(k in text for k in ["migration", "migrate"]):
        measures += ["Schedule large migrations during maintenance windows.", "Run migrations in smaller batches or on replicas."]
    if any(k in text for k in ["index", "missing index"]):
        measures += ["Add pre-deployment checks for missing indexes.", "Include index checks in migration tests."]
    if any(k in text for k in ["lock", "deadlock", "contention"]):
        measures += ["Add monitoring/alerts for DB locks and queue depth.", "Introduce retry/backoff for transient DB errors."]
    # fallback
    if not measures:
        measures = [
            "Add pre-deployment checks for common failure modes.",
            "Improve monitoring and alerts for relevant system metrics.",
            "Document the incident and update runbooks."
        ]
    # dedupe & limit
    seen = []
    for m in measures:
        if m not in seen:
            seen.append(m)
    return seen[:5]

def learning_paragraph(learning_bullets: List[str]) -> str:
    s = join_bullets(learning_bullets)
    if not s: return "No learning measures provided."
    return "To prevent recurrence and improve our process, we will: " + "; ".join([x.rstrip(".") for x in s]) + "."

# -- main rewrite function
def rewrite(rc: List[str], fix: List[str], learning: Optional[List[str]] = None, mode: str = "deterministic") -> Dict[str,str]:
    rc = rc or []
    fix = fix or []
    learning = learning or []
    # auto-generate learning if missing
    if not any(l.strip() for l in learning):
        learning = learning_measures_from_keywords(rc, fix)
    out = {
        "root_cause_paragraph": root_cause_paragraph(rc),
        "root_cause_fix_paragraph": fix_paragraph(fix),
        "learning_measure_paragraph": learning_paragraph(learning)
    }
    return out

# -- FastAPI model & endpoint
class Req(BaseModel):
    root_cause: Optional[List[str]] = []
    root_cause_fix: Optional[List[str]] = []
    learning_measure: Optional[List[str]] = []
    mode: Optional[str] = "deterministic"

@app.post("/rewrite")
async def rewrite_endpoint(req: Req):
    return rewrite(req.root_cause, req.root_cause_fix, req.learning_measure, req.mode)

# -- CLI
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rc", default="", help="RC bullets pipe-separated")
    parser.add_argument("--fix", default="", help="Fix bullets pipe-separated")
    parser.add_argument("--learning", default="", help="learning bullets pipe-separated (optional)")
    args = parser.parse_args()
    rc = [s.strip() for s in args.rc.split("|") if s.strip()]
    fix = [s.strip() for s in args.fix.split("|") if s.strip()]
    learning = [s.strip() for s in args.learning.split("|") if s.strip()]
    print(json.dumps(rewrite(rc, fix, learning), indent=2))
