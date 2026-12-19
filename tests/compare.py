"""Compare string evidence only. No disassembly, execution or binary rewriting."""
import hashlib, re, sys, zipfile
from pathlib import Path

def inspect(path, entry):
    with zipfile.ZipFile(path) as z:
        exe = z.read(entry+".exe")
        lime = z.read(entry.rpartition("/")[0]+"/lime.ndll")
    version = re.search(rb'psychEngineVersion\x00.{0,48}?([0-9]+\.[0-9]+\.[0-9]+)\x00', exe, re.S)
    assert version and version[1] == b"1.0.4"
    print(entry, hashlib.sha256(exe).hexdigest(), "Psych",version[1].decode(), "offset", version.start(1))
    print("lime.ndll", hashlib.sha256(lime).hexdigest())
    return set(re.findall(rb"(?:source/|states\.|psychlua\.|backend\.|objects\.|substates\.|llua\.)[a-zA-Z0-9./_]{3,}(?=\x00)",exe))

release = inspect(Path(sys.argv[1]),"PsychEngine/PsychEngine")
mod = inspect(Path(sys.argv[2]),"SonicTheFunk/SonicTheFunk")
for label,diff in [("Sonic",mod-release),("Psych",release-mod)]:
    print(label,"only",len(diff))
    print("\n".join(s.decode("ascii") for s in sorted(diff)))
