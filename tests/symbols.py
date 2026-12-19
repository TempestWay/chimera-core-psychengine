"""Check the ELF64 relocatable link and list dependencies still needed by the guest."""
from pathlib import Path
import struct,sys
obj=Path(sys.argv[1])
data=obj.read_bytes()
assert data[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH", data,16)==(1,62)
offset=struct.unpack_from("<Q",data,40)[0]
size,count=struct.unpack_from("<HH",data,58)
if count==0: count=struct.unpack_from("<Q",data,offset+32)[0]
sections=[struct.unpack_from("<IIQQQQIIQQ",data,offset+i*size) for i in range(count)]
defined=set()
missing=set()
for section in sections:
    if section[1]!=2: continue
    strings=sections[section[6]][4]
    for i in range(section[4],section[4]+section[5],section[9]):
        index,info,_,sh=struct.unpack_from("<IBBH",data,i)
        if not index or info>>4==0: continue
        start=strings+index
        name=data[start:data.index(b"\0",start)].decode()
        (defined if sh else missing).add(name)
missing-=defined
obj.with_suffix(".missing.txt").write_text("\n".join(sorted(missing))+"\n")
print("Defined:",len(defined),"pending:",len(missing))
required={"Init","FrameAdvance","hxRunLibrary","__hxcpp_lib_main","chimera_game_state",
          "lua_pcall","hxcpp_set_top_of_stack","lime_register_prims","chimera_lime_alc_device",
          "GetAudio","GetVideoBgra","SetButton","SetAxis"}
if required-defined: raise SystemExit(f"Missing exports: {sorted(required-defined)}")
print("Verified",len(required),"entry points")

