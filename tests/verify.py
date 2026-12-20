import hashlib, json, subprocess, sys, tempfile, zipfile
from pathlib import Path

reader, game = map(Path, sys.argv[1:])

def read(path):
    raw = subprocess.check_output([reader.resolve(), path]).decode("utf-8")
    files = {}
    for line in raw.splitlines():
        crc, size, name = line.split(" ", 2)
        assert name not in files, name
        files[name] = (int(crc,16), int(size))
    return files

def sha(stream):
    return hashlib.file_digest(stream, "sha256").hexdigest()

with game.open("rb") as f:
    assert sha(f) == "5ba7edd32d362cae5bee45972557f50cb4a6ecace5a04091b9412229a5d937f9"
with zipfile.ZipFile(game) as z:
    prefix = "SonicTheFunk/"
    with z.open(prefix+"SonicTheFunk.exe") as exe:
        assert sha(exe) == "26f7330888ef1ee6e10e2fadb7aca941731b3a2434e533f3b5786ec3b01b134e"
    assert b"psychEngineVersion" in z.read(prefix+"SonicTheFunk.exe").split(b"1.0.4\0")[0][-64:]
    assert z.read(prefix+"modsList.txt").strip() == b"SonicTheFunk|1"
    expected = {}
    for info in z.infolist():
        name = info.filename.removeprefix(prefix)
        if not info.is_dir() and (name.startswith(("assets/","mods/","manifest/")) or name=="modsList.txt"):
            expected[name] = (info.CRC, info.file_size)
    got = read(game)
    assert expected == got
    assert len({n.lower() for n in got})==len(got)
    mod="mods/SonicTheFunk/"
    week=json.loads(z.read(prefix+mod+"weeks/weekStar.json"))
    assert week["songs"][0][0]=="Menu" and week["difficulties"]=="Normal"
    options=z.read(prefix+mod+"data/options/options.lua")
    assert b"'keyBinds.jump', {32, 32}" in options
    assert b"'keyBinds.togglefps', {114, 114}" in options
    assert b"keyJustPressed('jump')" in z.read(prefix+mod+"data/break-down/script.lua")
    for name in ("data/menu/menu.lua","data/menu/menu.json","songs/menu/Inst.ogg",
                 "images/INDICATORS.png","images/pause/pausebar.png"):
        assert mod+name in got
    print(len(got), "files matched by path, size and CRC,", sum(k.endswith(".lua") for k in got), "Lua scripts")

with tempfile.TemporaryDirectory() as d:
    path = Path(d)/"sample.zip"
    marker = "assets/shared/data/introText.txt"
    for root in ["","outer/game/"]:
        with zipfile.ZipFile(path,"w") as z:
            for name in [marker,"modsList.txt","mods/M/song.ogg","game.exe","mods/../x","assets/../../x","mods//x"]:
                z.writestr(root+name,b"test")
        assert set(read(path)) == {marker,"modsList.txt","mods/M/song.ogg"}
    for markers in [[],["A/"+marker,"B/"+marker]]:
        with zipfile.ZipFile(path,"w") as z:
            z.writestr("assets/other",b"")
            for name in markers: z.writestr(name,b"")
        assert subprocess.run([reader.resolve(),path]).returncode == 2
    print("Root detection and path filters OK")
