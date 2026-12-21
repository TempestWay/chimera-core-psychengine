"""Route the mod's global save to the guest's writable save tree."""
from pathlib import Path

root=Path(__file__).resolve().parents[1]
rel=Path("flixel/util/FlxSave.hx")
src=root.parent/"Builds/psych-tools/flixel"/rel
out=root/"build/PsychEngine/export/overlay"/rel
text=src.read_text(encoding="utf-8")
anchor="// Avoid ever putting .sol files directly in AppData"
if text.count(anchor)!=1:
    raise ValueError("Unexpected FlxSave.getPath")
text=text.replace(anchor,'''if (name == "globalsave" && localPath != null && StringTools.endsWith(localPath, "/psychenginemods"))
            return "/cne/save/psychenginemods/globalsave.sol";
        '''+anchor)
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(text,encoding="utf-8",newline="\n")
