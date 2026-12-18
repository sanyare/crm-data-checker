"""Compare what check.py found with the answer key. Usage: python3 score.py <folder>"""
import json, sys
from collections import Counter
from pathlib import Path
from check import KINDS, check, load, blank

def score(rows, truth, found):
    got = {(w, k) for w, k, _ in found}; hit = Counter(); n = Counter(); miss = Counter(); good = set()
    for t in truth:
        key = (tuple(sorted((t["id"], t["twin"]))), "uniqueness") if t["kind"] == "uniqueness" else (t["id"], t["kind"])
        n[t["kind"]] += 1
        if key in got: hit[t["kind"]] += 1; good.add(key)
        else: miss[t["kind"] + ": " + t["how"]] += 1
    return n, hit, miss, got - good
def simple(rows):
    """What a quick spreadsheet pass finds: empty cells and repeated emails."""
    out = []; first = {}
    for r in rows:
        if any(r[f] == "" for f in ("name", "email", "phone", "owner", "zip", "close_date")): out.append((r["id"], "completeness", ""))
        if r["email"] and r["email"] in first: out.append((tuple(sorted((first[r["email"]], r["id"]))), "uniqueness", ""))
        first.setdefault(r["email"], r["id"])
    return out
if __name__ == "__main__":
    rows = load(sys.argv[1]); truth = json.loads((Path(sys.argv[1]) / "answers.json").read_text()); n, hit, miss, false = score(rows, truth, check(rows))
    for k in KINDS: print(f"{k:13} caught {hit[k]} of {n[k]}")
    print(f"TOTAL caught {sum(hit.values())} of {sum(n.values())} = {sum(hit.values())/sum(n.values()):.1%}; false alarms {len(false)}")
    b = score(rows, truth, simple(rows)); print(f"Quick spreadsheet pass: {sum(b[1].values())/sum(b[0].values()):.1%}")
    print("missed:", dict(miss.most_common())); print("false alarms, examples:", list(false)[:6])
