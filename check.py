"""Check a CRM export for five kinds of data error, then write a fix list for each owner and a dashboard.
It sees only the CRM file and the company's own lists (firms, active reps, stages). Usage: python3 check.py <folder>"""
import csv, html, json, re, statistics, sys
from collections import defaultdict
from datetime import date
from pathlib import Path
from make_data import FIRMS, NICK, OPEN, CLOSED, OWNERS, PLACES, TODAY, domain   # company reference lists only

STALE_DAYS = 180
KINDS = ["completeness", "validity", "accuracy", "uniqueness", "timeliness"]
EMPTY = {"", "n/a", "na", "tbd", "unknown", "-", "none", "null", "xxx", "?"}
STATES = {p[1] for p in PLACES}; ZIP_STATE = {p[2]: p[1] for p in PLACES}; FULL = {v: k for k, v in NICK.items()}
BY_DOMAIN = {domain(f): f for f in FIRMS}

def day(s):
    try: return date.fromisoformat(s)
    except ValueError: return None
def blank(s): return str(s).strip().lower() in EMPTY or re.match(r"(none|not|no) (given|provided|known|available)", str(s).strip().lower()) is not None
def person(name):
    f, _, l = name.partition(" "); return FULL.get(f, f).lower(), l.lower()
def close(a, b):
    """Same word, allowing one typo: two letters swapped, or one added or dropped."""
    if a == b: return True
    if len(a) == len(b): return sorted(a) == sorted(b) and sum(x != y for x, y in zip(a, b)) == 2
    a, b = sorted((a, b), key=len); return len(b) - len(a) == 1 and any(b[:i] + b[i + 1:] == a for i in range(len(b)))

def check(rows):
    """Return a list of (record id, kind, reason)."""
    out = []; add = lambda r, k, why: out.append((r["id"], k, why))
    logs = sorted(float(r["aum_usd"]) for r in rows if float(r["aum_usd"]) > 0); mid = statistics.median(logs)
    for r in rows:
        for f in ("name", "email", "phone", "firm", "state", "zip", "owner", "stage", "close_date"):
            if blank(r[f]): add(r, "completeness", f"{f} is missing")
        if not blank(r["name"]) and " " not in r["name"].strip(): add(r, "completeness", "last name is missing")
        email_ok = re.fullmatch(r"[\w.+'-]+@[\w-]+(\.[\w-]+)+", r["email"]) is not None
        if not blank(r["email"]) and not email_ok: add(r, "validity", "email is not a real address")
        if not blank(r["phone"]) and (not re.fullmatch(r"[2-9]\d\d-[2-9]\d\d-\d{4}", r["phone"])): add(r, "validity", "phone number is not 10 valid digits")
        if not blank(r["state"]) and r["state"] not in STATES: add(r, "validity", "state code does not exist")
        if not blank(r["stage"]) and r["stage"] not in OPEN + CLOSED: add(r, "validity", "stage is not on the list")
        if float(r["pipeline_usd"]) < 0: add(r, "validity", "pipeline is negative")
        closes, made, last = day(r["close_date"]), day(r["created"]), day(r["last_activity"])
        if not blank(r["close_date"]) and not closes: add(r, "validity", "close date is not a date")
        if r["state"] in STATES and r["zip"][:3] in ZIP_STATE and ZIP_STATE[r["zip"][:3]] != r["state"]: add(r, "accuracy", "state and zip code disagree")
        if not blank(r["firm"]) and r["firm"] not in FIRMS: add(r, "accuracy", "firm name is misspelled")
        elif email_ok and BY_DOMAIN.get(r["email"].split("@")[1], r["firm"]) != r["firm"]: add(r, "accuracy", "email belongs to another firm")
        if closes and made and closes < made: add(r, "accuracy", "closes before it was created")
        aum = float(r["aum_usd"])
        if aum < mid / 60 or aum > mid * 60: add(r, "accuracy", "assets look off by a factor of 1,000")
        if r["stage"] in OPEN:
            if last and (TODAY - last).days > STALE_DAYS: add(r, "timeliness", "open deal with no activity in 6 months")
            if closes and made and made <= closes < TODAY: add(r, "timeliness", "open deal past its close date")
            if not blank(r["owner"]) and r["owner"] not in OWNERS: add(r, "timeliness", "owner has left the company")
    groups = defaultdict(list)
    for r in rows:
        if not blank(r["email"]): groups["e", r["email"].lower()].append(r)
        if not blank(r["phone"]): groups["p", r["phone"]].append(r)
    seen = set()
    for (how, _), g in groups.items():
        for i, a in enumerate(g):
            for b in g[i + 1:]:
                (fa, la), (fb, lb) = person(a["name"]), person(b["name"])
                if how == "e" or (close(fa, fb) and close(la, lb)):
                    pair = tuple(sorted((a["id"], b["id"])))
                    if pair not in seen: seen.add(pair); out.append((pair, "uniqueness", f"same person as {pair[0]}"))
    return out

