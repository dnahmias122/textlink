"""Deploy public/ to the Cloudflare Pages project 'textlink-dn' and verify it is live.

A static page that opens the phone's Messages app for the number after '#'
(e.g. https://textlink-dn.pages.dev/#5551234567). It stores no data: the hash never
reaches the server. Exists because Gmail strips sms: links from email.
Credentials are read from C:\\Users\\dnahm\\projects\\oakrowcapital\\.env (one copy).
"""
import json, os, subprocess, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, "public")
ENV_FILE = r"C:\Users\dnahm\projects\oakrowcapital\.env"
PROJECT = "textlink-dn"
NPX = r"C:\Program Files\nodejs\npx.cmd"
API = "https://api.cloudflare.com/client/v4"

def env():
    e = {}
    for ln in open(ENV_FILE, encoding="utf-8"):
        ln = ln.strip()
        if ln and not ln.startswith("#") and "=" in ln:
            k, v = ln.split("=", 1); e[k.strip()] = v.strip()
    return e

def api(e, path, method="GET", payload=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Authorization": "Bearer " + e["CLOUDFLARE_API_TOKEN"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def main():
    if not os.path.exists(NPX):
        raise SystemExit(f"npx not found at {NPX}")
    e = env(); acct = e["CLOUDFLARE_ACCOUNT_ID"]
    names = [p["name"] for p in api(e, f"/accounts/{acct}/pages/projects").get("result", [])]
    if PROJECT not in names:
        made = api(e, f"/accounts/{acct}/pages/projects", "POST", {"name": PROJECT, "production_branch": "main"})
        if not made.get("success"):
            raise SystemExit(f"project create failed: {made.get('errors')}")
    run_env = dict(os.environ, CLOUDFLARE_API_TOKEN=e["CLOUDFLARE_API_TOKEN"], CLOUDFLARE_ACCOUNT_ID=acct, CI="1")
    run_env["PATH"] = os.path.dirname(NPX) + os.pathsep + run_env.get("PATH", "")
    p = subprocess.run([NPX, "--yes", "wrangler@latest", "pages", "deploy", PUBLIC, "--project-name", PROJECT,
                        "--branch", "main", "--commit-dirty=true"], env=run_env, cwd=HERE,
                       capture_output=True, encoding="utf-8", errors="replace", timeout=900)
    if p.returncode != 0:
        print((p.stderr or "")[-2000:].encode("ascii", "replace").decode()); raise SystemExit(f"deploy failed rc={p.returncode}")
    sub = api(e, f"/accounts/{acct}/pages/projects/{PROJECT}")["result"]["subdomain"]
    url = f"https://{sub}/"
    body = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read().decode()
    if "Open Messages" not in body:
        raise SystemExit(f"FAILED: {url} does not serve the page")
    print(f"LIVE: {url}")

main()
