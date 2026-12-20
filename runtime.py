"""Build guest-side hxcpp runtime objects. No host libraries or global installation."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess, os, re, xml.etree.ElementTree as ET
from sys import exit

base = Path(__file__).resolve().parent
os.chdir(base)
tools = base.parent / "Builds"
hx = tools / "psych-tools/hxcpp"
cc = Path(os.environ.get("PSYCH_DRIVER",tools / "cc/ziglang/zig.exe"))
dest = base / "build/runtime"
dest.mkdir(exist_ok=True,parents=True)
os.environ["ZIG_GLOBAL_CACHE_DIR"]=str(base/"build/zig-cache")
third = hx/"project/thirdparty"
pcre = third/"pcre2-10.42/src"
ssl = third/"mbedtls-2.9.0"
common = ["-target","x86_64-linux-musl","-mcmodel=large","-mno-red-zone","-DCHIMERA_GUEST","-fno-pic","-fno-pie",
          "-fno-stack-protector","-ffp-contract=off","-g0","-w","-c","-DCHIMERA_CORE",
          "-ffunction-sections","-fdata-sections"]
cxx = ["-std=c++17","-DHX_LINUX","-DHXCPP_VISIT_ALLOCS","-DHXCPP_M64","-DHXCPP_STACK_TRACE",
       "-DHXCPP_API_LEVEL=430","-DHX_SMART_STRINGS","-DSTATIC_LINK",
       "-I"+str(hx/"include"),"-I"+str(pcre),"-I"+str(ssl/"include")]
files = []
def add(path,flags=None,prefix=""):
    path=Path(path)
    name=prefix+path.stem
    files.append((name,path,flags))

def overlay(path, edits):
    text=path.read_text(encoding="utf-8")
    for before,after in edits:
        if text.count(before)!=1: raise ValueError(before)
        text=text.replace(before,after)
    out=dest/path.name
    out.write_text(text,encoding="utf-8")
    return out

target = re.sub(r"<!--.*?-->", "", (hx/"toolchain/haxe-target.xml").read_text(), flags=re.S)
for entry in ET.fromstring(target).findall(".//files[@id='runtime']/file"):
    if entry.get("if") and "static_link" not in entry.get("if"): continue
    src=hx/entry.get("name")
    if src.name=="RunLibs.cpp":
        src=overlay(src,[('#include <string>', '#include <string>\nextern void __hx_dump_stack();'),
                         ('catch ( Dynamic d ) {','catch ( Dynamic d ) {\n      __hx_dump_stack();')])
    if src.name=="Thread.cpp":
        src=overlay(src,[("#ifdef EMSCRIPTEN","#if defined(CHIMERA_CORE) || defined(EMSCRIPTEN)"),
                          ("Threads are not supported on Emscripten","Threads are not supported by this guest")])
    if src.name=="Immix.cpp":
        src=overlay(src,[("#if HX_HAS_ATOMIC && (HXCPP_GC_DEBUG_LEVEL==0) && !defined(HX_GC_VERIFY)",
                         "#if HX_HAS_ATOMIC && (HXCPP_GC_DEBUG_LEVEL==0) && !defined(HX_GC_VERIFY) && !defined(CHIMERA_CORE)"),
                         ("#elif defined(EMSCRIPTEN)\n         // Only one thread",
                          "#elif defined(EMSCRIPTEN) || defined(CHIMERA_CORE)\n         // Only one thread")])
        if os.getenv("PSYCH_DRIVER"):
            text=src.read_text()
            text='#include <stdio.h>\nstatic void *psychOwner, *psychVtable;\n'+text
            text=text.replace('obj->__Mark(this);','psychOwner=obj; psychVtable=*(void **)obj; obj->__Mark(this);')
            text=text.replace('mLargeList.push(result);','''mLargeList.push(result);
              if(inSize>=120000) fprintf(stderr,"GC alloc %p size=%d id=%x\\n",result+2,inSize,hx::gByteMarkID);''')
            text=text.replace('HxFree(blob);','''if(blob[0]>=120000) fprintf(stderr,"GC free %p size=%u id=%x\\n",blob+2,blob[0],hx::gByteMarkID);
              HxFree(blob);''')
            text=text.replace('void MarkAllocUnchecked(void *inPtr,hx::MarkContext *__inCtx)\n{','''void MarkAllocUnchecked(void *inPtr,hx::MarkContext *__inCtx)
{
   if (((size_t)inPtr & 4095)==40)
      fprintf(stderr,"GC mark %p size=%u flags=%x owner=%p vt=%p id=%x\\n",inPtr,((unsigned *)inPtr)[-2],((unsigned *)inPtr)[-1],psychOwner,psychVtable,gByteMarkID);''')
            src.write_text(text)
    add(src)
# __files__.cpp is present in the generated library.
lib=hx/"src/hx/libs"
for entry in ET.parse(lib/"std/Build.xml").findall(".//files[@id='hxcpp_std']/file"):
    src=lib/"std"/entry.get("name")
    # musl exposes locale_t via locale.h
    if src.name=="Sys.cpp": src=overlay(src,[("#include <xlocale.h>", "#include <locale.h>")])
    add(src)
add(lib/"regexp/RegExp.cpp")
add(lib/"ssl/SSL.cpp")
for width in ("8","16"):
    for entry in ET.parse(lib/"regexp/pcre2_sources.xml").findall(".//file"):
        add(pcre/Path(entry.get("name")).name,["-DPCRE2_CODE_UNIT_WIDTH="+width,"-DSUPPORT_PCRE2_"+width,
            "-DHAVE_CONFIG_H","-DPCRE2_STATIC","-DSUPPORT_UNICODE","-I"+str(pcre)],width+"_")
for entry in ET.parse(lib/"ssl/Build.xml").findall(".//file"):
    if entry.get("name").endswith(".c"):
        add(ssl/"library"/Path(entry.get("name")).name,["-I"+str(ssl/"include")],"tls_")

def compile_one(item):
    name,src,flags=item
    args=[cc,"cc" if flags is not None else "c++",*common,
          *(flags if flags is not None else cxx+["-I"+str(hx/"src/hx/gc")]),
          src,"-o",dest/(name+".o")]
    with (dest/(name+".log")).open("wb") as log:
        if subprocess.run(args,stdout=log,stderr=log).returncode: return name
if len({n for n,_,_ in files})!=len(files): raise ValueError("duplicate object names")
print(len(files),"runtime sources",flush=True)
with ThreadPoolExecutor(3) as pool:
    failures=list(filter(None,pool.map(compile_one,files)))
if failures:
    print("Failed",failures)
    exit(1)
archive=dest/"runtime.next.a"
subprocess.run([cc,"ar","rcs",archive,*[dest/(n+".o") for n,_,_ in files]],check=True)
archive.replace(dest/"runtime.a")





