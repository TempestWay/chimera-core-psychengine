"""Compile generated Haxe translation units from the hxcpp manifest."""
import os, subprocess, re, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from xml.etree import ElementTree as ET

base=Path(__file__).resolve().parents[1]
cpp=base/"build/cpp"
libs=base.parent/"Builds"
out=base/"build/haxe-objects"
out.mkdir(exist_ok=True)
paths=[cpp/node.attrib["name"] for group in ET.parse(cpp/"Build.xml").findall("files")
       if group.get("id") in ("haxe","__lib__","__resources__")
       for node in group.findall("file") if node.get("name","").startswith("src/")]
assert len(paths)==len(set(paths)) and all(p.is_file() for p in paths)
assert cpp/"src/__main__.cpp" not in paths and cpp/"src/__lib__.cpp" in paths
lua=libs/"psych-lua/linc"
binding=(lua/"linc_lua.cpp").read_text()
binding=re.sub(r"(dbg\.(?:linedefined|lastlinedefined|currentline|nups) != )NULL",r"\g<1>0",binding)
(out/"linc_lua.cpp").write_text(binding)
paths.append(out/"linc_lua.cpp")
print(len(paths),"units including the Lua bridge",flush=True)
if "--check" in sys.argv: sys.exit(0)
if os.getenv("PSYCH_NATIVE_CHECK")=="1":
    paths=[p for p in paths if p.name in ("__lib__.cpp","TitleState.cpp","PsychMenu.cpp","PsychState.cpp","linc_lua.cpp")]
    assert len(paths)==5, paths
cc=Path(os.environ["GUEST_TOOLS"])/"g++"
flags=["-std=gnu++17","-O1","-w","-ffp-contract=off","-fno-strict-aliasing","-fwrapv",
       "-DHX_LINUX","-DHXCPP_VISIT_ALLOCS","-DHXCPP_M64","-DHXCPP_API_LEVEL=430",
       "-DHX_SMART_STRINGS","-DSTATIC_LINK","-DHXCPP_STACK_TRACE","-DHXCPP_STACK_LINE","-DHXCPP_CHECK_POINTER","-I"+str(cpp/"include"),
       "-I"+str(libs/"psych-tools/hxcpp/include"),"-I"+str(lua)]
def compile_one(pair):
    i,p=pair
    target=out/f"hx-{i}.o"
    subprocess.run([cc,*flags,"-c",p,"-o",target],check=True)
    return target
with ThreadPoolExecutor(min(4,os.cpu_count() or 1)) as pool:
    objects=list(pool.map(compile_one,enumerate(paths)))
archive=out/"haxe.a"
archive.unlink(missing_ok=True)
subprocess.run(["ar","rcs",archive,*objects],check=True)
