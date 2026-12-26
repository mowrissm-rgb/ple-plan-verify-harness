#!/usr/bin/env python3
"""Offline test: which models would agy 1.4.10 run through the custom `-byom` path (rejected by the newer Gemini models)?

Usage: test-model-path.py <harness folder>
Checks the declared model_api and a list of known models against serve.py's own functions. No model call.
"""
import importlib, os, re, sys

src = os.path.abspath(sys.argv[1])
sys.path.insert(0, src)
yaml = open(os.path.join(src, "submission.yaml"), encoding="utf-8").read()
declared = re.search(r"^model_api:\s*google-cloud/(\S+)", yaml, re.M).group(1)
effort = re.search(r'^\s+AGY_EFFORT:\s*"?(\w+)"?', yaml, re.M).group(1)
os.environ.update(MODEL_NAME=declared, AGY_EFFORT=effort)
os.environ.pop("AGY_MODEL", None)
serve = importlib.import_module("serve")

failed = 0


def check(name, ok, got=""):
    global failed
    failed += not ok
    print(("PASS " if ok else "FAIL ") + name, got)


def path(model):
    os.environ["MODEL_NAME"] = model
    return serve.custom_model(), serve.model_slug()


custom, slug = path(declared)
check(f"declared model {declared} is built into agy", custom is None and not slug.endswith("-byom"), slug)
check("effort reaches the model name", slug == f"{declared.removesuffix('-preview')}-{effort}", slug)
for model in ("gemini-4-neon", "gemini-4-carbon", "gemini-4-hydrogen", "gemini-helium"):
    custom, slug = path(model)
    check(f"{model} would take the custom path", custom is not None and slug.endswith("-byom"), slug)
sys.exit(bool(failed))
