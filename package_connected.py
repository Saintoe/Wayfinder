"""Create the full Windows Connected release from pinned upstream archives."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

SOURCE = Path(__file__).resolve().parent / "Wayfinder Connected"
sys.path.insert(0, str(SOURCE / "app"))
import panel

PYTHON = "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964"
PORTABLE = "c16c5187a75c4ebab14875ec69bd3e67941423b14cc9077f838d424d90a71d60"
PANEL = "Classes/TradeQuery.lua"
BUTTONS = (b"Fill from Wayfinder", b"Price All", b"Copy results for Wayfinder")
FILES = [
    "Start Wayfinder.cmd", "Read me.txt",
    *("app/" + name for name in (
        "PoB-LICENSE.md app.js bridge.py calibration.py connected.js guidance.js guide.html graph.css graph.js index.html mana.py "
        "profiles.py sockets.py panel.py passives.py picker.py planner.py pob.py server.py simple.lua style.css "
        "trade_panel.lua wrapper.lua"
    ).split()),
    *("tests/" + name for name in ("check.py", "test_bridge.py", "test_location.py", "test_portable.py", "test_profiles.py", "test_choices.py")),
]


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(runtime, portable, destination):
    for archive, pin in [(portable, PORTABLE), (runtime, PYTHON)]:
        if digest(archive) != pin:
            raise ValueError(f"Unexpected upstream archive {archive}")
    version = re.search(r"^VERSION='([a-z0-9.-]+)'", (SOURCE / "app/server.py").read_text("utf8"), re.M)[1]
    destination.mkdir(exist_ok=True, parents=True)
    result = destination / f"Wayfinder-Full-{version}-win-x64.zip"
    expected = {}
    prefix = SOURCE.name + "/"

    def add(name, data):
        key = prefix + name
        if key in expected:
            raise ValueError(f"Duplicate file {key}")
        expected[key] = panel.sha(data)
        out.writestr(key, data)

    with tempfile.NamedTemporaryFile(dir=destination, suffix=".partial", delete=False) as temp:
        path = Path(temp.name)
    try:
        with ZipFile(path, "w", ZIP_DEFLATED, compresslevel=1) as out:
            for name in FILES:
                add(name, (SOURCE / name).read_bytes())
            with ZipFile(runtime) as src:
                for name in src.namelist():
                    data = src.read(name)
                    if name == "python314._pth":
                        data += b"\r\n..\\app\r\n"
                    add("runtime/" + name, data)
            with ZipFile(portable) as src:
                for name in src.namelist():
                    data = src.read(name)
                    if name == PANEL:
                        data = panel.patched(data)
                    add("PoB/" + name, data)

        with ZipFile(path) as check:
            if set(check.namelist()) != expected.keys():
                raise ValueError("Incomplete bundle")
            for name, sha in expected.items():
                if panel.sha(check.read(name)) != sha:
                    raise ValueError(f"Corrupt file {name}")
            for name in ["runtime/pythonw.exe", "runtime/LICENSE.txt", "PoB/Path of Building-PoE2.exe",
                         "PoB/LICENSE.md", "PoB/Launch.lua", "PoB/lua51.dll", "PoB/manifest.xml"]:
                if not check.getinfo(prefix + name).file_size:
                    raise ValueError(f"Empty required file {name}")
            mod = check.read(prefix + "PoB/" + PANEL)
            if panel.sha(mod) not in panel.REVERSE or not all(label in mod for label in BUTTONS):
                raise ValueError("Missing the verified Wayfinder trade buttons")
        sha = digest(path)
        os.replace(path, result)
        result.with_suffix(".zip.sha256").write_text(f"{sha}  {result.name}\n", encoding="ascii")
        print(result, len(expected), "entries", sha)
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("python_zip", "pob_zip", "destination"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    build(args.python_zip, args.pob_zip, args.destination)
