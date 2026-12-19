"""Read the Linux Haxe package lock and extract local library trees."""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT.parent/"Builds/psych-tools"

def packages():
    for line in (ROOT/"haxe.sha256").read_text().splitlines():
        digest, filename = line.split()
        if filename.endswith("-win64.zip"):
            continue
        if filename.endswith(".zip"):
            name = filename.rsplit("-",1)[0]
            url = "https://lib.haxe.org/files/3.0/"+filename
        else:
            name = "flxanimate"
            url = "https://codeload.github.com/Dot-Stuff/flxanimate/zip/"+filename
        yield name, filename, digest.lower(), url

def fetch(verify=False):
    TOOLS.mkdir(parents=True,exist_ok=True)
    for name,filename,digest,url in packages():
        archive = TOOLS/filename
        if not verify and not archive.exists():
            subprocess.run(["curl","--retry","3","-fsSL",url,"-o",archive],check=True)
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:
                raise ValueError(f"archive mismatch: {filename}")
        with ZipFile(archive) as z:
            manifest=min((n for n in z.namelist() if n.split("/")[-1]=="haxelib.json"),key=len)
            prefix=manifest[:-len("haxelib.json")]
            if not verify:
                for member in z.infolist():
                    if member.is_dir() or not member.filename.startswith(prefix):
                        continue
                    path = (TOOLS/name/member.filename[len(prefix):]).resolve()
                    if not path.is_relative_to((TOOLS/name).resolve()):
                        raise ValueError(member.filename)
                    path.parent.mkdir(parents=True,exist_ok=True)
                    with z.open(member) as src, path.open("wb") as out:
                        shutil.copyfileobj(src,out)
        print(name, digest[:12])

if __name__=="__main__":
    fetch("--verify" in sys.argv)
