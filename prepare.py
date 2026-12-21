"""Stage the pinned upstream trees in build/ without editing either checkout."""
import json, shutil, subprocess, sys
from pathlib import Path
from xml.etree import ElementTree as ET

base = Path(__file__).resolve().parent
out = base / "build"
def checkout(path, rev):
    path = Path(path).resolve()
    result = subprocess.check_output(["git","-c","safe.directory="+path.as_posix(),
                                      "-C",path,"rev-parse","HEAD"], text=True).strip()
    if result != rev:
        raise ValueError(f"Expected {rev} in {path}, got {result}")
    return path

def edit(s, start, end, replacement):
    i = s.index(start)
    return s[:i] + replacement + s[s.index(end,i):]

def write(path,s):
    path.write_text(s, encoding="utf-8", newline="\n")

def save(path,obj):
    write(path,json.dumps(obj,indent=2,ensure_ascii=False)+"\n")

psych = checkout(sys.argv[1],"5c67ced49e5a98535298a6daa3f8f4ec79ac8399")
ref = checkout(sys.argv[2],"e9017fc262bd64e65793798d4bb99b887feea0ca")
game = out/"PsychEngine"
wb = out/"waterbox"
core = wb/"core"
shutil.copytree(psych/"source",game/"source",dirs_exist_ok=True)
shutil.copytree(psych/"assets/embed",game/"assets/embed",dirs_exist_ok=True)
shutil.copytree(ref/"waterbox/core",core,dirs_exist_ok=True)
shutil.copyfile(ref/"LICENSE",wb/"LICENSE")
shutil.copyfile(psych/"LICENSE",game/"LICENSE")
shutil.copyfile(base/"src/psych_zip.h",core/"psych_zip.h")
shutil.copyfile(base/"src/PsychState.hx",game/"source/PsychState.hx")
shutil.copyfile(base/"src/PsychMenu.hx",game/"source/PsychMenu.hx")
title = game/"source/states/TitleState.hx"
s = title.read_text(encoding="utf-8")
intro = "curWacky = FlxG.random.getObject(getIntroTextShit());"
assert s.count(intro)==1
s = s.replace(intro, """var desktopMenu = PsychMenu.detected();
        if (!desktopMenu)
            """ + intro)
hook = "FlxG.mouse.visible = false;"
assert s.count(hook)>=1
write(title,s.replace(hook,hook+"""
        if (desktopMenu) {
            backend.Mods.pushGlobalMods();
            backend.Mods.loadTopMod();
            #if ACHIEVEMENTS_ALLOWED backend.Achievements.reloadList(); #end
            WeekData.reloadWeekFiles(false);
            if (FlxG.sound.music == null)
                FlxG.sound.playMusic(Paths.music('freakyMenu'), 0);
            PsychMenu.startMenu("Menu", "weekStar");
            Paths.clearUnusedMemory();
            return;
        }""",1))
# The stock single-worker fallback still starts an OS thread. Run its work
# in submission order and finalize the list only after all characters are known.
loading=game/"source/states/LoadingState.hx"
s=loading.read_text(encoding="utf-8")
assert s.count("threadPool.run(")==3 and s.count("_startPool();")==3
s=s.replace("import sys.thread.FixedThreadPool;", "")
s=s.replace("static var threadPool:FixedThreadPool = null;", "")
s=s.replace("if (threadPool != null) threadPool.shutdown(); // kill all workers safely", "")
s=s.replace("threadPool = null;", "").replace("_startPool();", "")
s=edit(s,"static function _startPool()", "public static function prepareToSong()",
       "static function runInline(job:Void->Void):Void { job(); }\n\n\t")
s=s.replace("threadPool.run(", "runInline(")
s=edit(s,"function completedThread()", "var song:SwagSong",
       "function completedThread():Void { threadsCompleted++; }\n\n\t\t")
assert "threadPool." not in s and s.count("if(threadsCompleted == threadsMax)")==1
write(loading,s)
project = ET.parse(psych/"Project.xml")
for parent in project.iter():
    for node in list(parent):
        if (node.tag=="assets" and node.get("path")!="assets/embed") or node.tag=="icon":
            parent.remove(node)
        elif node.tag=="define" and node.get("name") in {
            "DISCORD_ALLOWED","CHECK_FOR_UPDATES","VIDEOS_ALLOWED","CRASH_HANDLER","MULTITHREADED_LOADING"}:
            parent.remove(node)
project.write(game/"Project.xml",encoding="utf-8",xml_declaration=True)
main = game/"source/Main.hx"
s = main.read_text(encoding="utf-8")
assert s.count("Mods.loadTopMod();")==1
s=s.replace("Mods.loadTopMod();","Mods.loadTopMod();\n\t\tPsychMenu.configureControls();")
s = s.replace("#if (linux && !debug)","#if (linux && !debug && !chimera)")
s = s.replace("#if (linux || mac)","#if ((linux || mac) && !chimera)")
hook = "FlxG.signals.gameResized.add"
assert s.count(hook)==1
write(main,s.replace(hook,"FlxG.signals.postUpdate.add(PsychState.sample);\n\t\t"+hook))

