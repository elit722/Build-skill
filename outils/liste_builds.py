#!/usr/bin/env python3
"""Liste des couples (build, version) à essayer dans GitHub Actions. Les entrées viennent de SCRIPTS et VERSIONS."""
import json
import os
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from buildkit.__main__ import charger  # noqa: E402

demandes = [s for s in re.split(r"[\s,]+", os.environ.get("SCRIPTS", "")) if s]
versions = [v for v in re.split(r"[\s,]+", os.environ.get("VERSIONS", "")) if v]
if any(not re.fullmatch(r"\d+(\.\d+){1,2}", v) for v in versions):
    sys.exit(f"version illisible : {versions}")
scripts = [RACINE / s for s in demandes] or sorted([*RACINE.glob("builds/*.py"), *RACINE.glob("exemples/*.py")])
r = []
for s in scripts:
    if not re.fullmatch(r"[\w/-]+\.py", str(s.relative_to(RACINE))) or not s.exists():
        sys.exit(f"script introuvable ou nom interdit : {s}")
    propres = getattr(charger(s), "EXPORT", {}).get("versions")
    for v in propres if propres and not demandes else versions or ["1.21"]:
        r.append({"build": str(s.relative_to(RACINE)), "nom": s.stem, "version": v})
print("builds=" + json.dumps(r))
print("versions=" + json.dumps(versions))
