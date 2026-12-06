"""Small helper around the BrowserStack Automate REST API.

Usage (from the project root, with credentials in .env):
    python tools/browserstack_api.py plan        # parallel session limit of your plan
    python tools/browserstack_api.py validate    # check config/platforms.json against real browsers/devices
    python tools/browserstack_api.py builds      # latest builds
    python tools/browserstack_api.py sessions    # sessions of the latest build (or pass a build id)

Credentials are read from .env / environment and are never printed.
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.browserstack.com/automate"

load_dotenv(ROOT / ".env")


def _auth() -> tuple[str, str]:
    username = os.getenv("BROWSERSTACK_USERNAME")
    access_key = os.getenv("BROWSERSTACK_ACCESS_KEY")
    if not username or not access_key:
        sys.exit("BROWSERSTACK_USERNAME / BROWSERSTACK_ACCESS_KEY are not set (.env).")
    return username, access_key


def get(path: str):
    response = requests.get(f"{API}/{path}", auth=_auth(), timeout=30)
    if response.status_code == 401:
        sys.exit("401 Unauthorized: check the username/access key in .env.")
    response.raise_for_status()
    return response.json()


def plan() -> None:
    data = get("plan.json")
    for key in ("automate_plan", "parallel_sessions_max_allowed", "parallel_sessions_running",
                "queued_sessions_max_allowed", "team_parallel_sessions_max_allowed"):
        if key in data:
            print(f"{key}: {data[key]}")


def validate() -> int:
    """Return the number of platforms.json entries that don't exist on BrowserStack."""
    browsers = get("browsers.json")
    platforms = json.loads((ROOT / "config" / "platforms.json").read_text(encoding="utf-8"))
    problems = 0
    for p in platforms:
        opts = p["bstack:options"]
        name = p["browserName"].lower()
        if "deviceName" in opts:  # real mobile device
            # browsers.json names a phone's built-in browser after the platform
            # ("iphone" = Safari on iOS, "android" = Chrome on Android), while
            # WebDriver capabilities use "safari" / "chrome".
            api_name = {"safari": "iphone", "chrome": "android"}.get(name, name)
            matches = [b for b in browsers
                       if (b.get("device") or "").lower() == opts["deviceName"].lower()
                       and (b.get("browser") or "").lower() == api_name]
            versions = sorted({b["os_version"] for b in matches})
            ok = opts["osVersion"] in versions
            detail = f"device={opts['deviceName']!r} osVersion={opts['osVersion']!r}; available: {versions or 'device/browser not found'}"
        else:  # desktop
            matches = [b for b in browsers
                       if not b.get("device")
                       and b["os"].lower() == opts["os"].lower()
                       and b["os_version"].lower() == opts["osVersion"].lower()
                       and b["browser"].lower() == name]
            ok = bool(matches)
            versions = [b["browser_version"] for b in matches if b.get("browser_version")]
            newest = max(versions, key=lambda v: float(v) if v.replace(".", "", 1).isdigit() else 0) if versions else None
            detail = f"{opts['os']} {opts['osVersion']} / {p['browserName']}; newest version: {newest}"
        print(f"[{'OK ' if ok else 'BAD'}] {p['id']}: {detail}")
        problems += not ok
    return problems


def builds(limit: int = 5) -> list:
    data = get(f"builds.json?limit={limit}")
    for entry in data:
        b = entry["automation_build"]
        print(f"{b['hashed_id']}  {b['name']}  status={b['status']}  duration={b.get('duration')}s")
    return data


def sessions(build_id: str | None = None) -> None:
    if build_id is None:
        build_id = get("builds.json?limit=1")[0]["automation_build"]["hashed_id"]
    data, offset = [], 0
    while True:  # the API returns at most 100 sessions per page
        page = get(f"builds/{build_id}/sessions.json?limit=100&offset={offset}")
        data += page
        if len(page) < 100:
            break
        offset += 100
    for entry in data:
        s = entry["automation_session"]
        device = s.get("device") or f"{s.get('os')} {s.get('os_version')}"
        print(f"{s['status']:<8} {s['name']:<70} {s.get('browser')} on {device}  "
              f"reason={s.get('reason')!r}  id={s['hashed_id']}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "plan"
    if command == "plan":
        plan()
    elif command == "validate":
        sys.exit(1 if validate() else 0)
    elif command == "builds":
        builds()
    elif command == "sessions":
        sessions(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        sys.exit(__doc__)