files = core/"cne-files.c"
s = files.read_text(encoding="utf-8")
s = edit(s," *   /cne/assets/"," *   anything else"," *   /cne/assets and /cne/mods come from one Psych desktop zip.\n")
s = edit(s,"/* The assets folder inside","static int open_zip_data",'#include "psych_zip.h"\n\n')
s = edit(s,"static const char *base_name","/* program-files.S","")
s = s.replace("assets_root_in_zip(az, root, sizeof root) != 0","!psych_root(az, root)")
s = edit(s,"\tsize_t rl = strlen(root);","\t/* the program's own files",'''
    /* Copy the optional project input once. Subsequent writes belong to the guest. */
    if (wbx_slot_first("save", name, (int)sizeof name)) {
        FILE *f=__real_fopen(name,"rb");
        long n=f && !fseek(f,0,SEEK_END) ? ftell(f) : -1;
        if (n<2 || n>4194304 || fseek(f,0,SEEK_SET)) {
            if (f) fclose(f);
            snprintf(err,errsize,"error.invalid_save");
            return 0;
        }
        struct ufile *u=add_ufile(ROOT "/save/psychenginemods/globalsave.sol",0);
        if (!u || !(u->data=malloc((size_t)n+1))) {
            fclose(f);
            snprintf(err,errsize,"error.out_of_memory");
            return 0;
        }
        u->cap=(size_t)n+1;
        u->size=fread(u->data,1,(size_t)n,f);
        fclose(f);
        if (u->size!=(size_t)n || u->data[0]!='o' || u->data[n-1]!='g' ||
            memchr(u->data,0,u->size)) {
            snprintf(err,errsize,"error.invalid_save");
            return 0;
        }
        u->data[n]=0;
    }
    for (mz_uint i=0; i<mz_zip_reader_get_num_files(az); i++) {
        const char *p=psych_entry(az,i,root,path);
        if (!p) continue;
        mz_zip_archive_file_stat st;
        if (!mz_zip_reader_file_stat(az,i,&st)) return 0;
        char virt[1100];
        int len=snprintf(virt,sizeof virt,ROOT "/%s",p);
        if (len<0 || (size_t)len>=sizeof virt) return 0;
        /* Mods.updateModList rewrites this file during boot. Seed a guest
           file from the release, never write to the original zip. */
        if (!strcmp(p,"modsList.txt")) {
            if (find_ufile(virt) || st.m_uncomp_size>1048576) return 0;
            struct ufile *u=add_ufile(virt,0);
            if (!u) return 0;
            u->size=(size_t)st.m_uncomp_size;
            u->cap=u->size+1;
            u->data=(uint8_t *)malloc(u->cap);
            if (!u->data || !mz_zip_reader_extract_to_mem(az,i,u->data,u->cap,0)) return 0;
            continue;
        }
        zlist_add(&list,virt,assets_zip,i,(size_t)st.m_uncomp_size,NULL);
    }

''')
s = edit(s,"\t/* the mods: each file","\t/* the file table: sorted","")
assert s.count('#include <miniz.h>')==1
s = s.replace('#include "psych_zip.h"\n','').replace('#include <miniz.h>','#include "psych_zip.h"')
for key in ('strcmp(((const struct zfile *)a)->path', 'strcmp(norm, g_zfiles[mid].path',
            'strcmp(g_zfiles[mid].path, key)', 'strcmp(l->v[i].path, path)',
            'strncmp(g_zfiles[lo].path, key', 'strncmp(g_zfiles[i].path, key'):
    assert key in s, key
    s = s.replace(key,key.replace('strncmp','psych_ncmp').replace('strcmp','psych_cmp'))
sort = 'qsort(list.v, list.count, sizeof *list.v, cmp_zfile);'
assert s.count(sort)==1
s = s.replace(sort,sort+'''
    for (size_t i=1; i<list.count; ++i) {
        if (!psych_cmp(list.v[i-1].path,list.v[i].path)) {
            snprintf(err,errsize,"Ambiguous ZIP entry: %s",list.v[i].path);
            return 0;
        }
    }''')
write(files,s)
# LLVM supplies preferred addresses for its generated shaders. Under spec 2
# a hint could replace a live hxcpp buffer. Spec 3 honors only free hints.
seams=core/"cne-seams.c"
write(seams,seams.read_text(encoding="utf-8")+'''
__attribute__((visibility("default"), used))
const uint32_t __wbx_machine_spec = 3;
''')
cpp=core/"cne-core.cpp"
s=cpp.read_text(encoding="utf-8")
s=edit(s,"static char g_arg_mod","static void engine_main",'''static void make_command_line(void)
{
    static char program[]="PsychEngine";
    static char *args[]={program,NULL};
    _hxcpp_argc=1;
    _hxcpp_argv=args;
}

''')
write(cpp,s)
config=json.loads((ref/"waterbox/waterbox.config").read_text(encoding="utf-8"))
config.update(coreName="Psych Engine (SOL)", systemId="PsychEngine",systemNames={"PsychEngine":"Psych Engine 1.0.4"},
    author="ShadowMario and Psych Engine contributors. Chimera platform code by Sergio Martin.",
    url="https://github.com/ShadowMario/FNF-PsychEngine",deterministic=False)
