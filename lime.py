"""Compile Lime's native C++ side, with a cooperative miniBox frame loop."""
import os, shutil, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parent
os.chdir(base)
deps=base.parent/"Builds"
project=deps/"psych-lime/project"
dest=base/"build/lime"
src=dest/"src"
shutil.copytree(project/"src",src,dirs_exist_ok=True)
os.environ["ZIG_GLOBAL_CACHE_DIR"]=str(base/"build/zig-cache")
zig=Path(os.environ.get("PSYCH_DRIVER",deps/"cc/ziglang/zig.exe"))
system=src/"system/System.cpp"
system.write_text(system.read_text().replace("#ifdef HX_LINUX\n\n// Improve compatibility with old glibc","#ifdef __GLIBC__\n\n// Improve compatibility with old glibc"))
clock=src/"backend/sdl/SDLSystem.cpp"
clock.write_text('#include "cne-core.h"\n'+clock.read_text().replace("return SDL_GetTicks ();","return (cne_clock_frame()*1000ULL)/cne_clock_fps();"))
app=src/"backend/sdl/SDLApplication.cpp"
s=app.read_text()
start=s.index("while (active) {",s.index("int SDLApplication::Exec"))
end=s.index("return Quit ();",start)
s='extern "C" void chimera_lime_yield();\n'+s[:start]+'''
        while (active) {
            // The first yield completes Init. The host advances the virtual clock
            // and injects inputs before resuming the next frame.
            chimera_lime_yield();
            SDL_Event event = {};
            while (active && SDL_PollEvent(&event)) {
                if (event.type != SDL_USEREVENT) HandleEvent(&event);
            }
            if (!active) break;
            event.type = SDL_USEREVENT;
            HandleEvent(&event);
        }
        '''+s[end:]
s=s.replace("SDL_INIT_VIDEO | SDL_INIT_GAMECONTROLLER | SDL_INIT_TIMER | SDL_INIT_JOYSTICK","SDL_INIT_VIDEO")
s=s.replace("initFlags |= SDL_INIT_AUDIO;","// Audio uses OpenAL loopback.")
s=s.replace("SDLJoystick::Init ();","// No host joystick.")
# SDL2 includes an integer millisecond delta. Difference of successive rounded
# frame boundaries retains the fractional remainder without a host timer.
s=s.replace("SDL_GetTicks ()","psych_ticks()")
s='''extern "C" double chimera_lime_frame_ms();
#include "cne-core.h"
static unsigned psych_ticks() {
    return (unsigned)((cne_clock_frame()*1000ULL)/cne_clock_fps());
}
'''+s
app.write_text(s)
window=src/"backend/sdl/SDLWindow.cpp"
s=window.read_text()
s=s.replace("sdlWindowFlags |= SDL_WINDOW_OPENGL;","// OSMesa owns the context outside SDL's dummy driver.")
s=s.replace("SDL_GL_CreateContext (sdlWindow)","psych_context(sdlWindow)")
s=s.replace("SDL_GL_MakeCurrent (sdlWindow, context)","psych_current(sdlWindow,context)")
s=s.replace("SDL_GL_DeleteContext (context)","chimera_gl_destroy_context(context)")
s=s.replace("SDL_GL_SwapWindow (sdlWindow)","psych_swap(sdlWindow)")
s=s.replace("SDL_GL_GetDrawableSize (sdlWindow,","SDL_GetWindowSize (sdlWindow,")
s=s.replace("namespace lime {",'''extern "C" void *chimera_gl_create_context(int,int,int,int,int,int);
extern "C" void chimera_gl_destroy_context(void *);
extern "C" bool chimera_gl_make_current(void *,int,int);
extern "C" bool chimera_gl_swap(int,int);
static void *psych_context(SDL_Window *w) {
    int x,y; SDL_GetWindowSize(w,&x,&y);
    return chimera_gl_create_context(2,1,0,0,x,y);
}
static int psych_current(SDL_Window *w,void *ctx) {
    int x,y; SDL_GetWindowSize(w,&x,&y);
    return chimera_gl_make_current(ctx,x,y) ? 0 : -1;
}
static void psych_swap(SDL_Window *w) {
    int x,y; SDL_GetWindowSize(w,&x,&y);
    chimera_gl_swap(x,y);
}
namespace lime {''',1)
window.write_text(s)
gl=src/"graphics/opengl/OpenGLBindings.cpp"
s=gl.read_text()
i=s.index('OpenGLBindings::handle = dlopen')
s=s[:i]+'// Symbols provided by the guest OSMesa context.\n'+s[s.index("#endif",i):]
gl.write_text('extern "C" void *chimera_gl_lookup(const char *);\n'+s.replace("SDL_GL_GetProcAddress (","chimera_gl_lookup ("))
ext=gl.with_name("OpenGLExtensions.h")
# LIME_SDL takes precedence over HX_LINUX in the GET_EXTENSION macros.
# SDL's dummy video backend has no GL driver, even with a current OSMesa context.
bindings=ext.read_text()
assert 'SDL_GL_GetProcAddress(#func)' in bindings
bindings=bindings.replace("SDL_GL_GetProcAddress(","chimera_gl_lookup(")
bindings=bindings.replace("dlsym(lime::OpenGLBindings::handle,","chimera_gl_lookup(")
ext.write_text(bindings)
audio=src/"media/openal/OpenALBindings.cpp"
s=audio.read_text()
s=s.replace("alcCloseDevice (alcDevice)","psych_close(alcDevice)")
s=s.replace("alcOpenDevice (devicename.__s)","psych_open()")
s=s.replace("alcCreateContext (alcDevice, list)","alcCreateContext(alcDevice,psych_format)")
s=s.replace("namespace lime {",'''static ALCdevice *psych_device;
extern "C" ALCdevice *chimera_lime_alc_device() { return psych_device; }
static const ALCint psych_format[]={ALC_FORMAT_CHANNELS_SOFT,ALC_STEREO_SOFT,
    ALC_FORMAT_TYPE_SOFT,ALC_SHORT_SOFT,ALC_FREQUENCY,44100,0};
static ALCdevice *psych_open() { return psych_device=alcLoopbackOpenDeviceSOFT(NULL); }
static ALCboolean psych_close(ALCdevice *dev) {
    ALCboolean ok=alcCloseDevice(dev);
    if (ok && dev==psych_device) psych_device=NULL;
    return ok;
}
namespace lime {''',1)
audio.write_text(s)
mesa_include=(deps/"cne-reference/build/mesa/include" if os.environ.get("PSYCH_DRIVER")
              else base/"build/mesa-24.0.9/include")
