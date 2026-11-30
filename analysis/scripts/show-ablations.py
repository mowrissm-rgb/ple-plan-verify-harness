"""Prints ablations.csv as a compact table (no task content)."""
import csv

rows = list(csv.DictReader(open("/mnt/d/ple-harness/ablations.csv")))
print(f"{'config':<34}{'task':<26}{'score':>7} {'status':<10}{'sec':>5} {'calls':>5} {'plan':>4} {'work':>4}")
for r in rows:
    try:
        s = f"{float(r['score']):.3f}"
    except ValueError:
        s = "-"
    print(f"{r['config'][:33]:<34}{r['task'][:25]:<26}{s:>7} {r['status'][:9]:<10}{r['seconds']:>5} {r['model_calls']:>5} {r['planner_calls']:>4} {r['worker_calls']:>4}")
