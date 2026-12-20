"""Run a keyboard movie against the user's unmodified ZIP on the pinned CLI."""
import argparse
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
chimera = Path(r"H:\EMULADORES\chimera Nightly 2026-12-12 (414da0c9)")
runner = chimera / "bin/chimera-run.exe"
builds = root.parent / "Builds"
game = builds / "psych-original/sonicthefunk101_40675.zip"

def digest(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_id", type=int)
    parser.add_argument("--frames", type=int, default=700)
    parser.add_argument("--press", action="append", default=[], help="frame:button, e.g. 2710:Down")
    parser.add_argument("--shot", type=int, action="append", default=[])
    parser.add_argument("--tag", default="route")
    parser.add_argument("--draw-all", action="store_true")
    args = parser.parse_args()
    assert re.fullmatch("[a-zA-Z0-9_-]+", args.tag) and args.frames > 170
    assert "414da0c9bec8a994f3ed41e0c2044f04c3d8afdb" in (chimera/"BUILD.txt").read_text()
    assert digest(game) == "5ba7edd32d362cae5bee45972557f50cb4a6ecace5a04091b9412229a5d937f9"
    folder = builds/f"psych-run-{args.run_id}"
    core = folder/"psychengine.chimeraCore"
    from zipfile import ZipFile
    with ZipFile(core) as z:
        cfg = json.loads(z.read("waterbox.config"))["input"]
    label = args.tag
    movie = folder/(label+".txt")
    project = folder/(label+".chimeraProject")
    if project.exists():
        raise FileExistsError("Choose a fresh --tag to preserve the previous project")
    rows = [list("."*len(cfg["buttons"])) for _ in range(args.frames)]
    events = [(i,"Enter") for i in (85,98,116,134,170)]
    for request in args.press:
        f,key = request.split(":",1)
        events.append((int(f),key))
    for i,key in events:
        assert 0 <= i < args.frames
        button = "Key "+key
        rows[i][cfg["buttons"].index(button)] = cfg["mnemonics"][button]
    movie.write_text("".join("|32768,32768,"+"".join(row)+"|\n" for row in rows),encoding="ascii")
    subprocess.run([runner,"--new-project",project,core,"--file","assets="+str(game),"--movie",movie],cwd=folder,check=True)
    shots = sorted(set([*args.shot,args.frames-1]))
    for pass_id in (1,2):
        prefix = f"{label}-{pass_id}"
        log = folder/(prefix+".log")
        cmd = [runner,"--project",project,core,"--files",game.parent,"--cache-dir","cache",
               "--frames",str(args.frames),"--dump","Game State="+prefix+".bin"]
        if args.draw_all:
            cmd += ["--draw-every-frame"]
        for i in shots:
            assert 0 <= i < args.frames
            cmd += ["--screenshot",f"{i}={prefix}-{i}.tga"]
        with log.open("wb") as f:
            result = subprocess.run(cmd,cwd=folder,stdout=f,stderr=subprocess.STDOUT)
        text = log.read_text(encoding="utf-8",errors="replace")
        if result.returncode or "the program ended" in text or "the core crashed" in text:
            raise RuntimeError(f"Guest stopped. See {log}")
        if f"frames={args.frames}" not in text or '"BREAK DOWN" CHART INFO' not in text:
            raise RuntimeError(f"Route did not load Break Down. See {log}")
        data = (folder/(prefix+".bin")).read_bytes()
        fields = "ms beat step score health misses combo accuracy in_song seed frame".split()
        print(prefix,dict(zip(fields,struct.unpack("<ddiidiidB3xiQ",data))),flush=True)
    for suffix in [".bin",*(f"-{i}.tga" for i in shots)]:
        a,b = [digest(folder/f"{label}-{i}{suffix}") for i in (1,2)]
        if a != b:
            raise RuntimeError(f"Mismatch for {suffix}: {a} / {b}")
        print(suffix,a)

if __name__ == "__main__":
    run()
