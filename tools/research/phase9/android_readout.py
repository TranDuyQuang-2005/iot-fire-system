"""ADB helper for the authorized An Tâm application. Prints only package-scoped controls."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

ADB=Path(os.environ["LOCALAPPDATA"])/"Android/Sdk/platform-tools/adb.exe"
PACKAGE="com.iotfire.monitoring"
ALLOWED=re.compile(r"(BLE|Bluetooth|An Tâm|ESP32_001|Thiết bị|Kết nối|Dashboard|Đăng nhập|Quét|Session|Wi-Fi|OLED|Phiên|Chế độ|lịch sử|cảnh báo|Cập nhật|Nhiệt độ|Độ ẩm|Kết thúc|Thông báo|Provisioning|Mạng đã lưu|mạng mới|xác thực|đã lưu|Tổng quan|Failed|Error|Thất bại|Không thể|Không có|Config|Refresh|Đã kết nối)",re.I)
DENY=re.compile(r"(@|https?://|eyJ[A-Z0-9_-]+|[A-Z0-9+/_-]{25,})",re.I)


def adb(*args,text=True):
    return subprocess.run([str(ADB),*args],check=True,capture_output=True,timeout=14,
                          encoding="utf-8" if text else None,errors="replace" if text else None).stdout


def bounded_dump():
    path="/data/local/tmp/antam-phase9-window.xml"
    try:
        adb("shell","uiautomator","dump",path)
        xml=adb("shell","cat",path)
    finally:
        adb("shell","rm","-f",path)
    return ET.fromstring(xml)


def controls():
    root=bounded_dump()
    nodes=[]
    for item in root.iter("node"):
        data=item.attrib
        s=(data.get("text") or data.get("content-desc") or "").strip()
        if data.get("package")==PACKAGE and s and len(s)<110 and ALLOWED.search(s) and not DENY.search(s):
            bounds=re.findall(r"\d+",data.get("bounds",""))
            if len(bounds)==4:
                x,y,x2,y2=map(int,bounds)
                if x2>x and y2>y:
                    nodes.append({"text":s,"x":(x+x2)//2,"y":(y+y2)//2,"clickable":data.get("clickable")=="true"})
    return nodes


def screen(out):
    focused=adb("shell","dumpsys","activity","activities")
    inside=any(PACKAGE in line for line in focused.splitlines() if "ResumedActivity" in line)
    if not inside:
        raise ValueError("An Tâm is not the resumed activity")
    out.write_bytes(adb("exec-out","screencap","-p",text=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("inspect","screen"))
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    if args.action=="inspect":
        print(json.dumps(controls(),ensure_ascii=False))
    elif args.out:
        screen(args.out)
