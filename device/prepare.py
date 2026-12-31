"""Create a fresh, pinned firmware tree with a user-selected private bridge."""
import argparse
from ipaddress import IPv4Address, IPv4Network
import json
from pathlib import Path
import shutil
import subprocess

REVISION = "c5d85bdd18ce835fa4e41147c4e57e9e396ceea4"
UPSTREAM = "https://github.com/78/xiaozhi-esp32.git"
HERE = Path(__file__).resolve().parent
BOARD = Path("main/boards/waveshare/esp32-s3-touch-lcd-1.83")


def private_address(lan):
    ip = IPv4Address(lan)
    if not any(ip in IPv4Network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise ValueError("Expected your bridge computer's private IPv4 address")
    return str(ip)


def customize(dest, lan):
    lan = private_address(lan)
    subprocess.run(["git", "apply", str(HERE / "honeybear.patch")], cwd=dest, check=True)
    board = dest / BOARD
    for name in ("bear_display.h", "pet.h", "honeybear_dizzy.ogg"):
        shutil.copyfile(HERE / name, board / name)
    shutil.copyfile(HERE / "dependencies.lock", dest / "dependencies.lock")
    config = board / "config.json"
    data = json.loads(config.read_text(encoding="utf-8"))
    options = list(data["builds"][0]["sdkconfig_append"])
    options.append(f'CONFIG_OTA_URL="http://{lan}:18080/xiaozhi/ota/"')
    data["builds"].insert(0, {"name":"honeybear-1.83", "sdkconfig_append":options})
    config.write_text(json.dumps(data, indent=4) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lan", required=True, type=private_address)
    parser.add_argument("--dest", default=Path("firmware"), type=Path)
    args = parser.parse_args()
    dest = args.dest.resolve()
    if dest.exists():
        parser.error("Use a new folder. Existing firmware trees are never overwritten.")
    dest.mkdir(parents=True)
    def git(*args):
        subprocess.run(["git", *args], cwd=dest, check=True)
    git("init", "-q")
    git("fetch", "--depth=1", UPSTREAM, REVISION)
    git("checkout", "--detach", REVISION)
    customize(dest, args.lan)


if __name__ == "__main__":
    main()
