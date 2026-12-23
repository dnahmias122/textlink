"""12/22 rebuild of the Leads 12/21/26 call+text list.
Reads the live sheet (by header name), checks every number in GHL (read-only),
writes data.json + url.txt. One row per merchant, always."""
import base64, json, os, re, sys, time, zlib
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.join(HERE, "work"))  # all inputs/outputs with merchant data live here
sys.path.insert(0, r"C:\Python\deal_automation")
import google_auth, ghl

SHEET = "1JUFVk_q8QN36SgCrgg2RO7iGyXL5NyE7Oh7PaAEjTv0"
vals = google_auth.sheets_service().spreadsheets().values().get(
    spreadsheetId=SHEET, range="Sheet1!A1:Z400").execute()["values"]
hdr = [h.strip().lower() for h in vals[0]]
def col(row, name):
    i = hdr.index(name)
    return row[i] if i < len(row) else ""
json.dump(vals, open("sheet.json", "w", encoding="utf-8"), indent=0)

def digits(s):
    s = re.sub(r"\[.*?\]", "", s)
    d = re.sub(r"\D", "", s)
    if len(d) == 11 and d[0] == "1": d = d[1:]
    return d if len(d) == 10 and d != "0000000000" else ""

SMALL = {"OF", "AND", "THE"}
SUF = r"(,?\s+(llc|l\.l\.c\.|inc\.?|incorporated|ltd|llp|pllc|corp\.?|corporation|co\.?))+$"
def word(w):
    u = w.upper()
    if u in SMALL: return w.lower()
    if len(re.sub(r"[^A-Z]", "", u)) <= 3 and not w[:1].isdigit(): return u
    return w[:1].upper() + w[1:].lower()
def clean_co(c):
    c = re.sub(r"\(POD\)", "", c).strip()
    m = re.search(r"\bdba\b\s+(.*)$", c, re.I)
    if m: c = m.group(1)
    c = c.replace(",LLC", " LLC")
    c = re.sub(SUF, "", c, flags=re.I).strip(" ,")
    letters = re.sub(r"[^A-Za-z]", "", c)
    if letters.isupper() or letters.islower():
        c = " ".join("&".join(word(p) for p in w.split("&")) if "&" in w and len(w) <= 5 else word(w) for w in c.split())
    return c
def money(s):
    s = s.replace("$", "").replace(",", "").strip().lower()
    try: v = float(s[:-1]) * 1000 if s.endswith("k") else float(s)
    except ValueError: return s
    return f"${v/1e6:.1f}M/mo" if v >= 1e6 else f"${round(v/1000)}k/mo"

# Per-merchant fixes checked by hand; local only (work\\ is git-ignored, it holds merchant data).
_ov = json.load(open("overrides.json", encoding="utf-8"))
WARN, NO_FIRST = _ov["warn"], set(_ov["no_first"])
# "extra": more numbers for a merchant; "buttons": tagged DNC, but Dan said keep the buttons.
EXTRA, BUTTONS = _ov.get("extra", {}), set(_ov.get("buttons", []))

merchants, disc_log = [], []
for rowno, r in enumerate(vals[1:], start=2):
    co = col(r, "business name").strip()
    if not co: continue
    cand = []  # (digits, label, raw)
    for name, lab in (("confirmed", "FPS CONFIRMED CELL"), ("mobile", "phone 1"), ("phone1", "phone 2")):
        raw = col(r, name)
        d = digits(raw)
        if not d: continue
        if "disconnect" in raw.lower():
            disc_log.append(f"Row {rowno} {co}: {name} {d} marked disconnected, left out"); continue
        if "office" in raw.lower(): lab += ", office"
        if name != "confirmed" and "current cell" in raw.lower(): lab += ", current cell"
        cand.append([d, lab])
    cand += [list(x) for x in EXTRA.get(co, [])]
    phones = []
    for d, lab in cand:
        hit = next((p for p in phones if p[0] == d), None)
        if hit: hit[1] += " = " + lab
        else: phones.append([d, lab])
    owner = col(r, "owner name").strip()
    first = owner.split()[0] if owner else ""
    first = "" if first.endswith(".") else first[:1].upper() + first[1:].lower()
    cm = clean_co(co)
    if any(cm.startswith(n) for n in NO_FIRST): first = ""
    josh = col(r, "josh notes").strip().lower()
    j = "Josh: called, no answer, texted" if "no answer" in josh else ("Josh: cannot locate" if "cannot locate" in josh else ("Josh: " + col(r, "josh notes").strip() if josh else ""))
    dan = col(r, "dan notes").strip()
    st = col(r, "status").strip()
    offer = col(r, "offers").strip()
    note = " | ".join(x for x in [money(col(r, "monthly revenue")), ("Offers: " + offer) if offer else "", j, ("Dan: " + dan[:60]) if dan else "", ("Status: " + st) if st else ""] if x)
    merchants.append({"row": rowno, "co": co, "cm": cm, "first": first, "phones": phones, "note": note, "dan": dan, "offer": offer})

