"""Guest libraries for in-memory video, input and audio. No physical devices."""
import os, shutil, subprocess, re, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parent
os.chdir(base)
deps=base.parent/"Builds"
lib=deps/"psych-lime/project/lib"
dest=base/"build/devices"
dest.mkdir(exist_ok=True)
os.environ["ZIG_GLOBAL_CACHE_DIR"]=str(base/"build/zig-cache")
zig=Path(os.environ.get("PSYCH_DRIVER",deps/"cc/ziglang/zig.exe"))
flags=["-target","x86_64-linux-musl","-mcmodel=large","-mno-red-zone","-DCHIMERA_GUEST","-fno-pic","-fno-pie",
       "-fno-stack-protector","-ffp-contract=off","-g0","-w","-c","-D_GNU_SOURCE",
       "-DHX_LINUX","-DCHIMERA_CORE","-ffunction-sections","-fdata-sections"]
sdl=dest/"sdl"
shutil.copytree(lib/"sdl",sdl,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".git"))
cfg=(sdl/"include/configs/linux/SDL_config.h").read_text()
cfg=re.sub(r'^#define +SDL_(?:VIDEO_DRIVER_X11|AUDIO_DRIVER|INPUT_|JOYSTICK_|HAPTIC_|LOADSO_|VIDEO_OPENGL|VIDEO_RENDER|POWER_|ASSEMBLY_ROUTINES).*$',"",cfg,flags=re.M)
cfg+='\n#define SDL_AUDIO_DRIVER_DUMMY 1\n#define SDL_JOYSTICK_DUMMY 1\n#define SDL_HAPTIC_DUMMY 1\n#define SDL_LOADSO_DUMMY 1\n#define SDL_POWER_DISABLED 1\n'
(sdl/"include/SDL_config.h").write_text(cfg)
(sdl/"src/dynapi/SDL_dynapi.h").write_text("// Static guest\n#define SDL_DYNAMIC_API 0\n")
video=sdl/"src/video/dummy/SDL_nullvideo.c"
s=video.read_text()
i=s.index("const char *envr")
video.write_text(s[:i]+"return 1;\n"+s[s.index("}",s.index("return (0);",i)):])
sdirs=""". atomic audio audio/dummy cpuinfo events file filesystem/unix haptic haptic/dummy
joystick joystick/dummy loadso/dummy power render render/software sensor sensor/dummy stdlib
thread thread/pthread timer timer/unix video video/dummy video/yuv2rgb""".split()
files=[]
for folder in sdirs:
    for path in sorted((sdl/"src"/folder).glob("*.c")):
        files.append(("sdl_"+folder.replace("/","_")+"_"+path.stem,path,["-I"+str(sdl/"include"),"-DHAVE_LIBC","-include","stdint.h"]))
al=dest/"openal"
shutil.copytree(lib/"openal",al,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".git"))
h=al/"Alc/bformatdec.h"
h.write_text(re.sub(r"^const ALfloat (\w+2N3DScale\[MAX_AMBI_COEFFS\];)",r"extern const ALfloat \1",h.read_text(),flags=re.M))
cfg=(al/"include/config-linux-x86_64.h").read_text()
cfg=re.sub(r'^#define (?:HAVE_(ALSA|OSS|PULSEAUDIO|WAVE|SSE3|DLFCN_H)|ALSOFT_EMBED_HRTF_DATA).*$',"",cfg,flags=re.M)
(dest/"config.h").write_text(cfg)
for name in re.findall(r'<file name="\$\{NATIVE_TOOLKIT_PATH\}/openal/([^"]+\.c)"',(al/"files.xml").read_text()):
    if "backends/" in name and Path(name).stem not in ("base","loopback","null"): continue
    if name.endswith(("mixer_neon.c","mixer_sse3.c","mixer_sse41.c")): continue
    files.append(("al_"+name.replace("/","_")[:-2],al/name,["-DAL_LIBTYPE_STATIC","-DAL_ALEXT_PROTOTYPES","-I"+str(dest),
        *["-I"+str(al/p) for p in ["Alc","build","common","include","OpenAL32/include"]]]))
def compile_one(item):
    name,path,extra=item
    with (dest/(name+".log")).open("wb") as log:
        if subprocess.run([zig,"cc",*flags,*extra,path,"-o",dest/(name+".o")],stderr=log).returncode:
            return name
if len({n for n,_,_ in files})!=len(files): sys.exit("duplicate object")
print(len(files),"SDL/OpenAL files",flush=True)
with ThreadPoolExecutor(3) as pool:
    failures=list(filter(None,pool.map(compile_one,files)))
if failures: sys.exit("Failed: "+str(failures))
subprocess.run([zig,"ar","rcs",dest/"devices.next.a",*[dest/(n+".o") for n,_,_ in files]],check=True)
(dest/"devices.next.a").replace(dest/"devices.a")




