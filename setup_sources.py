#!/usr/bin/env python3
"""
setup_sources.py – Configure Xantech audio sources for the SmartThings Edge driver.

This script:
  1. Prompts for your Raspberry Pi IP address and Flask port
  2. Fetches source and zone configuration directly from the Flask API
  3. Prompts for your SmartThings personal access token and namespace
  4. Creates (or updates) the custom audioSourceSelector capability
  5. Creates (or updates) its presentation (display labels)
  6. Updates src/init.lua and profiles/audiozone.yml with your namespace
  7. Updates src/config.lua with Pi IP, port, zone names, and source mappings
  8. Rebuilds driver.zip

Requirements:
  pip install requests

Get your personal access token at:
  https://account.smartthings.com/tokens

Find your namespace by running:
  smartthings capabilities --namespace
"""

import re
import sys
import zipfile
import requests

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def slugify(name: str) -> str:
    """Convert a display name to a safe lowercase enum value with no spaces."""
    s = name.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "", s)
    if not s:
        raise ValueError(f"Cannot create a slug from name: {name!r}")
    return s


def st_headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }


def api_get(token, url):
    r = requests.get(url, headers=st_headers(token))
    return r.status_code, r.json() if r.content else {}


def api_post(token, url, body):
    r = requests.post(url, headers=st_headers(token), json=body)
    return r.status_code, r.json() if r.content else {}


def api_put(token, url, body):
    r = requests.put(url, headers=st_headers(token), json=body)
    return r.status_code, r.json() if r.content else {}


ST_BASE = "https://api.smartthings.com/v1"

# ---------------------------------------------------------------------------
# Collect Pi connection info and fetch config from Flask
# ---------------------------------------------------------------------------

print("=" * 60)
print("  Xantech SmartThings Driver Setup")
print("=" * 60)
print()

print("── PyXantech Raspberry Pi ───────────────────────────────")
pi_host = input("Pi IP address (e.g. 192.168.1.30): ").strip()
while True:
    pi_port_str = input("webuiport port (default 5000): ").strip() or "5000"
    if pi_port_str.isdigit():
        pi_port = int(pi_port_str)
        break
    print("  Please enter a valid port number.")

print()
print(f"  Fetching configuration from http://{pi_host}:{pi_port}/api/config ...")

try:
    resp = requests.get(f"http://{pi_host}:{pi_port}/api/config", timeout=10)
    resp.raise_for_status()
    flask_config = resp.json()
except requests.exceptions.ConnectionError:
    print(f"  ERROR: Could not connect to {pi_host}:{pi_port}. Is the Flask app running?")
    sys.exit(1)
except requests.exceptions.HTTPError as e:
    print(f"  ERROR: {e}")
    sys.exit(1)
except Exception as e:
    print(f"  ERROR: {e}")
    sys.exit(1)

# Parse enabled sources
raw_sources = flask_config.get("sources", [])
sources = []   # list of (display_name, slug, source_num)
for s in raw_sources:
    if s.get("enabled") and s.get("name", "").strip():
        name = s["name"].strip()
        sources.append((name, slugify(name), int(s["source"])))

if not sources:
    print("  ERROR: No enabled sources found in Flask config.")
    sys.exit(1)

# Parse enabled zones
raw_zones = flask_config.get("zones", [])
zones = {}   # zone_num -> name
for z in raw_zones:
    if z.get("name", "").strip():
        zones[int(z["zone"])] = z["name"].strip()

print()
print("  Found sources:")
for name, slug, num in sources:
    print(f"    Source {num}: {name!r}  (enum: \"{slug}\")")
if zones:
    print()
    print("  Found zones:")
    for num in sorted(zones):
        print(f"    Zone {num}: {zones[num]!r}")

# ---------------------------------------------------------------------------
# SmartThings credentials
# ---------------------------------------------------------------------------

print()
print("── SmartThings ──────────────────────────────────────────")
print("  Personal access token → https://account.smartthings.com/tokens")
print("  Namespace             → run: smartthings capabilities --namespace")
print()
token     = input("Personal access token: ").strip()
namespace = input("Your namespace: ").strip()
cap_name  = "audioSourceSelector"
cap_id    = f"{namespace}.{cap_name}"

print()
print("── Summary ──────────────────────────────────────────────")
print(f"  Pi:        {pi_host}:{pi_port}")
print(f"  Namespace: {namespace}")
print(f"  Capability: {cap_id}")
print(f"  Sources:   {len(sources)} enabled")
print()
confirm = input("Proceed? [y/N]: ").strip().lower()
if confirm != "y":
    print("Aborted.")
    sys.exit(0)

# ---------------------------------------------------------------------------
# Build capability definition
# ---------------------------------------------------------------------------

enum_values = [slug for _, slug, _ in sources]

capability_body = {
    "name": cap_name,
    "attributes": {
        "source": {
            "schema": {
                "type": "object",
                "properties": {
                    "value": {
                        "type": "string",
                        "enum": enum_values,
                    }
                },
                "required": ["value"],
            }
        }
    },
    "commands": {
        "setSource": {
            "arguments": [
                {
                    "name": "source",
                    "schema": {
                        "type": "string",
                        "enum": enum_values,
                    },
                    "optional": False,
                }
            ]
        }
    },
}

# ---------------------------------------------------------------------------
# Create or update capability
# ---------------------------------------------------------------------------

print()
print(f"Checking for existing capability {cap_id} ...")

status, data = api_get(token, f"{ST_BASE}/capabilities/{cap_id}/1")

if status == 200:
    print("  Found existing capability. Updating ...")
    status, data = api_put(token, f"{ST_BASE}/capabilities/{cap_id}/1", capability_body)
    if status not in (200, 204):
        print(f"  ERROR updating capability: {status} {data}")
        sys.exit(1)
    print("  Capability updated.")
