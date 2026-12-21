"""Stage only the validated guest, metadata, translations and license notices."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

root=Path(__file__).resolve().parents[1]
build=root/"build"
deps=root.parent/"Builds"
kit=deps/"psych-kit"
platform=deps/"cne-reference"
tools=deps/"psych-tools"

def write_json(path, value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n",encoding="utf-8")

def check_guest(path):
    with path.open("rb") as f:
        header=f.read(64)
    if len(header)!=64 or header[:6]!=b"\x7fELF\x02\x01" or struct.unpack_from("<HH",header,16)!=(2,62):
        raise ValueError("Expected a linked x86-64 ELF executable, not a relocatable object")

def check_bindings(inputs, bindings):
    for group in ("AllTrollers","AllTrollersAutoFire","AllTrollersAnalog"):
        values=bindings[group][inputs["name"]]
        expected=([axis["name"] for axis in inputs["axes"]]
                  if group=="AllTrollersAnalog" else inputs["buttons"])
        if set(values)!=set(expected):
            raise ValueError(f"Inconsistent {group} bindings")
    keys=bindings["AllTrollers"][inputs["name"]]
    if any(not keys["Key "+k] for k in ["Enter","Space","Up","Down","Left","Right"]):
        raise ValueError("Missing gameplay keys")

def metadata(stage,version):
    wb=build/"waterbox"
    for name in ["file_slots.json","default_keybinds.json","languages/en.json","waterbox.config"]:
        obj=json.loads((wb/name).read_text(encoding="utf-8"))
        if name=="waterbox.config":
            assert obj["systemId"]=="PsychEngine"
            obj["version"]=version
            check_bindings(obj["input"], json.loads((stage/"default_keybinds.json").read_text()))
        if name=="file_slots.json":
            assert [(s["id"],s["min"],s["max"],s["formats"]) for s in obj["slots"]]==[
                ("assets",1,1,["zip"]),("save",0,1,["sol"])]
        (stage/name).parent.mkdir(parents=True,exist_ok=True)
        write_json(stage/name,obj)
    write_json(stage/"build.json",{"version":version,"source":{"commit":version},
        "toolchain":{"target":"x86_64-linux-musl","haxe":"4.3.7","hxcpp":"4.3.2"},
        "upstream":{"name":"Psych Engine","pin":"5c67ced49e5a98535298a6daa3f8f4ec79ac8399"},
        "guestKit":{"name":"miniBox","commit":"d675069680e060c1307453bc2833b99f3006594e"}})

def notices(stage):
    licenses=stage/"licenses"
    licenses.mkdir()
    sources={"PsychEngine":deps/"psych-source/LICENSE","platform":platform/"LICENSE",
        "miniBox":kit/"LICENSE","musl":kit/"extern/musl/COPYRIGHT",
        "LLVM":platform/"waterbox/licenses/LLVM-LICENSE.TXT",
        "DejaVu":platform/"build/program-files/core-fonts/LICENSE",
        "miniz":platform/"build/deps/miniz/miniz.h",
        "LuaJIT":deps/"psych-luajit-source/COPYRIGHT","linc_luajit":deps/"psych-lua/LICENSE.md"}
    for lib in ("lime","openfl","flixel","flixel-addons","flxanimate","hscript-iris","hxcpp","tjson","format"):
        directory=tools/lib
        sources[lib]=next(iter(sorted(directory.glob("LICENSE*"))),directory/"haxelib.json")
    for lib,name in {"cairo":"COPYING","pixman":"COPYING","harfbuzz":"COPYING","jpeg":"README",
                    "openal":"Alc/ALc.c","freetype":"README","lzma":"src/LzmaDec.c",
                    "sdl":"LICENSE.md","ogg":"LICENSE.md","vorbis":"LICENSE.md","png":"LICENSE.md",
                    "zlib":"zlib.h","hashlink":"LICENSE"}.items():
        sources[lib]=deps/"psych-lime/project/lib"/lib/name
    for suffix in ("LGPL-2.1","MPL-1.1"):
        sources[suffix]=deps/("psych-lime/project/lib/cairo/COPYING-"+suffix)
    for dep in ("mbedtls-2.9.0","pcre2-10.42"):
        for file in (tools/"hxcpp/project/thirdparty"/dep).glob("*"):
            if file.is_file() and file.name.startswith(("LICENSE","COPYING")):
                sources[dep+"-"+file.name]=file
    for file in (platform/"build/mesa/docs").glob("license*"):
        if file.is_file(): sources["Mesa-"+file.name]=file
    for component,path in sources.items():
        text=path.read_bytes()
        if path.suffix in (".c",".h"): text=text.split(b"*/",1)[0]+b"*/\n"
        (licenses/(component+".txt")).write_bytes(text)
    shutil.copyfile(root/"ci/sources.sh",licenses/"source-revisions.txt")

def archive(stage,path):
    with ZipFile(path,"w") as z:
        for file in sorted(p for p in stage.rglob("*") if p.is_file()):
            info=ZipInfo(file.relative_to(stage).as_posix())
            info.create_system=3
            info.external_attr=0o644<<16
            z.writestr(info,file.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=6)
    with ZipFile(path) as z:
        if z.testzip() is not None: raise ValueError("CRC mismatch")
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    guest=build/"guest/core.wbx"
    check_guest(guest)
    version=os.environ.get("GITHUB_SHA") or subprocess.check_output(["git","-C",root,"rev-parse","HEAD"],text=True).strip()
    with TemporaryDirectory(dir=build) as temp:
        stage=Path(temp)/"package"
        metadata(stage,version)
        shutil.copyfile(guest,stage/"core.wbx")
        notices(stage)
        subprocess.run([sys.executable,kit/"source/guest/windows/add-windows.py",stage],check=True)
        output=Path(temp)/"core.zip"
        first=archive(stage,output)
        if archive(stage,Path(temp)/"again.zip")!=first: raise ValueError("Package changed")
        output.replace(build/"psychengine.chimeraCore")
        print("psychengine.chimeraCore SHA256",first)
if __name__=="__main__": main()
