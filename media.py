"""Build the codecs and text rasterizers listed by the pinned Lime libraries."""
import os,re,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

base=Path(__file__).resolve().parent
os.chdir(base)
deps=base.parent/"Builds"
lib=deps/"psych-lime/project/lib"
dest=base/"build/media"
dest.mkdir(exist_ok=True)
os.environ["ZIG_GLOBAL_CACHE_DIR"]=str(base/"build/zig-cache")
zig=Path(os.environ.get("PSYCH_DRIVER",deps/"cc/ziglang/zig.exe"))
common=["-target","x86_64-linux-musl","-mcmodel=large","-mno-red-zone","-DCHIMERA_GUEST","-fno-pic","-fno-pie",
       "-fno-stack-protector","-ffp-contract=off","-g0","-w","-c","-D_GNU_SOURCE",
       "-DNDEBUG","-DHX_LINUX","-DCHIMERA_CORE","-ffunction-sections","-fdata-sections"]
extra={
 "lzma":["-D_7ZIP_ST"],"zlib":["-DHAVE_UNISTD_H"],
 "freetype":["-DFT2_BUILD_LIBRARY","-DNATIVE_TOOLKIT_HAVE_HARFBUZZ","-DNATIVE_TOOLKIT_HAVE_PNG"],
 "pixman":["-DHAVE_CONFIG_H","-DPIXMAN_NO_TLS","-DNATIVE_TOOLKIT_HAVE_PNG","-mssse3"],
 "cairo":["-DHAVE_CONFIG_H"],
 "harfbuzz":["-DHAVE_FREETYPE","-DHAVE_OT","-DHAVE_FALLBACK","-DHAVE_CAIRO","-DHAVE_CAIRO_FT","-DHAVE_UCDN","-DHB_NO_MT"]}
files=[]
for module in "ogg vorbis jpeg png zlib lzma freetype cairo harfbuzz pixman".split():
    manifest=(lib/module/"files.xml").read_text()
    manifest=re.sub(r"<!--.*?-->","",manifest,flags=re.S)
    inc=re.findall(r'<compilerflag value="-I\$\{NATIVE_TOOLKIT_PATH\}/([^"]+)"',manifest)
    inc=[x for x in inc if "configs/" not in x or "linux" in x]
    inc+=["zlib","png","cairo/include","cairo/include/configs/linux","freetype/include"]
    opts=extra.get(module,[])+["-I"+str(lib/x) for x in inc]
    for name,cond in re.findall(r'<file name="\$\{NATIVE_TOOLKIT_PATH\}/([^"]+)"([^>]*)>',manifest):
        if "linux" not in cond and re.search(r'if="(?:windows|mac|ios|PIXMAN_ARM|NATIVE_TOOLKIT_LZMA_BINDING)',cond):continue
        if name.endswith((".m",".mm",".S")):continue
        files.append((name.replace("/","_"),lib/name,opts))
def compile_one(item):
    name,path,opts=item
    with (dest/(name+".log")).open("wb") as log:
        if subprocess.run([zig,"cc" if path.suffix==".c" else "c++",*common,*opts,path,"-o",dest/(name+".o")],stderr=log).returncode:
            return name
assert len({n for n,_,_ in files})==len(files)
print(len(files),"media inputs",flush=True)
with ThreadPoolExecutor(3) as pool:
    failures=list(filter(None,pool.map(compile_one,files)))
if failures: sys.exit("Failed: "+str(failures))
subprocess.run([zig,"ar","rcs",dest/"media.next.a",*[dest/(n+".o") for n,_,_ in files]],check=True)
(dest/"media.next.a").replace(dest/"media.a")