# Merchants with a Ribis offer go first (Dan 12/23), then the rest in sheet order.
merchants.sort(key=lambda m: "ribis" not in m["offer"].lower())

# GHL check, read-only
def lookup(d):
    c = ghl.get_contact_by_phone(d); time.sleep(0.15)
    return c
_nums = list(dict.fromkeys(p[0] for m in merchants for p in m["phones"]))
with ThreadPoolExecutor(4) as ex:
    _found = dict(zip(_nums, ex.map(lookup, _nums)))
chk = {}
for m in merchants:
    for p in m["phones"]:
        if p[0] in chk: continue
        c = _found[p[0]]
        if not c: chk[p[0]] = {"found": False}; continue
        tags = [t.lower() for t in (c.get("tags") or [])]
        perm = any(str((c.get(f) or {}).get(ch, {}).get("status", "")).lower() == "permanent"
                   for f in ("dndSettings", "inboundDndSettings") for ch in ("SMS", "all", "All")
                   if isinstance(c.get(f), dict) and isinstance((c.get(f) or {}).get(ch), dict))
        chk[p[0]] = {"found": True, "name": ((c.get("firstName") or "") + " " + (c.get("lastName") or "")).strip(),
                     "company": c.get("companyName") or "", "stop_perm": perm, "dnc": "dnc" in tags}
json.dump(chk, open("ghl_check.json", "w", encoding="utf-8"), indent=1)

out, notes = [], {"dnc": [], "stop": [], "warn": [], "none": []}
for m in merchants:
    keep = m["co"] in BUTTONS
    dnc = not keep and (any(chk[p[0]].get("dnc") and not chk[p[0]].get("stop_perm") for p in m["phones"]) or m["dan"].strip().upper() == "DNC")
    stop = any(chk[p[0]].get("stop_perm") for p in m["phones"])
    ps = []
    for d, lab in m["phones"]:
        if keep and chk[d].get("dnc") and not chk[d].get("stop_perm"): lab += ", tagged DNC in CRM"
        if d in WARN: lab = lab + " - " + WARN[d]; notes["warn"].append(f"Row {m['row']} {m['cm']} ({d[:3]}) {d[3:6]}-{d[6:]}")
        ps.append([d, lab, 2 if dnc else (1 if stop else 0)])
    if dnc: notes["dnc"].append(f"Row {m['row']} {m['cm']}")
    elif stop: notes["stop"].append(f"Row {m['row']} {m['cm']}")
    if not ps: notes["none"].append(f"Row {m['row']} {m['cm']}")
    out.append(["", m["first"], m["co"], m["note"], ps, "" if m["cm"] == m["co"] else m["cm"], m["row"]])

msg = open(os.path.join(HERE, "message.txt"), encoding="utf-8").read().strip()
data = {"k": "leads-20261221-v2", "t": "Leads 12/21", "m": msg, "w": ["Dan", "Josh"], "call": 1, "r": out}
json.dump(data, open("data.json", "w", encoding="utf-8"), indent=1)
json.dump(notes, open("notes.json", "w", encoding="utf-8"), indent=1)
co = zlib.compressobj(9, zlib.DEFLATED, -15)
z = co.compress(json.dumps(data, separators=(",", ":")).encode()) + co.flush()
url = "https://textlink-dn.pages.dev/list#z" + base64.urlsafe_b64encode(z).decode().rstrip("=")
open("url.txt", "w").write(url)

print("\n".join(disc_log))
print(f"sheet merchants {len(merchants)} | list rows {len(out)} | numbers {sum(len(x[4]) for x in out)} | url {len(url)} chars")
print("every row once:", sorted(x[6] for x in out) == list(range(2, 2 + len(out))))
print("with confirmed cell:", sum(1 for x in out if any(p[1].startswith("FPS") for p in x[4])))
for k, v in notes.items(): print(k, len(v), v)
print("--- GHL name/company per number (review for mismatches) ---")
for x in out:
    for p in x[4]:
        g = chk[p[0]]
        if g.get("found"): print(f"Row {x[6]} {x[2][:30]:30} {p[0]} [{p[1]}] -> GHL {g['name']} / {g['company']}")
