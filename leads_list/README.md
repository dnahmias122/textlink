# Leads call + text list

1. `python build.py` - reads the Leads sheet and GHL (read-only), writes `work\\data.json` and `work\\url.txt`
2. `python test_page.py` - opens the list in headless Edge and counts the buttons
3. `python send_mail.py --send` - emails the link to Dan and Josh; edit the subject and wording first
4. `python check_mail.py` - confirms the sent link equals `work\\url.txt`
5. `python dan_list.py --send` - Dan's own list (after build.py): same intro text for everyone, approvals shown on the row and in the email only; emails Dan only

Rules: plain STOP = Call + Text with a label; other DNC = no buttons. `work\\` holds merchant data and is git-ignored.
