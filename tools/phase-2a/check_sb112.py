"""Profile the published SB112 workbooks without inferring event onset labels."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

from openpyxl import load_workbook

FILES = {
    "co_sensor": "56f0fc96c5135f411dafc3513d47ac20",
    "smoke_sensor": "068af1a5176193d4a1315ba002a5d58a",
    "flame_sensor": "ea80382aa3feef465f61aa407ecbb74d",
    "cng_sensor": "58ed493edd5420a850b580aa85cac985",
    "lpg_sensor": "544b905e311e6fc74f053c76324a1c9a",
}


def file_profile(path, expected):
    content = path.read_bytes()
    # Match the archive's published identifier before parsing the file.
    if hashlib.md5(content,usedforsecurity=False).hexdigest()!=expected:
        raise ValueError(f"archive checksum differs for {path.name}")
    book=load_workbook(path,read_only=True,data_only=True)
    sheets=[]
    try:
        for sheet in book:
            rows=sheet.values
            header=[str(x) for x in next(rows)]
            samples=Counter()
            units=Counter()
            dates=Counter()
            totals=Counter()
            last=None
            for row in rows:
                at, sensor, unit, value = row[:4]
                totals["rows"]+=1
                if at is None or value is None:
                    totals["missing_time_or_value"]+=1
                if isinstance(at,str):
                    try:
                        stamp=re.sub(r"\.(\d{1,6})(?=[+-]\d{2}:\d{2}$)",lambda m: "."+m[1].ljust(6,"0"),at)
                        at=datetime.fromisoformat(stamp)
                    except ValueError:
                        pass
                if isinstance(at,datetime):
                    dates[at.date().isoformat()]+=1
                    if last and at < last:
                        totals["time_reversed"]+=1
                    if at==last:
                        totals["consecutive_duplicate_timestamp"]+=1
                    last=at
                else:
                    totals["unparsed_time"]+=1
                samples[str(sensor)]+=1
                units[str(unit)]+=1
            sheets.append(dict(header=header,counts=totals,source_dates=dates,sensors=samples,units=units))
    finally:
        book.close()
    return dict(file=path.name, bytes=len(content), sha256=hashlib.sha256(content).hexdigest(),sheets=sheets)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    cli.add_argument("report",type=Path)
    args=cli.parse_args()
    report={"source_type":"PUBLIC_REAL","archive":"https://zenodo.org/records/6616632","license":"CC BY 4.0",
            "independent_onset_rows_added":0,
            "files":[file_profile(args.directory/(name+".xlsx"),digest) for name,digest in FILES.items()]}
    args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
