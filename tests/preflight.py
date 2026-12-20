"""Offline checks shared by the Windows partial link and the Linux build."""
import re,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from hashlib import sha256

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"ci"))
import package, guest_driver

def validate():
    build=root/"build"
    native=(build/"lime/lime.a").read_bytes()
    if b"SDL_GL_GetProcAddress" in native or b"chimera_gl_lookup" not in native:
        raise AssertionError("Lime must resolve GL functions through the OSMesa guest")
    src=(build/"cpp/src/lime/_internal/backend/native/NativeCFFI.cpp").read_text(encoding="utf-8")
    names=set(re.findall(r'_loadPrime\(.*?HX_\("(lime_[A-Za-z_0-9]+)"',src))
    if len(names)<700: raise AssertionError("Incomplete native interface")
    absent=[n for n in names if n.encode() not in native]
    if absent: raise AssertionError(absent)
    print(len(names),"Lime binding names found")
    assert guest_driver.translate(["cc","-target","x86_64-linux-musl","-c","a.c"],"tools")[1:2]==["-O2"]
    assert guest_driver.translate(["ar","rcs","test.a"],"tools")==["ar","rcs","test.a"]
    with TemporaryDirectory(dir=build) as d:
        temp=Path(d)
        stage=temp/"stage"
        package.metadata(stage,"local-check")
        assert "Codename" not in (stage/"waterbox.config").read_text()
        before=package.archive(stage,temp/"metadata.zip")
        assert before==package.archive(stage,temp/"again.zip")
        with ZipFile(temp/"metadata.zip") as z:
            assert sorted(z.namelist())==["build.json","default_keybinds.json","file_slots.json","languages/en.json","waterbox.config"]
        candidate=build/"psych-partial.o"
        if not candidate.exists(): candidate=build/"coro.o"
        if not candidate.exists():
            candidate=temp/"not-a-guest"
            candidate.write_bytes(b"invalid")
        try:
            package.check_guest(candidate)
        except ValueError:
            pass
        else:
            raise AssertionError("Packaging accepted an unlinked object")
    print("Metadata packaging reproducible. Invalid guest refused.")

def mesa():
    import tarfile
    src=root.parent/"Builds/mesa-24.0.9.tar.xz"
    if sha256(src.read_bytes()).hexdigest()!="51aa686ca4060e38711a9e8f60c8f1efaa516baf411946ed7f2c265cd582ca4c":
        raise ValueError("Mesa checksum mismatch")
    with tarfile.open(src) as t:
        headers=[m for m in t if m.name.startswith(("mesa-24.0.9/include/GL/","mesa-24.0.9/include/KHR/"))]
        t.extractall(root/"build",members=headers,filter="data")

if __name__=="__main__":
    if "--mesa" in sys.argv: mesa()
    else: validate()
