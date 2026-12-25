#!/usr/bin/env python3
"""Seed a Pebble emulator's phone-side HeadeRSS settings.

The FreshRSS/Miniflux connection is phone-side only (Clay/localStorage), so
`pebble send-app-message` cannot set it. Run this with the emulator stopped:

  python3 scripts/seed_emulator_config.py gabbro http://127.0.0.1:8765 test testpass
"""
import dbm.dumb
import json
import os
import sys

PLATFORMS = {"basalt", "chalk", "diorite", "emery", "gabbro"}


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        sys.exit(2)
    platform, url, user, password = sys.argv[1:5]
    sdk = sys.argv[5] if len(sys.argv) > 5 else "4.33.1"
    if platform not in PLATFORMS:
        print(f"unknown platform {platform!r}; choose one of {sorted(PLATFORMS)}")
        sys.exit(2)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    uuid = json.load(open(os.path.join(root, "package.json")))["pebble"]["uuid"]
    base = os.path.expanduser(
        f"~/.pebble-sdk/{sdk}/{platform}/localstorage/{uuid}")
    os.makedirs(os.path.dirname(base), exist_ok=True)
    for ext in (".dat", ".dir", ".bak"):
        try:
            os.remove(base + ext)
        except FileNotFoundError:
            pass
    store = dbm.dumb.open(base, "c")
    settings = {
        "ServerType": "freshrss",
        "ServerUrl": url,
        "User": user,
        "ApiPass": password,
        "AccentColor": 21930,
        "DarkMode": 1,
        "TouchEnabled": 0,
    }
    store["clay-settings"] = json.dumps(settings)
    store.close()
    print(f"seeded {platform} ({sdk}) -> {url} as {user}")


if __name__ == "__main__":
    main()
