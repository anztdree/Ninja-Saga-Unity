#!/usr/bin/env python3
"""Zip-level APK surgery for NinjaSaga Local Standalone v1.0.1.

Starts from the ORIGINAL untouched APK and only replaces/adds selected
entries. resources.arsc, res/* and every other original byte stay exactly
as they were - no apktool resource/dex round-trip.

Usage:
  python3 build_v101.py full   <original.apk> <out.apk>
  python3 build_v101.py client <original.apk> <out.apk>

'full'   = + rebuilt manifest, rebuilt classes.dex, classes2.dex, patched
           metadata, nso_offline.zip, libnode libs
'client' = ONLY the endpoint-patched metadata (pure diagnostic build)
"""
import sys
import zipfile

REBUILT = "work/build/NinjaSaga-Local-1.0.2.apk"   # apktool --no-src output (dex asli)
DEXOUT = "work/build/dexout/classes2.dex"
PATCHED_META = "work/build/apk_v10/assets/bin/Data/Managed/Metadata/global-metadata.dat"
OFFLINE_ZIP = "work/build/apk_v10/assets/nso_offline.zip"

LIBS = [
    "lib/arm64-v8a/libnode.so",
    "lib/arm64-v8a/libnodebridge.so",
    "lib/armeabi-v7a/libnode.so",
    "lib/armeabi-v7a/libnodebridge.so",
]

META_ENTRY = "assets/bin/Data/Managed/Metadata/global-metadata.dat"
MANIFEST = "AndroidManifest.xml"


def build(mode, src, out):
    zin = zipfile.ZipFile(src, "r")
    zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)

    replaced = set()
    for zi in zin.infolist():
        name = zi.filename
        if name.startswith("META-INF/"):
            # buang HANYA file signature lama; META-INF/services dkk WAJIB dipertahankan
            # (ServiceLoader kotlinx.coroutines butuh META-INF/services - tanpa itu app FC saat start!)
            base = name.split("/")[1] if "/" in name else ""
            if base.endswith((".SF", ".RSA", ".DSA", ".EC")) or base == "MANIFEST.MF":
                continue
        data = zin.read(name)
        if mode == "client":
            if name == META_ENTRY:
                data = open(PATCHED_META, "rb").read()
                replaced.add(name)
        elif mode == "full":
            if name == MANIFEST:
                data = read_manifest()
                replaced.add(name)
            if name == "classes.dex":
                data = read_rebuilt_dex()
                replaced.add(name)
            if name == META_ENTRY:
                data = open(PATCHED_META, "rb").read()
                replaced.add(name)
        zout.writestr(
            zipfile.ZipInfo(name, date_time=zi.date_time),
            data,
            compress_type=zi.compress_type,
        )

    if mode == "full":
        for name, path in additions():
            zout.writestr(
                zipfile.ZipInfo(name, date_time=(2027, 1, 1, 0, 0, 0)),
                open(path, "rb").read(),
                compress_type=zipfile.ZIP_DEFLATED,
            )
    zout.close()
    zin.close()
    print(f"{mode}: wrote {out}; replaced={sorted(replaced)}")


def read_manifest():
    zin = zipfile.ZipFile(REBUILT, "r")
    d = zin.read(MANIFEST)
    zin.close()
    return d


def read_rebuilt_dex():
    zin = zipfile.ZipFile(REBUILT, "r")
    d = zin.read("classes.dex")
    zin.close()
    return d


def additions():
    a = [("classes2.dex", DEXOUT), ("assets/nso_offline.zip", OFFLINE_ZIP)]
    for lib in LIBS:
        a.append((lib, "work/build/apk_v10/" + lib))
    return a


def main():
    mode, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
    build(mode, src, out)


if __name__ == "__main__":
    main()
