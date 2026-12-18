"""Make a synthetic CRM for a fintech that sells funds through financial advisors, with known errors planted in it.
Every person, firm and number is invented. The answer key is written to a separate file that check.py never opens.
Usage: python3 make_data.py <seed> <folder> [records]"""
import csv, json, random, sys
from datetime import date, timedelta
from pathlib import Path

TODAY = date(2026, 12, 1)
FIELDS = "id name email phone firm city state zip owner stage created last_activity close_date pipeline_usd aum_usd".split()
FIRST = "James Robert William Elizabeth Katherine Michael Daniel Thomas Jennifer Margaret Patricia Christopher Matthew Anthony Susan Deborah Andrew Joseph Samantha Nicholas Rebecca Benjamin Alexander Victoria Priya Wei Carlos Fatima Olga Kenji Aisha Diego Ingrid Kwame Leila Marco Nadia Omar Rosa Tariq".split()
NICK = {"James":"Jim","Robert":"Bob","William":"Bill","Elizabeth":"Liz","Katherine":"Kate","Michael":"Mike","Daniel":"Dan","Thomas":"Tom","Jennifer":"Jen","Margaret":"Peggy","Patricia":"Pat","Christopher":"Chris","Matthew":"Matt","Anthony":"Tony","Susan":"Sue","Deborah":"Deb","Andrew":"Drew","Joseph":"Joe","Samantha":"Sam","Nicholas":"Nick","Rebecca":"Becky","Benjamin":"Ben","Alexander":"Alex","Victoria":"Vicky"}
LAST_A = "Hart Mercer Doyle Vance Quill Ashby Corwin Dunmore Ellery Fenwick Garrow Holt Ives Jarrett Kessler Lorne Maddox Norcross Oakes Prescott Rourke Selby Thorne Upton Wexler Yarrow Zeller Barlow Crane Drummond".split()
LAST_B = "Patel Chen Garcia Nguyen Okafor Haddad Ivanov Tanaka Mensah Rossi Silva Khan Larsen Moreau Novak Park Reyes Santos Weber Adeyemi Brandt Castillo Dimitrov Eriksen Farouk".split()
FIRMS = ["Alder Ridge Wealth","Bluewater Advisory","Cedar Point Capital","Dovetail Partners","Eastgate Private Wealth","Fairmount Advisors","Granite Harbor Wealth","Highfield Capital","Ironwood Financial","Juniper Lane Advisors","Kingsbridge Wealth","Larkspur Capital","Meridian Oak Partners","Northwind Advisory","Orchard Street Wealth","Pinecrest Financial","Quarry Hill Capital","Redstone Advisory","Silverlake Wealth","Tidewater Partners"]
PLACES = [("New York","NY","100"),("Boston","MA","021"),("Chicago","IL","606"),("Austin","TX","787"),("Dallas","TX","752"),("San Francisco","CA","941"),("Los Angeles","CA","900"),("Miami","FL","331"),("Denver","CO","802"),("Atlanta","GA","303"),("Seattle","WA","981"),("Phoenix","AZ","850"),("Philadelphia","PA","191"),("Charlotte","NC","282")]
OWNERS = ["A. Bell","C. Dorsey","E. Frost","G. Hale","I. Jensen","K. Lowe","M. Nash","O. Pryor"]
LEFT = ["Q. Ryder","S. Tate"]            # sales reps who have left the company
OPEN = ["Prospect","Contacted","Meeting","Proposal"]; CLOSED = ["Won","Lost"]

def domain(firm): return firm.lower().replace(" ", "") + ".example"
def typo(r, s):
    i = r.randrange(1, len(s) - 1)
    return r.choice([s[:i] + s[i+1:], s[:i] + s[i+1] + s[i] + s[i+2:], s[:i] + s[i] + s[i:]])

