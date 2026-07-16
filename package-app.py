import zipfile
import sys

files = [
    "config.yml",
    "profiles/audiozone.yml",
    "search-parameters.yaml",
    "src/init.lua",
    "src/api.lua",
    "src/config.lua",
]

# default filename
archivefilename = "driver.zip"
if len(sys.argv) > 1:
    archivefilename = sys.argv[1]

with zipfile.ZipFile(archivefilename, "w", zipfile.ZIP_DEFLATED) as zf:
    for f in files:
        with open(f, "rb") as fh:
            data = fh.read().replace(b"\x00", b"")
        zf.writestr(f, data)