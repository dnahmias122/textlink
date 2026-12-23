"""Dan's own call+text list (Dan 12/23). Run build.py first: this reuses its data.json.
Text = the largest approval we hold, else an intro asking for a call back.
Approvals: the Offers column on the Leads sheet, else a deal added to the deal sheet in the
last 30 days. Josh's list and message.txt are not touched.
Usage: dan_list.py [--send]   (always tests the page before sending)"""
import base64, datetime, html, json, os, re, subprocess, sys, tempfile, zlib
from email.mime.text import MIMEText
from urllib.parse import unquote
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
sys.path.insert(0, r"C:\Python\deal_automation")
import config, google_auth

APPROVED = "Hi, it's Dan. We have {x} approved."
INTRO = ("Hi, it's Dan. I received your file. Before I submit to underwriting I just called so we can "
         "better understand your needs and get you the best deal possible. Please call me back.")
SHEET = "1JUFVk_q8QN36SgCrgg2RO7iGyXL5NyE7Oh7PaAEjTv0"

def largest(text):
    best = 0
    for part in re.split(r"[,\n]", text):
        if re.search(r"verbal|not an approval|declin|default", part, re.I): continue
        m = re.search(r"-\s*\$?(\d+(?:\.\d+)?)\s*([km]?)\b", part, re.I)
        if not m: continue
        v, u = float(m.group(1)), m.group(2).lower()
        best = max(best, v * 1e6 if u == "m" else v * 1000 if u == "k" or v < 1000 else v)
    return int(round(best))

norm = lambda c: re.sub(r"[^a-z0-9]", "", re.sub(r"\b(llc|inc|corp|ltd)\b", "", c.lower()))
ss = google_auth.sheets_service().spreadsheets().values()
lead = ss.get(spreadsheetId=SHEET, range="Sheet1!A1:Z400").execute()["values"]
deal = ss.get(spreadsheetId=config.SHEET_ID, range="Merchants!A1:AA6000").execute()["values"]
lh, dh = [[x.strip().lower() for x in t[0]] for t in (lead, deal)]
def cell(r, h, k):
    i = h.index(k)
    return r[i].strip() if i < len(r) else ""
def parse_day(s):
    for f in ("%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d"):
        try: return datetime.datetime.strptime(s.split()[0], f).date()
        except (ValueError, IndexError): pass
cutoff = datetime.date.today() - datetime.timedelta(days=30)
recent = [r for r in deal[1:] if cell(r, dh, "offers received") and (parse_day(cell(r, dh, "date added")) or cutoff) > cutoff]
print("recent deals with offers", len(recent))

data = json.load(open(os.path.join(WORK, "data.json"), encoding="utf-8"))
approvals = {}
for x in data["r"]:
    r = lead[x[6] - 1]
    assert cell(r, lh, "business name") == x[2], ("the sheet moved, re-run build.py", x[6], x[2])
    offers, src = cell(r, lh, "offers"), "Offers column"
    if not offers:
        em = cell(r, lh, "email1").lower(); nums = {p[0] for p in x[4]}
        for q in recent:
            ph = re.sub(r"\D", "", cell(q, dh, "phone"))[-10:]
            if norm(cell(q, dh, "company name")) == norm(x[2]) or (em and em == cell(q, dh, "email").lower()) or ph in nums:
                offers, src = cell(q, dh, "offers received"), "deal sheet"; break
    amt = largest(offers) if offers else 0
    if amt:
        approvals[x[6]] = (amt, src, offers)
        x[3] = f"APPROVED ${amt:,} | " + x[3] + ("" if src == "Offers column" else " | Offers: " + offers.replace("\n", ", "))
    # the page puts x[5] where the message says {c}, so each row can carry its own full text
    x[5] = APPROVED.replace("{x}", f"${amt:,}") if amt else INTRO
data["r"].sort(key=lambda x: x[6] not in approvals)
data["m"], data["w"], data["t"] = "{c}", ["Dan"], "Leads 12/21 - Dan"   # same "k" keeps Dan's green marks
R = data["r"]
json.dump(data, open(os.path.join(WORK, "data_dan.json"), "w", encoding="utf-8"), indent=1)
co = zlib.compressobj(9, zlib.DEFLATED, -15)
z = co.compress(json.dumps(data, separators=(",", ":")).encode()) + co.flush()
url = "https://textlink-dn.pages.dev/list#z" + base64.urlsafe_b64encode(z).decode().rstrip("=")
open(os.path.join(WORK, "url_dan.txt"), "w").write(url)
for n, (a, s, o) in approvals.items(): print(f"Row {n} {next(x[2] for x in R if x[6] == n)}: ${a:,} [{s}] <- {o!r}")
print("rows", len(R), "approved", len(approvals), "intro", len(R) - len(approvals), "url chars", len(url))

