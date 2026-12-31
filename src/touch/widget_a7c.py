"""Build a reversible ILCE-7C stock-menu image for local QEMU testing."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess as sp
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build/touch-native/a7c"
VM = ROOT / "build/vmtouch"
EMU = VM / "a7src"
DEV = ROOT / "roms/A7C/firmware.tar_unpacked/0700_part_image/dev"
LIBS = ("libObj", "viewUnified2", "viewUnified3", "viewUnified4", "viewUnified5", "CautionConfig")
HASHES = {
    "200": (
        "ac07a5dfb140381bf95813a76794d83437726231a740928e590be8d4ea5dfdbd",
        "1e524d4e97e6f0a1fc45e45dbbabec2f5d1a84d59d27e2d22e76f5fad73e2abe",
        "0c2147bd230c5a918fb80cad0a4a70ea0993b7c0b940186efe2df078e28a1c15",
        "1b2fa01009da7d9e3742abcd7bbaf4e297ffbd783314a1796411ae8004807f42",
        "80667df636f08ab5d2debb391a9760c0daa5b11d08fbcdf175d0ae88a620d4b1",
        "aea39e6682ed11967c364968498c8140dd2a0c4f7b45b3fd90f1fa659ad8bc44"),
    "203": (
        "a05b335ef505cc830d1f7fbead792eca4e77dbdb4e642d2225bd9983201ddfa8",
        "236532d4434ceaf5b575aca284fbdca99c8bb4cf2eea638c3f2064feb3182d77",
        "6c17d2ad05b2bd8ae8e424762db19063a873c72bdd99be234362cef08c3c6d55",
        "b8395b0a6088598f1fe2c7d6741a8640d648e08ebb3089dd80bada62acbaa982",
        "6d11dc77f57c245004de1ebbb8f6ab041a988e70a72d86cc40146681d0b4f67e",
        "4b236bb5f0cf858930a880a039377b13183a62eb9af4b3845914108910b7d841"),
}
VERSIONS = {"200":"39119_05.2021111501", "203":"39119_08.2026013101"}
CANDIDATES = {
    "200": "d211aaa2594368aa58d5cdab16207d7348fb24dadb1f55b2548e9fbc58dc82a1",
    "203": "e791b39ffca2611dfb27c6c0295caf580dd4efe13238d929041bafd5bd71408c",
}
PARTITIONS_203 = {
    "nflasha3": "d9f4e1f3e18e571c5d263c3e4cf88fe4ab81168300bf4621d6c9f2df91ec2708",
    "nflasha7": "0b05aeba3f137c6f736cf7fddd6371e6496c1b1d11237f84c7f540d5d4a84422",
    "nflasha15": "d105d9e95f8d5a2ffa7df76a3da2fc894c2e33946b3ff3cfed66110794e72fbc",
}
LAYOUT = {
    "200": (21269480, 0x13a5fd8, (0x61dc51, 0x61db95, 0x61da89)),
    "203": (21285392, 0x13a9cd0, (0x618209, 0x61814d, 0x618041)),
}
FILE, VA = 0x1450000, 0x14a0000
BASE = EMU/"img/a7c_emmc.img"


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def compile_ui(profile, work):
    prefix = os.environ.get("CROSS_COMPILE", "arm-linux-gnueabi-")
    def arm(tool, *args):
        return sp.check_output([prefix+tool,*args], cwd=work)
    arm("gcc","-c","-mthumb","-mcpu=cortex-a5","-mfpu=vfpv3-d16","-mfloat-abi=softfp",
        "-Os","-ffreestanding","-fno-builtin","-fomit-frame-pointer","-fno-stack-protector",
        "-fpie","-fvisibility=hidden","-ffunction-sections","-fdata-sections","-Wall",
        "-Wextra","-Werror","-DA7C_WIDGET="+profile,"-I",HERE,"-I",HERE.parent/"mods/menu_touch_full",
        HERE/"widget_a7c.c","-o","ui.o")
    arm("ld","--gc-sections","--build-id=none","-T",HERE/"widget201.ld","-o","ui.elf","ui.o")
    if arm("nm","-u","ui.elf").strip() or b"R_ARM_" in arm("readelf","-r","ui.elf"):
        raise ValueError("unresolved UI symbols")
    arm("objcopy","-O","binary","-j",".text","ui.elf","ui.bin")
    code = (work/"ui.bin").read_bytes()
    syms = {s[2]: int(s[0],16) for s in map(str.split,arm("nm","ui.elf").decode().splitlines())
            if len(s)==3}
    entries = [syms["widget_"+k]|1 for k in ("move","press","release")]
    if (not 0 < len(code) <= 0x8000-192 or len(code)%4 or syms["widget_start"] != VA or
            len(set(entries)) != 3 or not all(VA < x < VA+len(code) for x in entries) or
            "mt_input" in syms or any(s in code for s in (b"/log/",b"/tmp_bt",b"mlv2",b".mod"))):
        raise ValueError("unexpected build")
    return code, entries


def _restore_original(profile, candidate):
    size, table, original = LAYOUT[profile]
    data = bytearray(candidate[:size])
    struct.pack_into("<I",data,28,52)
    struct.pack_into("<H",data,44,5)
    for i, value in enumerate(original):
        struct.pack_into("<I",data,table+i*8,value)
    if sha(data) != HASHES[profile][0]:
        raise ValueError("rollback mismatch")
    return bytes(data)


def revert(profile, candidate):
    if sha(candidate) != CANDIDATES[profile]:
        raise ValueError("unknown ILCE-7C candidate")
    return _restore_original(profile, candidate)


def build(profile, original, work):
    size, table, expected = LAYOUT[profile]
    if len(original)!=size or sha(original)!=HASHES[profile][0]:
        raise ValueError("unknown ILCE-7C library")
    code, entries = compile_ui(profile,work)
    data = bytearray(original)
    # The two LOADs share a page in the file. Place the new program headers
    # in the appended RX segment, leaving every byte of the old rodata intact.
    ph = bytearray(data[52:212])
    rw = struct.unpack_from("<8I",ph,64)
    if rw[0]!=1 or rw[2]+rw[5]>0x1498700 or size>FILE:
        raise ValueError("unexpected ELF layout")
    struct.pack_into("<I",ph,64+20,0x1499000-rw[2])
    ph.extend(struct.pack("<8I",1,FILE,VA,VA,len(code)+192,len(code)+192,5,32768))
    struct.pack_into("<I",data,28,FILE+len(code))
    struct.pack_into("<H",data,44,6)
    data.extend(bytes(FILE-size)+code+ph)
    for i, addr in enumerate(entries):
        pos = table+8*i
        if struct.unpack_from("<II",data,pos)!=(expected[i],0):
            raise ValueError("unexpected widget table")
        struct.pack_into("<I",data,pos,addr)
    if _restore_original(profile,data)!=original:
        raise ValueError("not reversible")
    return bytes(data)


def prepare(profile, work, vm=None, *, stock=False):
    work.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as td:
        fs = Path(td)/"usr.ext2"
        root = Path(td)/"root.ext2"
        if profile=="200":
            with BASE.open("rb") as f:
                f.seek(172<<20)
                root.write_bytes(f.read(4872*1024))
                f.seek(736<<20)
                fs.write_bytes(f.read(234356*1024))
        else:
            for part,digest in PARTITIONS_203.items():
                with (DEV/part).open("rb") as f:
                    if hashlib.file_digest(f,"sha256").hexdigest()!=digest:
                        raise ValueError("unexpected update partition: "+part)
            shutil.copyfile(DEV/"nflasha15",fs)
            shutil.copyfile(DEV/"nflasha7",root)
        def debug(cmd, image=fs):
            return sp.check_output(["debugfs","-w","-R",cmd,image],cwd=td,stderr=sp.DEVNULL)
        def get(name):
            dest = Path(td)/"check"
            dest.unlink(missing_ok=True)
            debug("dump /lib/"+name+".so check")
            return dest.read_bytes()
        if debug("cat /version.txt",root).decode().strip()!=VERSIONS[profile]:
            raise ValueError("wrong rootfs")
        for name,digest in zip(LIBS,HASHES[profile],strict=True):
            if sha(get(name))!=digest:
                raise ValueError("wrong library: "+name)
        if not stock:
            data = build(profile,get("libObj"),work)
            print(profile,VERSIONS[profile],len(data),sha(data),flush=True)
            if sha(data) != CANDIDATES[profile]:
                raise ValueError("unrecognized build; retaining previous candidate")
            (work/"libObj.so").write_bytes(data)
        if not vm:
            return
        vm.mkdir(exist_ok=False)
        if not stock:
            (Path(td)/"ui").write_bytes(data)
            debug("rm /lib/libObj.so")
            debug("write ui /lib/libObj.so")
            for key,value in (("mode","0100555"),("uid",57285),("gid",1000)):
                debug(f"set_inode_field /lib/libObj.so {key} {value}")
            if get("libObj")!=data:
                raise ValueError("image readback failed")
        sp.run(["e2fsck","-fn",fs],check=True)
        image = vm/"a7c_emmc.img"
        sp.run(["cp","--reflink=auto","--sparse=always",BASE,image],check=True)
        with image.open("r+b") as f:
            if profile=="203":
                f.seek(36<<20)
                f.write((DEV/"nflasha3").read_bytes())
                f.seek(172<<20)
                f.write(root.read_bytes())
            if not stock or profile=="203":
                f.seek(736<<20)
                f.write(fs.read_bytes())
        if profile=="203":
            for name in ("VMLINUX.BIN","INITRD.IMG"):
                shutil.copyfile(DEV/"nflasha3_unpacked"/name.lower(),vm/name)
            for name in ("proc_cmdline","submicro_frames.bin"):
                shutil.copyfile(EMU/"fw"/name,vm/name)


def boot(profile, vm):
    env = os.environ.copy()
    env.update(A7C_FW_DIR=str(vm if profile=="203" else EMU/"fw"),A7C_IMG_DIR=str(vm),
               A7C_OUT=str(vm), A7C_DISPLAY="none", A7C_SERIAL="chardev:con")
    sp.run(["bash",EMU/"run.sh","-chardev",
            "socket,id=con,path=./serial.sock,server=on,wait=off,logfile=./serial.log",
            "-qmp","unix:./qmp.sock,server=on,wait=off","-daemonize","-pidfile",vm/"pid"],
           env=env,cwd=vm,check=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile",choices=HASHES)
    source = p.add_mutually_exclusive_group()
    source.add_argument("--ui-only", action="store_true", help="compile without Sony firmware")
    source.add_argument("--lib-dir", type=Path, help="local directory containing six matching libraries")
    p.add_argument("--vm",help="unique local run name, e.g. ac01")
    p.add_argument("--stock",action="store_true",help="use unmodified Sony libraries as a VM control")
    args=p.parse_args()
    if args.stock and not args.vm:
        p.error("--stock requires --vm")
    if args.vm and not re.fullmatch(r"ac[0-9]{2,5}",args.vm):
        p.error("invalid VM name")
    vm=VM/args.vm if args.vm else None
    if vm and (args.ui_only or args.lib_dir):
        p.error("--vm needs the full local image inputs")
    work = OUT/args.profile
    work.mkdir(parents=True, exist_ok=True)
    if args.ui_only:
        code, _ = compile_ui(args.profile, work)
        print("ui.bin", len(code), sha(code))
    elif args.lib_dir:
        blobs = [(args.lib_dir/(name+".so")).read_bytes() for name in LIBS]
        if tuple(map(sha, blobs)) != HASHES[args.profile]:
            raise ValueError("unknown or mixed library set")
        result = build(args.profile, blobs[0], work)
        if revert(args.profile, result) != blobs[0]:
            raise ValueError("unexpected rollback")
        (work/"libObj.so").write_bytes(result)
        print(args.profile, len(result), sha(result))
    else:
        prepare(args.profile, work, vm, stock=args.stock)
    if vm:
        boot(args.profile,vm)