if not (mesa_include/"GL/osmesa.h").is_file():
    raise FileNotFoundError(mesa_include/"GL/osmesa.h")
includes=[project/"include",deps/"psych-tools/hxcpp/include",base/"build/waterbox/core",mesa_include]
includes.extend(project/"lib"/p for p in """hashlink/src sdl/include sdl/include/configs/linux openal/include
ogg/include vorbis/include cairo/include cairo/include/configs/linux freetype/include harfbuzz/src jpeg
lzma/src png zlib curl/include tinyfiledialogs""".split())
defines="""HX_LINUX HXCPP_VISIT_ALLOCS HXCPP_M64 HXCPP_API_LEVEL=430 HX_SMART_STRINGS STATIC_LINK
CHIMERA_CORE LIME_CAIRO HAVE_CONFIG_H CAIRO_HAS_FT_FONT LIME_FREETYPE LIME_HARFBUZZ
LIME_JPEG LIME_LZMA LIME_OGG LIME_OPENAL LIME_OPENALSOFT AL_LIBTYPE_STATIC=1 AL_ALEXT_PROTOTYPES
LIME_OPENGL LIME_PNG HAVE_LIBC LIME_SDL LIME_VORBIS LIME_ZLIB""".split()
args=[zig,"c++","-target","x86_64-linux-musl","-mcmodel=large","-mno-red-zone","-DCHIMERA_GUEST","-DHXCPP_STACK_TRACE","-DHXCPP_STACK_LINE","-DHXCPP_CHECK_POINTER","-fno-pic","-fno-pie",
      "-fno-stack-protector","-ffp-contract=off","-std=c++17","-g0","-w","-include","stdint.h",
      *["-I"+str(p) for p in includes],*["-D"+p for p in defines],"-c"]
def compile_one(path):
    with (dest/(path.stem+".log")).open("wb") as log:
        if subprocess.run([*args,path,"-o",dest/(path.stem+".o")],stderr=log).returncode:
            return path.name
files=[p for p in src.rglob("*.cpp") if p.stem not in ("FileDialog","NekoVM","JNI","FileWatcher","CURLBindings")]
with ThreadPoolExecutor(3) as pool:
    failures=list(filter(None,pool.map(compile_one,files)))
if failures: sys.exit("Failed: "+str(failures))
subprocess.run([zig,"ar","rcs",dest/"lime.next.a",*[dest/(p.stem+".o") for p in files]],check=True)
(dest/"lime.next.a").replace(dest/"lime.a")
print(len(files),"Lime units compiled")




