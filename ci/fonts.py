"""Resolve the OpenFL fallback fonts from the embedded DejaVu bundle."""
from pathlib import Path

root=Path(__file__).resolve().parents[1]
rel=Path("openfl/text/_internal/TextEngine.hx")
src=root.parent/"Builds/psych-tools/openfl/src"/rel
out=root/"build/PsychEngine/export/overlay"/rel
text=src.read_text(encoding="utf-8")
for family,face in (("sans","Sans"),("serif","Serif"),("mono","SansMono")):
    slant="Italic" if family=="serif" else "Oblique"
    for style,suffix in (("",""),(":weight=bold","-Bold"),(":slant=italic","-"+slant),
                         (":weight=bold:slant=italic","-Bold"+slant)):
        before='new Process("fc-match", ["'+family+style+'", "-f%{file}"]).stdout.readLine()'
        if text.count(before)!=1:
            raise ValueError(before)
        text=text.replace(before, '"/cne/core-fonts/DejaVu'+face+suffix+'.ttf"')
assert 'fc-match' not in text and text.count('/cne/core-fonts/')==12
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(text,encoding="utf-8",newline="\n")