# Page test: open a local copy as Dan and compare every Text link with what that row should say
page = open(os.path.join(os.path.dirname(HERE), "public", "list.html"), encoding="utf-8").read()
tp = os.path.join(WORK, "t_dan.html")
open(tp, "w", encoding="utf-8").write(page.replace("<header", '<script>localStorage.setItem("tl-me","Dan")</script><header', 1))
edge = next(p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p))
dom = subprocess.run([edge, "--headless=new", "--disable-gpu", "--user-data-dir=" + tempfile.mkdtemp(), "--virtual-time-budget=5000",
                      "--dump-dom", "file:///" + tp.replace("\\", "/") + "#" + url.split("#", 1)[1]],
                     capture_output=True, text=True, encoding="utf-8", timeout=120).stdout
got = [unquote(html.unescape(h)) for h in re.findall(r'href="(sms:\+1\d[^"]+)"', dom)]
want = [f"sms:+1{p[0]}?body={x[5]}" for x in R for p in x[4] if p[2] != 2]
shown = [int(n) for n in re.findall(r'<div class="c">Row (\d+)\.', dom)]
ok = got == want and shown == [x[6] for x in R]
print("page test:", "PASS" if ok else "FAIL", "| text links", len(got), "expected", len(want), "| rows shown", len(shown))
if not ok: sys.exit("page test failed, nothing sent")
if "--send" not in sys.argv: sys.exit()

e = html.escape
items = "".join(f"<li>Row {n} {e(next(x[2] for x in R if x[6] == n))}: <b>${a:,}</b>{'' if s == 'Offers column' else ' (from the deal sheet)'}</li>" for n, (a, s, o) in approvals.items())
notes = json.load(open(os.path.join(WORK, "notes.json"), encoding="utf-8"))
li = lambda v: ", ".join(map(e, v)) or "none"
body = f"""<p><b>Dan's own list, with your texts. Use this one instead of the shared list from this morning.</b> Josh was not sent this; his list and text are unchanged.</p>
<table cellpadding="0" cellspacing="0" border="0" style="margin:22px 0"><tr><td bgcolor="#1a73e8" style="background-color:#1a73e8;border-radius:8px;padding:14px 26px"><a href="{e(url)}" style="color:#ffffff;text-decoration:none;font-size:18px;font-weight:bold">Open Dan's call and text list</a></td></tr></table>
<p><b>With an approval ({len(approvals)}, at the top):</b><br>{e(APPROVED.replace('{x}', '$25,000'))} <i>(each merchant's own largest approval)</i></p>
<p><b>Without an approval ({len(R) - len(approvals)}):</b><br>{e(INTRO)}</p>
<p><b>Amounts used:</b></p><ul>{items}</ul>
<p>If it asks, tap Dan. Green marks you already made carry over.</p>
<ul><li><b>Texted STOP before</b> (Call and Text both work; try calling first): {li(notes['stop'])}.</li>
<li><b>DNC, no buttons:</b> {li(notes['dnc'])}.</li><li><b>No working number:</b> {li(notes['none'])}.</li>
<li><b>Number under a different business in GHL:</b> {li(notes['warn'])}.</li></ul>"""
from googleapiclient.discovery import build
g = build("gmail", "v1", credentials=google_auth.get_credentials(), cache_discovery=False).users().messages()
m = MIMEText(body, "html", "utf-8")
m["To"] = m["From"] = "ceo@bizfinfund.com"
m["Subject"] = f"DAN's call and text list: Leads 12/21, {len(approvals)} with approvals at the top"
sid = g.send(userId="me", body={"raw": base64.urlsafe_b64encode(m.as_bytes()).decode()}).execute()["id"]
open(os.path.join(WORK, "sent_id_dan.txt"), "w").write(sid)
back = g.get(userId="me", id=sid, format="full").execute()
mail = base64.urlsafe_b64decode(back["payload"]["body"]["data"]).decode()
to = next(h["value"] for h in back["payload"]["headers"] if h["name"].lower() == "to")
print("sent", sid, "to", to, "| link in delivered email matches:", html.unescape(re.search(r'href="([^"]+)"', mail).group(1)) == url)
