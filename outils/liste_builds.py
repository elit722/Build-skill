#!/usr/bin/env python3
"""Choisit ce que GitHub Actions essaie en jeu.

SCRIPTS et VERSIONS (lancement manuel) passent en premier. Sinon : lancement manuel, ou moteur changé -> banc d'essai et tous les
exemples ; seuls des builds ont changé -> ces builds seulement."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from buildkit.__main__ import charger  # noqa: E402


def git(*a):
    return subprocess.run(["git", *a], cwd=RACINE, capture_output=True, text=True)


def modifies():
    """Fichiers changés par rapport à main, ou au commit précédent sur main ; None s'il faut tout essayer."""
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        return None
    for ref in (["origin/main...HEAD"] if os.environ.get("GITHUB_REF_NAME", "main") != "main" else [os.environ.get("AVANT", ""), "HEAD~1"]):
        if ref and set(ref) != {"0"}:
            r = git("diff", "--name-only", ref)
            if r.returncode == 0:
                return r.stdout.split("\n")
    return None


def separer(nom):
    return [s for s in re.split(r"[\s,]+", os.environ.get(nom, "")) if s]


demandes, versions = separer("SCRIPTS"), separer("VERSIONS")
if any(not re.fullmatch(r"\d+(\.\d+){1,2}", v) for v in versions):
    sys.exit(f"version illisible : {versions}")
tous = sorted([*RACINE.glob("builds/*.py"), *RACINE.glob("exemples/*.py")])
moteur = False
if demandes:
    scripts = [RACINE / s for s in demandes]
else:
    m = modifies()
    moteur = m is None or any(f.startswith(("buildkit/", "tests/", ".github/workflows/verifier")) or f == "requirements.txt" for f in m)
    scripts = tous if moteur else [s for s in tous if str(s.relative_to(RACINE)) in m]
r = []
for s in scripts:
    if not re.fullmatch(r"[\w/-]+\.py", str(s.relative_to(RACINE))) or not s.exists():
        sys.exit(f"script introuvable ou nom interdit : {s}")
    for v in versions or getattr(charger(s), "EXPORT", {}).get("versions") or ["1.21"]:
        r.append({"build": str(s.relative_to(RACINE)), "nom": s.stem, "version": v})
print("builds=" + json.dumps(r))
print("moteur=" + json.dumps(moteur))
