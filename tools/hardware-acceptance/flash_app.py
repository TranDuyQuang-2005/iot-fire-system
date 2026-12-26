"""Flash only the verified default application slot on an approved ESP32 bench."""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
from pathlib import Path
import struct
import sys

from backup_esp32 import partition_layout, protect
from esptool.cmds import detect_chip, write_flash


def digest(value):
    return hashlib.sha256(value).hexdigest()


def upload(args):
    artifact = args.binary.read_bytes()
    original = protect(args.backup.read_bytes(), decrypt=True)
    if digest(artifact) != args.binary_sha.lower() or digest(original) != args.backup_sha.lower():
        raise ValueError("plan hash mismatch")
    table = partition_layout(original)
    app = next(p for p in table if p["name"] == "app0" and p["kind"] == 0 and p["subtype"] == 16)
    ota = next(p for p in table if p["name"] == "otadata" and p["kind"] == 1 and p["subtype"] == 0)
    selector = original[ota["start"]:ota["start"]+ota["size"]]
    erased = all(struct.unpack_from("<I",selector,i)[0] == 0xFFFFFFFF for i in (0,4096))
    # Exact factory OTA selector emitted by the pinned Arduino-ESP32 boot_app0.bin.
    default = digest(selector) == "f94c5d786a7a8fab06ac5d10e33bf37711a6697636dc037559ea19cc410a17f0"
    if app["start"] != 0x10000 or not (erased or default):
        raise ValueError("active application slot must be determined separately")
    rounded = (len(artifact)+4095)//4096*4096
    if rounded > app["size"] or original[app["start"]] != 0xE9 or artifact[0] != 0xE9:
        raise ValueError("new or rollback application image does not fit")
    expected_header=original[app["start"]:app["start"]+0x1000]
    if args.installed_binary:
        installed=args.installed_binary.read_bytes()
        if not args.installed_sha or digest(installed)!=args.installed_sha.lower():
            raise ValueError("prior installed artifact mismatch")
        expected_header=installed[:0x1000]
    print("PASS artifact, rollback hash and app0 selector preflight",file=sys.stderr,flush=True)
    with redirect_stdout(io.StringIO()):
        board = detect_chip(port=args.port, baud=115200, connect_attempts=2)
        try:
            if board.get_flash_encryption_enabled() or board.get_secure_boot_enabled():
                raise ValueError("protection flags changed")
            board = board.run_stub()
            board.flash_set_parameters(len(original))
            if board.read_flash(0x8000,0x1000) != original[0x8000:0x9000]:
                raise ValueError("partition table changed")
            if board.read_flash(ota["start"],ota["size"]) != original[ota["start"]:ota["start"]+ota["size"]]:
                raise ValueError("boot selector changed")
            if board.read_flash(app["start"],0x1000) != expected_header:
                raise ValueError("application is no longer the expected image")
            print("PASS live partition, boot selector and installed app header match reviewed artifacts",file=sys.stderr,flush=True)
            # The ROM stub is already active from readback. Calling the CLI entrypoint
            # here would try loading it a second time into its occupied RAM range.
            with args.binary.open("rb") as file:
                options=argparse.Namespace(addr_filename=[(app["start"],file)],compress=True,
                    no_compress=False,no_stub=False,encrypt=False,encrypt_files=None,erase_all=False,
                    flash_mode="keep",flash_freq="keep",flash_size="keep",force=False,
                    ignore_flash_encryption_efuse_setting=False)
                write_flash(board,options)
        finally:
            board.hard_reset()
            board._port.close()
    print(f"PASS verified application upload at 0x{app['start']:x}; {len(artifact)} bytes; SHA256 {digest(artifact)}")


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", required=True)
    ap.add_argument("--binary", type=Path, required=True)
    ap.add_argument("--backup", type=Path, required=True)
    ap.add_argument("--binary-sha", required=True)
    ap.add_argument("--backup-sha", required=True)
    ap.add_argument("--installed-binary", type=Path)
    ap.add_argument("--installed-sha")
    args=ap.parse_args()
    try:
        upload(args)
    except Exception as exc:
        message=str(exc)
        diagnostics=("Failed to connect","No serial data received","Packet content transfer stopped",
                     "Invalid head of packet","Wrong boot mode","Timed out","Corrupt data","Expected digest",
                     "Digest mismatch","Failed to write","Flash chip","MD5 of file",
                     "overlap","Invalid image","application is no longer","boot selector changed","partition table changed")
        reason=next((phrase for phrase in diagnostics if phrase.lower() in message.lower()),type(exc).__name__)
        ap.exit(1,"Upload not verified: "+reason+"\n")
