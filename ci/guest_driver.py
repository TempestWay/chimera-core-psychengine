#!/usr/bin/env python3
"""Map the shared source recipes to the miniBox guest toolchain on Linux."""
import os
from pathlib import Path
import sys

def translate(args, tools):
    language, *rest = args
    if language == "ar":
        return ["ar", *rest]
    if language not in ("cc", "c++"):
        raise ValueError(language)
    if rest[:2] != ["-target", "x86_64-linux-musl"]:
        raise ValueError("unexpected guest target")
    compiler = Path(tools)/("g++" if language == "c++" else "gcc")
    return [str(compiler), "-O2", "-fno-strict-aliasing", "-fwrapv", *rest[2:]]

if __name__ == "__main__":
    cmd = translate(sys.argv[1:], os.environ["GUEST_TOOLS"])
    os.execvp(cmd[0], cmd)
