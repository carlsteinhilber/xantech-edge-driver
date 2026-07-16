#!/usr/bin/env python3
"""
fix_presentation.py – Patch the audioSourceSelector automation action
to include the missing setSource command reference, which is required
for SmartThings routines to work.
"""
import sys
import requests

BASE = "https://api.smartthings.com/v1"

token     = input("Personal access token: ").strip()
namespace = input("Namespace (e.g. artistadvance02252): ").strip()
cap_id    = f"{namespace}.audioSourceSelector"

def headers():
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

# Fetch current presentation
print(f"\nFetching current presentation for {cap_id} ...")
r = requests.get(f"{BASE}/capabilities/{cap_id}/1/presentation", headers=headers())
if r.status_code != 200:
    print(f"ERROR fetching presentation: {r.status_code} {r.text}")
    sys.exit(1)

pres = r.json()

# Extract alternatives from the existing automation action
try:
    alts = pres["automation"]["actions"][0]["list"]["alternatives"]
except (KeyError, IndexError):
    print("ERROR: could not find automation action alternatives in presentation.")
    sys.exit(1)

# Patch: add command to the automation action
pres["automation"]["actions"][0]["list"]["command"] = "setSource"
pres["automation"]["actions"][0]["list"]["argumentType"] = "string"

print("Patching automation action with setSource command ...")
r = requests.put(
    f"{BASE}/capabilities/{cap_id}/1/presentation",
    headers=headers(),
    json=pres,
)
if r.status_code not in (200, 201, 204):
    print(f"ERROR updating presentation: {r.status_code} {r.text}")
    sys.exit(1)

print("Done! Presentation updated.")
print("Try creating the routine in the ST app again.")
