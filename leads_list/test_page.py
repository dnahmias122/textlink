import os, re, subprocess, tempfile, html, sys, json
from urllib.parse import unquote
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
EDGE = next(p for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"] if os.path.exists(p))
page_path = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\dnahm\projects\textlink\public\list.html"
page = open(page_path, encoding="utf-8").read()
new = open(os.path.join(HERE, "url.txt")).read().split("#", 1)[1]
old21 = open(os.path.join(HERE, "old_url_1221.txt")).read().split("#", 1)[1]
old15 = open(r"C:\Python\deal_automation\reports\ni_close_push_20261212\text_from_cell_20261215\url_1_20261215.txt").read().strip().split("#", 1)[1]
def run(name, who, hsh):
    pre = f'<script>localStorage.clear();{"localStorage.setItem(\"tl-me\",\""+who+"\");" if who else ""}</script>'
    p = os.path.join(HERE, name + ".html")
    open(p, "w", encoding="utf-8").write(page.replace("<header", pre + "<header", 1))
    r = subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--user-data-dir=" + tempfile.mkdtemp(), "--virtual-time-budget=5000",
                        "--user-agent=Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)",
                        "--dump-dom", "file:///" + p.replace("\\", "/") + "#" + hsh], capture_output=True, text=True, encoding="utf-8", timeout=120)
    return r.stdout
data = json.load(open(os.path.join(HERE, "data.json"), encoding="utf-8"))
d = run("t_josh", "Josh", new)
rows = re.findall(r'<div class="c">Row (\d+)\. ([^<]*)</div>', d)
print("rows", len(rows), "match data:", [int(x[0]) for x in rows] == [x[6] for x in data["r"]])
print("tel", d.count('href="tel:'), "sms", d.count('href="sms:'), "| STOP labels", d.count("texted STOP before"), "| DNC labels", d.count("DNC - asked"), "| no-number rows", d.count("No working number"))
exp_tel = sum(1 for x in data["r"] for p in x[4] if p[2] != 2); exp_sms = sum(1 for x in data["r"] for p in x[4] if p[2] != 2)
print("expected tel", exp_tel, "sms", exp_sms)
sms = [unquote(html.unescape(h)) for h in re.findall(r'href="(sms:[^"]+)"', d)]
print("sample sms:", sms[0][:160])
print("placeholders left:", any(t in s for s in sms for t in ("{me}", "{name}", "{c}", "{n}")), "| Dan in Josh texts:", any("This is Dan" in s for s in sms))
d = run("t_old21", "Josh", old21); print("old 12/21 link rows", d.count('<div class="r'), "tel", d.count('href="tel:'))
d = run("t_old15", "", old15); print("old 12/15 link rows", d.count('<div class="r'), "sms", d.count('href="sms:'))
