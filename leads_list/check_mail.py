import os, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "work"))
import base64, re, sys, html
sys.path.insert(0, r"C:\Python\deal_automation")
import google_auth
from googleapiclient.discovery import build
g = build("gmail", "v1", credentials=google_auth.get_credentials(), cache_discovery=False)
m = g.users().messages().get(userId="me", id=open("sent_id.txt").read().strip(), format="full").execute()
def walk(p):
    if p.get("mimeType") == "text/html": return base64.urlsafe_b64decode(p["body"]["data"]).decode()
    for q in p.get("parts", []) or []:
        r = walk(q)
        if r: return r
h = walk(m["payload"])
link = html.unescape(re.search(r'href="([^"]+)"', h).group(1))
print("link in delivered email == url.txt:", link == open("url.txt").read().strip(), len(link))
