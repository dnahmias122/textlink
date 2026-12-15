"""Build a text-from-cell list link for Dan's phone.

Usage:
    python C:\\Users\\dnahm\\projects\\textlink\\build_list.py ROWS.csv MESSAGE.txt KEY "TITLE" [OUT_URL.txt]

ROWS.csv columns: phone, first, company, note   (note is shown on the row, e.g. the offer)
MESSAGE.txt: the text; write {n} where " FirstName" goes, e.g. "Hi{n}, Dan with ..."
KEY: names the green "texted" marks kept on the phone. Use a NEW key for each follow-up
     round (approvals-20261215-fu1, ...) so every round starts unmarked.
Prints the URL (and writes it to OUT_URL.txt if given). The data rides in the URL hash,
which never reaches the server; the page itself stores nothing.
"""
import base64, csv, json, re, sys

def main():
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    rows_csv, msg_txt, key, title = sys.argv[1:5]
    msg = open(msg_txt, encoding="utf-8").read().strip()
    if "{n}" not in msg:
        print("note: message has no {n}, so no first names will be filled in")
    R = []
    for r in csv.DictReader(open(rows_csv, encoding="utf-8")):
        d = re.sub(r"\D", "", r["phone"])[-10:]
        if len(d) != 10:
            print("skipped, bad phone:", r.get("company")); continue
        R.append([d, r.get("first", ""), r.get("company", ""), r.get("note", "")])
    data = {"k": key, "t": title, "m": msg, "r": R}
    h = base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).decode().rstrip("=")
    url = "https://textlink-dn.pages.dev/list#" + h
    if len(sys.argv) > 5:
        open(sys.argv[5], "w").write(url)
    print(f"{len(R)} rows, url {len(url)} chars")
    print(url)

main()