def dashboard(rows, found, path):
    by = {r["id"]: r for r in rows}; money = lambda r: abs(float(r["pipeline_usd"])) if r["stage"] not in CLOSED else 0
    fix = defaultdict(list)
    for who, kind, why in found: fix[who if isinstance(who, str) else who[1]].append((kind, why))
    total = {k: (len(ids := {i for i, v in fix.items() if any(x[0] == k for x in v)}), sum(money(by[i]) for i in ids)) for k in KINDS}
    order = sorted(KINDS, key=lambda k: -total[k][1]); top = max(v[1] for v in total.values()) or 1
    worst = sorted(fix, key=lambda i: -money(by[i])); e = lambda s: html.escape(str(s))
    with open(path.parent / "fix_list.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["owner", "record", "name", "firm", "open_pipeline_usd", "problem"])
        for i in sorted(worst, key=lambda i: (by[i]["owner"], -money(by[i]))): w.writerow([by[i]["owner"], i, by[i]["name"], by[i]["firm"], int(money(by[i])), "; ".join(x[1] for x in fix[i])])
    bars = "".join(f"<tr><td>{k.title()}</td><td class=n>{total[k][0]:,}</td><td class=n>${total[k][1]/1e6:,.1f}M</td><td class=b><i style='width:{total[k][1]/top*100:.0f}%'></i></td></tr>" for k in order)
    lines = "".join(f"<tr><td>{e(i)}</td><td>{e(by[i]['name'])}</td><td>{e(by[i]['firm'])}</td><td>{e(by[i]['owner'])}</td><td class=n>${money(by[i]):,.0f}</td><td>{e('; '.join(x[1] for x in fix[i]))}</td></tr>" for i in worst[:25])
    path.write_text(f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><title>CRM data check</title><style>
body{{font:15px/1.5 system-ui,sans-serif;max-width:980px;margin:32px auto;padding:0 20px;color:#1c2430;background:#fff}}h1{{font-size:24px;margin:0}}h2{{font-size:17px;margin:32px 0 8px}}p{{margin:4px 0;color:#556}}
table{{width:100%;border-collapse:collapse}}td,th{{padding:7px 8px;border-bottom:1px solid #e4e7ec;text-align:left;font-size:14px}}.n{{text-align:right;font-variant-numeric:tabular-nums}}.b{{width:40%}}.b i{{display:block;height:14px;background:#2f6f8f;border-radius:2px}}.w{{overflow-x:auto}}</style>
<h1>CRM data check</h1><p>{len(rows):,} sample records checked, {len(fix):,} need a fix. All people, firms and amounts are invented.</p>
<h2>Open sales dollars affected, by kind of error</h2><div class=w><table><tr><th>Error<th class=n>Records<th class=n>Open pipeline<th></tr>{bars}</table></div>
<h2>Fix these first</h2><div class=w><table><tr><th>Record<th>Name<th>Firm<th>Owner<th class=n>Open pipeline<th>Problem</tr>{lines}</table></div></html>""")
    return total

def load(folder): return list(csv.DictReader(open(Path(folder) / "crm.csv", newline="")))
if __name__ == "__main__":
    d = Path(sys.argv[1]); rows = load(d); found = check(rows); t = dashboard(rows, found, d / "dashboard.html")
    for k in KINDS: print(f"{k:13} {t[k][0]:5} records  ${t[k][1]:>14,.0f} open pipeline")