elif status == 404:
    print("  Not found. Creating new capability ...")
    status, data = api_post(token, f"{ST_BASE}/capabilities", capability_body)
    if status not in (200, 201):
        print(f"  ERROR creating capability: {status} {data}")
        sys.exit(1)
    print("  Capability created.")
else:
    print(f"  ERROR checking capability: {status} {data}")
    sys.exit(1)

# ---------------------------------------------------------------------------
# Build and upsert presentation
# ---------------------------------------------------------------------------

presentation_body = {
    "dashboard": {
        "states": [{"label": "{{source.value}}"}],
        "actions": [],
    },
    "detailView": [
        {
            "label": "Audio Source",
            "displayType": "list",
            "list": {
                "command": {
                    "name": "setSource",
                    "alternatives": [
                        {"key": slug, "value": name, "type": "active"}
                        for name, slug, _ in sources
                    ],
                    "argumentType": "string",
                },
                "state": {
                    "value": "source.value",
                    "valueType": "string",
                    "alternatives": [
                        {"key": slug, "value": name, "type": "active"}
                        for name, slug, _ in sources
                    ],
                },
            },
        }
    ],
    "automation": {
        "conditions": [
            {
                "label": "Audio Source is",
                "displayType": "list",
                "list": {
                    "value": "source.value",
                    "valueType": "string",
                    "alternatives": [
                        {"key": slug, "value": name, "type": "active"}
                        for name, slug, _ in sources
                    ],
                    "multiSelectable": False,
                },
            }
        ],
        "actions": [
            {
                "label": "Set Audio Source to",
                "displayType": "list",
                "list": {
                    "command": "setSource",
                    "argumentType": "string",
                    "alternatives": [
                        {"key": slug, "value": name, "type": "active"}
                        for name, slug, _ in sources
                    ],
                },
            }
        ],
    },
}

print(f"Updating presentation for {cap_id} ...")
status, data = api_put(
    token,
    f"{ST_BASE}/capabilities/{cap_id}/1/presentation",
    presentation_body,
)
if status not in (200, 201, 204):
    status, data = api_post(
        token,
        f"{ST_BASE}/capabilities/{cap_id}/1/presentation",
        presentation_body,
    )
if status not in (200, 201, 204):
    print(f"  ERROR updating presentation: {status} {data}")
    sys.exit(1)
print("  Presentation updated.")

# ---------------------------------------------------------------------------
# Update namespace placeholder in src/init.lua and profiles/audiozone.yml
# ---------------------------------------------------------------------------

for filepath in ("src/init.lua", "profiles/audiozone.yml"):
    print(f"Updating namespace in {filepath} ...")
    with open(filepath, "r") as f:
        content = f.read()
    updated = re.sub(r"your-namespace", namespace, content)
    if updated == content:
        print(f"  (placeholder not found — skipped)")
    else:
        with open(filepath, "w") as f:
            f.write(updated)
        print(f"  {filepath} updated.")

# ---------------------------------------------------------------------------
# Update src/config.lua
# ---------------------------------------------------------------------------

print("Updating src/config.lua ...")

with open("src/config.lua", "r") as f:
    lua = f.read()

# Update host
lua = re.sub(
    r'host\s*=\s*"[^"]*"',
    f'host          = "{pi_host}"',
    lua,
)

# Update port
lua = re.sub(
    r'port\s*=\s*\d+(\s*,\s*--[^\n]*)?',
    f'port          = {pi_port},             -- Flask app port',
    lua,
    count=1,
)

# Build and replace zones block
zone_lines = ["  zones = {"]
for num in range(1, 9):
    name = zones.get(num, f"Zone {num}")
    zone_lines.append(f'    [{num}] = "{name}",')
zone_lines.append("  },")
new_zones_block = "\n".join(zone_lines)

lua = re.sub(
    r"zones\s*=\s*\{[^}]*\},",
    new_zones_block,
    lua,
    flags=re.DOTALL,
)

# Build and replace sources block
source_lines = ["  sources = {"]
for name, slug, num in sources:
    source_lines.append(f'    [{num}] = "{slug}",   -- {name}')
source_lines.append("  },")
new_sources_block = "\n".join(source_lines)

lua = re.sub(
    r"sources\s*=\s*\{[^}]*\},",
    new_sources_block,
    lua,
    flags=re.DOTALL,
)

with open("src/config.lua", "w") as f:
    f.write(lua)

print("  src/config.lua updated.")

# ---------------------------------------------------------------------------
# Rebuild driver.zip
# ---------------------------------------------------------------------------

print("Rebuilding driver.zip ...")

files = [
    "config.yml",
    "profiles/audiozone.yml",
    "search-parameters.yaml",
    "src/init.lua",
    "src/api.lua",
    "src/config.lua",
]

with zipfile.ZipFile("driver.zip", "w", zipfile.ZIP_DEFLATED) as zf:
    for f in files:
        with open(f, "rb") as fh:
            data = fh.read().replace(b"\x00", b"")
        zf.writestr(f, data)
        print(f"  added {f} ({len(data)} bytes)")

print("  driver.zip rebuilt.")

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------

print()
print("=" * 60)
print("  All done!")
print("=" * 60)
print()
print("Next steps:")
print("  1. Upload driver.zip to your SmartThings channel:")
print("     smartthings edge:drivers:package driver.zip")
print("  2. Install on hub:")
print("     smartthings edge:drivers:install -C <channel-id> -H <hub-id>")
print("  3. Power-cycle the hub, then scan for devices in the ST app.")
print()
