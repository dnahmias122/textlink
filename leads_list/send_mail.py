import os, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "work"))
if "--send" not in sys.argv:
    raise SystemExit("This emails Dan and Josh. Check the wording below, then run with --send.")
import base64, json, sys, html
from email.mime.text import MIMEText
sys.path.insert(0, r"C:\Python\deal_automation")
import google_auth
url = open("url.txt").read().strip()
n = json.load(open("notes.json", encoding="utf-8"))
d = json.load(open("data.json", encoding="utf-8"))
conf = sum(1 for x in d["r"] if any(p[1].startswith("FPS") for p in x[4]))
nums = sum(len(x[4]) for x in d["r"])
e = html.escape
li = lambda xs: ", ".join(e(x) for x in xs)
body = f"""<p><b>This replaces all earlier list emails (12/21 and both from 12/22). Use this one.</b> Sent to Dan and Josh.</p>
<p><b>All {len(d['r'])} merchants from the &quot;Leads 12/21/26&quot; sheet, one row each, in sheet order</b> (&quot;Row 2&quot; to &quot;Row 107&quot;), refreshed from the sheet this morning.</p>
<table cellpadding="0" cellspacing="0" border="0" style="margin:22px 0"><tr><td bgcolor="#1a73e8" style="background-color:#1a73e8;border-radius:8px;padding:14px 26px"><a href="{e(url)}" style="color:#ffffff;text-decoration:none;font-size:18px;font-weight:bold">Open the call and text list</a></td></tr></table>
<p><b>Numbers on each row, in this order:</b></p>
<ul>
<li><span style="background:#f9ab00;color:#000;font-weight:bold;padding:2px 6px;border-radius:4px">FPS CONFIRMED CELL</span> (yellow badge): the FastPeopleSearch confirmed cell, where we have one ({conf} merchants). It is always the first number in its row.</li>
<li><b>phone 1</b> and <b>phone 2</b>: the sheet's Mobile and Phone1 columns.</li>
<li>When two of them are the same number it shows once, labelled e.g. &quot;FPS CONFIRMED CELL = phone 1&quot;.</li>
<li>Any number marked <b>disconnected</b> on the sheet is left out. {nums} numbers in all.</li>
</ul>
<p><b>The first time you open it, tap your name (Dan or Josh).</b> The texts then say &quot;This is Dan&quot; or &quot;This is Josh&quot;. Each of you has your own green marks, and any you already made carry over.</p>
<p><b>Rows to know about:</b></p>
<ul>
<li><b>No working number</b> (every number on the sheet is marked disconnected, no confirmed cell): {li(n['none'])}. They stay on the list.</li>
<li><b>DNC, numbers shown with no buttons. Do not call or text:</b> {li(n['dnc'])}.</li>
<li><b>New: these replied STOP to our texts and now have a Text button</b>, with a red &quot;texted STOP before&quot; label. Try calling first: {li(n['stop'])}.</li>
<li><b>Number labelled WARNING</b> because GHL has it under a different business: {li(n['warn'])}.</li>
</ul>"""
m = MIMEText(body, "html", "utf-8")
m["To"] = "ceo@bizfinfund.com, josh@oakrowcapital.com"; m["From"] = "ceo@bizfinfund.com"
m["Subject"] = "UPDATED 12/22 v3 - Call and text list: Leads 12/21, all 106, STOP rows can now be texted"
svc = google_auth.get_credentials()
from googleapiclient.discovery import build
g = build("gmail", "v1", credentials=svc, cache_discovery=False)
r = g.users().messages().send(userId="me", body={"raw": base64.urlsafe_b64encode(m.as_bytes()).decode()}).execute()
print("sent id", r["id"]); open("sent_id.txt","w").write(r["id"])