config["settings"]=[x for x in config["settings"] if x["name"] not in ("startSong","mod")]
config["input"]["name"]="Psych Engine Keyboard and Mouse"
config["input"].pop("_comment",None)
config.pop("_memoryLayoutMiB_note",None)
save(wb/"waterbox.config",config)
save(wb/"file_slots.json",{"slots":[
    dict(id="assets",title="slot.assets",min=1,max=1,formats=["zip"],help="slot.assets.help"),
    dict(id="save",title="slot.save",min=0,max=1,formats=["sol"],help="slot.save.help")]})
bindings=json.loads((ref/"waterbox/default_keybinds.json").read_text(encoding="utf-8"))
for group in ("AllTrollers","AllTrollersAutoFire","AllTrollersAnalog"):
    table=bindings[group]
    table[config["input"]["name"]]=table.pop("Codename Engine Keyboard and Mouse")
save(wb/"default_keybinds.json",bindings)
(wb/"languages").mkdir(exist_ok=True)
lang=json.loads((ref/"waterbox/languages/en.json").read_text(encoding="utf-8"))
lang["texts"].update({"slot.assets":"Psych Engine ZIP","slot.assets.help":"Original desktop ZIP with assets and optional mods and modsList.txt.",
 "slot.save":"Save data (globalsave.sol)","slot.save.help":"Optional Sonic The Funk globalsave.sol. Use a trusted save, not funkin.sol. The original stays unchanged.",
 "error.invalid_save":"Expected a Haxe globalsave.sol file up to 4 MiB.",
 "error.no_assets":"Select a Psych Engine desktop ZIP.","error.assets_not_in_zip":"Expected one assets/shared/data/introText.txt in %1."})
for key in list(lang["texts"]):
    if key.startswith(("setting.mod","setting.startsong","slot.mods")):
        del lang["texts"][key]
lang["texts"]["error.engine_did_not_start"]="Psych Engine stopped before its first frame: %1"
save(wb/"languages/en.json",lang)
print("Staged Psych Engine and guest code in",out)

# Lime 8.1.2 ships SDL 2.0.12. The reference platform uses SDL 3.
s=cpp.read_text(encoding="utf-8").replace("<SDL3/SDL.h>", "<SDL.h>")
s=edit(s,"bool SDL_SendKeyboardKey","\n}",'''int SDL_SendKeyboardKey(Uint8 state, SDL_Scancode scancode);
void SDL_SetKeyboardFocus(SDL_Window *);
void SDL_SetMouseFocus(SDL_Window *);
int SDL_SendMouseMotion(SDL_Window *, Uint32, int, int, int);
int SDL_SendMouseButton(SDL_Window *, Uint32, Uint8, Uint8);
int SDL_SendMouseWheel(SDL_Window *, Uint32, float, float, SDL_MouseWheelDirection);
int SDL_SendKeyboardText(const char *);''')
s=edit(s,"\tint n = 0;\n\tSDL_Window **list", "\n}",'''    // Psych starts with a single window, id 1 on SDL 2.
    SDL_Window *w=SDL_GetKeyboardFocus();
    return w ? w : SDL_GetWindowFromID(1);''')
for old,new in [
    ("SDL_FunctionPointer","void *"),
    ("SDL_TextInputActive(win)","SDL_IsTextInputActive()"),
    ("SDL_SendKeyboardKey(0, 0, sc, (SDL_Scancode)sc, down)","SDL_SendKeyboardKey(down ? SDL_PRESSED : SDL_RELEASED, (SDL_Scancode)sc)"),
    ("SDL_SendMouseMotion(0, win, 0, false, x, y)","SDL_SendMouseMotion(win, 0, 0, (int)x, (int)y)"),
    ("SDL_SendMouseButton(0, win, 0, (Uint8)g_codes[i], true)","SDL_SendMouseButton(win, 0, SDL_PRESSED, (Uint8)g_codes[i])"),
    ("SDL_SendMouseButton(0, win, 0, (Uint8)g_codes[i], false)","SDL_SendMouseButton(win, 0, SDL_RELEASED, (Uint8)g_codes[i])"),
    ("SDL_SendMouseWheel(0, win,","SDL_SendMouseWheel(win,")]:
    if old not in s: raise ValueError(old)
    s=s.replace(old,new)
write(cpp,s)
s=files.read_text(encoding="utf-8").replace("<SDL3/SDL_stdinc.h>", "<SDL_stdinc.h>")
s=s.replace('const char *__wrap_SDL_GetBasePath(void) { return ROOT "/"; }',
            'char *__wrap_SDL_GetBasePath(void) { return SDL_strdup(ROOT "/"); }')
write(files,s)

