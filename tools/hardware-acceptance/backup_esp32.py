"""Read an approved bench ESP32 and protect all flash bytes with Windows DPAPI."""
import argparse
from contextlib import redirect_stdout
import ctypes
from ctypes import wintypes
import hashlib
import io
import json
from pathlib import Path
import struct
import sys

from esptool.cmds import detect_chip


class Blob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("ptr", ctypes.POINTER(ctypes.c_ubyte))]


def protect(data, decrypt=False):
    memory = (ctypes.c_ubyte * len(data)).from_buffer_copy(data)
    source = Blob(len(data), memory)
    result = Blob()
    function = ctypes.windll.crypt32.CryptUnprotectData if decrypt else ctypes.windll.crypt32.CryptProtectData
    if not function(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise OSError("DPAPI protection failed")
    try:
        return ctypes.string_at(result.ptr, result.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(result.ptr, ctypes.c_void_p))


def partition_layout(raw):
    parts = []
    for offset in range(0x8000, 0x8C00, 32):
        magic, kind, subtype, start, size, label, flags = struct.unpack_from("<HBBLL16sL",raw,offset)
        if magic in (0xEBEB,0xFFFF):
            break
        if magic != 0x50AA or not size or start+size>len(raw):
            raise ValueError("unexpected partition table")
        name = label.rstrip(b"\0").decode("ascii")
        parts.append(dict(name=name,kind=kind,subtype=subtype,start=start,size=size,flags=flags))
    if not parts or not any(p["kind"]==0 for p in parts):
        raise ValueError("no readable application layout")
    return parts


def read_region(port, size, offset, length):
    with redirect_stdout(io.StringIO()):
        esp = detect_chip(port=port, baud=115200, connect_attempts=4)
        try:
            name = esp.get_chip_description()
            secure = esp.get_secure_boot_enabled()
            encrypted = esp.get_flash_encryption_enabled()
            if secure or encrypted:
                raise ValueError("secure boot or flash encryption requires board-specific recovery")
            esp = esp.run_stub()
            esp.flash_set_parameters(size)
            return name, secure, encrypted, esp.read_flash(offset,length)
        finally:
            esp.hard_reset()
            esp._port.close()


def backup(port, size, dest):
    if dest.exists():
        raise ValueError("backup already exists")
    blocks = bytearray()
    block = 256*1024
    for offset in range(0,size,block):
        name, secure, encrypted, region = read_region(port,size,offset,min(block,size-offset))
        blocks.extend(region)
        print(f"Verified flash read {len(blocks)} of {size} bytes",file=sys.stderr,flush=True)
    raw = bytes(blocks)
    if len(raw) != size:
        raise ValueError("incomplete backup")
    layout = partition_layout(raw)
    for part in layout:
        if part["kind"]==0:
            part["esp_image"] = raw[part["start"]]==0xE9
        if part["kind"]==1 and part["subtype"]==0:
            select = [struct.unpack_from("<I",raw,part["start"]+i)[0] for i in (0,4096)]
            part["ota_selector_erased"] = select==[0xFFFFFFFF,0xFFFFFFFF]
    protected = protect(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if hashlib.sha256(protect(protected,decrypt=True)).hexdigest()!=digest:
        raise ValueError("backup round-trip verification failed")
    with dest.open("xb") as file:
        file.write(protected)
    print(json.dumps(dict(chip=name,port=port,bytes=size,secure_boot=secure,flash_encryption=encrypted,
                          backup="DPAPI current Windows user",plaintext_sha256=digest,partitions=layout),indent=2))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--port",required=True)
    ap.add_argument("--bytes",type=int,required=True)
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args()
    try:
        backup(args.port,args.bytes,args.output)
    except Exception as exc:
        # esptool messages can contain hardware identifiers; expose only the exception class.
        ap.exit(1,"Backup blocked: "+type(exc).__name__+"\n")
