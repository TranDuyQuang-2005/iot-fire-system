"""Open only the exact harmless test notification previously bound to this USB handset."""
import argparse
import json
import re
import time
from pathlib import Path
from android_readout import adb,bounded_dump,PACKAGE


def looked_up(marker):
    for node in bounded_dump().iter("node"):
        x=node.attrib
        if x.get("package")=="com.android.systemui" and x.get("text")==marker:
            coords=list(map(int,re.findall(r"\d+",x.get("bounds",""))))
            if len(coords)==4 and coords[2]>coords[0] and coords[3]>coords[1]:
                return ((coords[0]+coords[2])//2,(coords[1]+coords[3])//2)
    return None


def app_visible():
    return any(PACKAGE in line for line in adb("shell","dumpsys","activity","activities").splitlines()
               if "ResumedActivity" in line)


def verify(evidence,out):
    report=json.loads(evidence.read_text(encoding="utf-8"))
    attempt=next(x for x in report["attempts"] if x["mode"]=="background" and x["observation"]=="OS_NOTIFICATION_RECORD")
    marker=attempt["marker"]
    if not report["verified_recipient"] or not re.fullmatch(r"ANTAM-TEST-[a-f0-9]{8}",marker):
        raise ValueError("No qualified private test notification")
    result={"known_positive_notification":True,"opened_app":False,"exact_marker_tapped":False,
            "test_payload_in_app":False,"scope":"launch/deep link from exact app notification; no alert operation"}
    try:
        adb("shell","cmd","statusbar","expand-notifications")
        target=looked_up(marker)
        if target is None:
            # Opening the shade can reveal the latest notification under a group heading.
            adb("shell","input","swipe","500","200","500","760","350")
            target=looked_up(marker)
        if target is not None:
            adb("shell","input","tap",str(target[0]),str(target[1]))
            result["exact_marker_tapped"]=True
            time.sleep(1.1)
            result["opened_app"]=app_visible()
            if result["opened_app"]:
                result["test_payload_in_app"]=any(x.attrib.get("package")==PACKAGE and x.attrib.get("text")==marker
                                                     for x in bounded_dump().iter("node"))
    finally:
        adb("shell","cmd","statusbar","collapse")
        adb("shell","am","start","-n",PACKAGE+"/.MainActivity")
        out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    verify(a.evidence,a.out)
