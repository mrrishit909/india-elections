"""Step 1: constituency-level Lok Sabha results, 1962 to 2019 (TCPD) and 2024 (Election Commission of India report).

    ~/tools/venv/bin/python download.py   -> data/All_States_GE.csv.gz  data/2024_detailed.csv, results/pull.json

1962-2019: Trivedi Centre for Political Data (TCPD), Ashoka University, Lok Dhaba, file "All_States_GE" (one row per candidate per Lok Sabha constituency, general
elections and by-elections, data as on June 2023), taken from TCPD's public archive repository https://github.com/tcpd/tcpd-ld-data-archive (no login). Terms (Lok Dhaba
"Terms and Conditions", in TCPD's source tree tcpd/lokdhaba, DataDownloader/TermsConditions.html): free to download, display or include in other products for
NON-COMMERCIAL purposes, with the TCPD citation, no implied endorsement, no warranty. The repo carries no separate licence file, so this project commits only its own
aggregates (results/), never the rows. Cite: Trivedi Centre for Political Data, Ashoka University, "Lok Dhaba: TCPD Indian Elections Data, Lok Sabha (GE)".
2024: Election Commission of India (ECI) statistical report "33 - Constituency Wise Detailed Result", General Election 2024 (542 constituencies; Surat, where the
winner was elected unopposed, is not in it). The ECI site answers scripted requests with HTTP 406 (a web-application firewall) and robots.txt is not served there, so it
was NOT fetched from ECI and nothing was bypassed; a third-party copy of the ECI report is on GitHub in https://github.com/in-rolls/wasted_votes (no licence file there
either; it cannot be compared byte for byte with ECI's file, but analyze.py and check.py test its internal consistency and its party seat totals against ECI's reported ones). The
report's own disclaimer: "prepared only for academic and research purposes". Only aggregates are published here; raw files are fetched, never committed.
"""
import hashlib
import json
import ssl
import time
import urllib.request
from datetime import date
from pathlib import Path

import certifi

HERE = Path(__file__).parent
FILES = {
    "All_States_GE.csv.gz": "https://raw.githubusercontent.com/tcpd/tcpd-ld-data-archive/main/downloads/All_States/All_States_GE.csv.gz",
    "2024_detailed.csv": "https://raw.githubusercontent.com/in-rolls/wasted_votes/main/33-Constituency-Wise-Detailed-Result.csv",
}
CTX = ssl.create_default_context(cafile=certifi.where())


def main():
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "results").mkdir(exist_ok=True)
    info = {"pulled": date.today().isoformat(), "files": {}}
    for name, url in FILES.items():
        for attempt in range(4):
            try:
                raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-portfolio (Rishit Raj Mathur)"}), context=CTX, timeout=60).read(); break
            except OSError:
                if attempt == 3: raise
                time.sleep(5)
        (HERE / "data" / name).write_bytes(raw)
        info["files"][name] = {"url": url, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    (HERE / "results" / "pull.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps({k: v["bytes"] for k, v in info["files"].items()}))


if __name__ == "__main__":
    main()