def clean(r, n):
    used, rows = set(), []
    while len(rows) < n:
        f, l, firm = r.choice(FIRST), r.choice(LAST_A + LAST_B) + r.choice(["", "", "", "-" + r.choice(LAST_B)]), r.choice(FIRMS)
        email = f"{f}.{l}@{domain(firm)}".lower()
        if email in used: email = email.replace("@", f"{r.randint(2, 99)}@")
        if email in used: continue
        used.add(email); city, st, z = r.choice(PLACES); stage = r.choices(OPEN + CLOSED, [30, 20, 15, 10, 15, 10])[0]
        created = TODAY - timedelta(days=r.randint(200, 2200))
        # closed accounts may be quiet for years, and that is not an error
        last = TODAY - timedelta(days=r.randint(0, 170 if stage in OPEN else 900)); last = max(last, created)
        close = TODAY + timedelta(days=r.randint(5, 300)) if stage in OPEN else last
        pipe = round(r.lognormvariate(12.2, 0.9), -3)
        rows.append(dict(id="", name=f"{f} {l}", email=email, phone=f"{r.randint(201, 989)}-{r.randint(200, 999)}-{r.randint(0, 9999):04d}", firm=firm, city=city, state=st, zip=f"{z}{r.randint(0, 99):02d}", owner=r.choice(OWNERS), stage=stage,
            created=created.isoformat(), last_activity=last.isoformat(), close_date=close.isoformat(), pipeline_usd=int(pipe), aum_usd=int(round(r.lognormvariate(18.6, 0.9), -5))))
    # harmless look-alikes: some offices share one phone line
    for _ in range(n // 50):
        a, b = r.sample(rows, 2); b["phone"] = a["phone"]; b["firm"] = a["firm"]
        local = b["email"].split("@")[0]; new = f"{local}@{domain(b['firm'])}"
        if new not in used: used.add(new); b["email"] = new
        else: b["email"] = f"{local}{r.randint(100, 999)}@{domain(b['firm'])}"
    return rows

def plant(r, row, kind):
    """Damage one clean row. Returns the kind of damage, for the answer key. Some are meant to be hard or impossible to see."""
    if kind == "completeness":
        f = r.choice(["email", "phone", "owner", "zip", "close_date"]); how = r.choices(["blank", "placeholder", "first name only"], [60, 30, 10])[0]
        if how == "first name only": row["name"] = row["name"].split()[0]
        else: row[f] = "" if how == "blank" else r.choice(["N/A", "TBD", "unknown", "-", "xxx", "none given"])
        return how
    if kind == "validity":
        how = r.choice(["bad email", "bad phone", "bad state", "bad stage", "bad date", "negative pipeline"])
        if how == "bad email": row["email"] = r.choice([row["email"].replace("@", ""), row["email"].replace(".example", ""), row["email"].replace("@", "@@"), row["email"].replace(".", " ", 1)])
        if how == "bad phone": row["phone"] = r.choice([row["phone"][:-1], row["phone"] + "0", "000-000-0000", "555-" + row["phone"][4:7]])
        if how == "bad state": row["state"] = r.choice(["ZZ", "XX", "N", "Tex"])
        if how == "bad stage": row["stage"] = r.choice(["Open??", "stage 3", "Meeting/Proposal"])
        if how == "bad date": row["close_date"] = r.choice(["2026-13-04", "2027-02-30", "soon", "00/00/0000"])
        if how == "negative pipeline": row["pipeline_usd"] = -row["pipeline_usd"]
        return how
    if kind == "accuracy":
        how = r.choices(["state and zip disagree", "email from another firm", "firm misspelled", "closes before it was created", "assets off by 1,000x", "pipeline digit wrong"], [22, 18, 22, 13, 13, 12])[0]
        if how == "state and zip disagree": row["state"] = r.choice([p[1] for p in PLACES if p[1] != row["state"]])
        if how == "email from another firm": row["email"] = row["email"].split("@")[0] + "@" + domain(r.choice([f for f in FIRMS if f != row["firm"]]))
        if how == "firm misspelled": row["firm"] = typo(r, row["firm"])
        if how == "closes before it was created": row["close_date"] = (date.fromisoformat(row["created"]) - timedelta(days=r.randint(5, 400))).isoformat()
        if how == "assets off by 1,000x": row["aum_usd"] = r.choice([row["aum_usd"] // 1000, row["aum_usd"] * 1000])
        if how == "pipeline digit wrong": row["pipeline_usd"] = row["pipeline_usd"] + r.choice([1, 2, 3, 5]) * 10 ** (len(str(row["pipeline_usd"])) - 1)   # looks normal: cannot be seen from the data alone
        return how
    if kind == "timeliness":
        row["stage"] = r.choice(OPEN); how = r.choices(["no activity in months", "close date already passed", "owner has left", "refreshed by an import"], [40, 30, 20, 10])[0]
        ahead = (TODAY + timedelta(days=r.randint(5, 300))).isoformat(); row["close_date"] = ahead
        if how == "no activity in months": row["last_activity"] = max(date.fromisoformat(row["created"]), TODAY - timedelta(days=r.randint(185, 800))).isoformat()
        if how == "close date already passed": row["close_date"] = (TODAY - timedelta(days=r.randint(3, 160))).isoformat()
        if how == "owner has left": row["owner"] = r.choice(LEFT)
        if how == "refreshed by an import": row["last_activity"] = TODAY.isoformat()    # stale, but an import reset the date: hidden on purpose
        return how

def duplicate(r, src):
    d = dict(src); f, l = d["name"].split(" ", 1); how = r.choices(["same email", "nickname", "typo in name", "new firm and phone"], [35, 30, 20, 15])[0]
    if how == "nickname" and f not in NICK: how = "typo in name"
    if how == "nickname": d["name"] = f"{NICK[f]} {l}"; d["email"] = f"{NICK[f]}.{l}@{domain(d['firm'])}".lower()
    if how == "typo in name": d["name"] = f"{f} {typo(r, l)}"; d["email"] = d["name"].replace(" ", ".").lower() + "@" + domain(d["firm"])
    if how == "new firm and phone":
        d["firm"] = r.choice([x for x in FIRMS if x != d["firm"]]); d["email"] = f"{f}.{l}@{domain(d['firm'])}".lower(); d["phone"] = f"{r.randint(201, 989)}-{r.randint(200, 999)}-{r.randint(0, 9999):04d}"   # could be a namesake: nearly impossible
    d["owner"] = r.choice(OWNERS); d["pipeline_usd"] = int(round(d["pipeline_usd"] * r.uniform(0.6, 1.3), -3))
    return d, how

def main(seed, folder, n=10000):
    r = random.Random(seed); out = Path(folder); out.mkdir(parents=True, exist_ok=True)
    per = n * 24 // 1000                                   # 240 of each kind in 10,000
    rows = clean(r, n - per); picks = r.sample(range(len(rows)), per * 5); truth = []
    for k, kind in enumerate(["completeness", "validity", "accuracy", "timeliness"]):
        for i in picks[k * per:(k + 1) * per]: rows[i]["_t"] = (kind, plant(r, rows[i], kind))
    for i in picks[4 * per:]:
        d, how = duplicate(r, rows[i]); d["_t"] = ("uniqueness", how); d["_src"] = rows[i]; rows.append(d)
    r.shuffle(rows)
    for i, x in enumerate(rows): x["id"] = f"A{i + 1:05d}"
    for x in rows:
        if "_t" in x: truth.append(dict(id=x["id"], kind=x["_t"][0], how=x["_t"][1], twin=x.get("_src", {}).get("id", "")))
    with open(out / "crm.csv", "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    (out / "answers.json").write_text(json.dumps(truth, indent=1))
    print(f"{len(rows)} records, {len(truth)} planted errors, in {out}")

if __name__ == "__main__": main(int(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10000)
