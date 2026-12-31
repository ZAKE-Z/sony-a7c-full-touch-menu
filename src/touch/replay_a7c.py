"""Replay local A7C LCD taps/swipes or physical key controls in QEMU."""
import argparse
import re
import sys
import time
from widget_a7c import VM, ROOT, OUT, VERSIONS, sha

sys.path.insert(0, str(ROOT/"tools"))
from vm_touch import Camera


def connect(tag):
    if not re.fullmatch("ac[0-9]{2,5}",tag):
        raise ValueError(tag)
    c = Camera(VM/tag, "a7c")
    c.serial.settimeout(90)
    c.qmp.settimeout(90)
    return c


def verify(c,profile):
    if VERSIONS[profile] not in c.shell("cat /version.txt"):
        raise ValueError("unexpected firmware")
    if sha((OUT/profile/"libObj.so").read_bytes()) not in c.shell("busybox sha256sum /usr/lib/libObj.so"):
        raise ValueError("wrong libObj")
    # The serial console echoes the entire grep command, including the
    # forbidden names. Check the grep exit status separately.
    maps=c.shell("busybox grep libObj.so /proc/$(busybox pidof im.elf)/maps")
    if not re.search(r"r-xp 01450000 .* /usr/lib/libObj\.so$", maps, re.M):
        raise ValueError("unexpected UI mappings")
    c.shell("busybox grep -E 'mlv2|libzv1touch|_preload.so' /proc/$(busybox pidof im.elf)/maps; test $? = 1")
    c.shell("test ! -s /etc/ld.so.preload && test ! -e /tmp_bt/mods/MenuTouchFull.mod")


def step(c,action):
    if "," in action:
        c.touch([tuple(map(int,p.split(","))) for p in action.split(":")])
    elif action in ("m","f","up","down","left","right","ret","p"):
        c.execute("send-key",keys=[dict(type="qcode",data=action)],**{"hold-time":140})
    else:
        raise ValueError(action)


def expect(c, label, digest, action=None, crop=None):
    """Send at most one gesture. Delayed redraws must not trigger retries."""
    from PIL import Image
    if action:
        step(c, action)
    end = time.monotonic() + 45
    while True:
        got = c.frame(label)
        if crop:
            with Image.open(c.path/(label+".png")) as im:
                got = sha(im.crop(crop).tobytes())[:16]
        if got in (digest if isinstance(digest, tuple) else (digest,)):
            print(label, got, flush=True)
            return got
        if time.monotonic() > end:
            raise ValueError(f"{label}: expected {digest}, got {got}")
        time.sleep(1.5)


HEADER = (0,0,535,125)  # Exclude blinking page arrows and the selected row.


def keyboard(c):
    # Chinese UI, original A7C prefix, Setup tab visible. Verify the text
    # separately from the cursor blink and the orange focus rectangle.
    # The last selection persists across MENU close/reopen.
    expect(c, "setup5", "43d683704d9f442f", "337,452", HEADER)
    expect(c, "files", ("b86a3165ba14befc", "43a1ff417aca6d1f"), "180,395")
    expect(c, "edit", "85bfc60879a2e0c4", "185,200")
    expect(c, "keys", "f826b17d51cc7de2", "180,190", (30,212,610,327))
    text = (40,38,101,70)
    expect(c, "delete", "3d826c84a033e391", "542,180", text)
    expect(c, "abc", ("fcc12b83c8a8eebd", "93bf88a6a8eeb1b6"), "246,180", text)
    expect(c, "delete2", "3d826c84a033e391", "542,180", text)
    expect(c, "def", "9cf86970985d5645", "394,180", text)
    expect(c, "cancel", "85bfc60879a2e0c4", "485,428")
    expect(c, "exit", "43a1ff417aca6d1f", "457,370")


def network(c):
    # A previous swipe can leave the tab on Network 2.
    first, second = "9cbb21efd9a3bc9b", "69da74c8b454bfe8"
    if expect(c, "network", (first, second), "235,32", HEADER) == second:
        expect(c, "page1", first, "302,451", HEADER)
    expect(c, "ftp", "2b7550e93d4feb07", "215,200")
    expect(c, "popup", "726a384e5fe777fb", "140,150")
    expect(c, "off", "2b7550e93d4feb07", "145,169")
    expect(c, "back", first, "604,450", HEADER)
    expect(c, "mobile", "5107ce98ccca36e3", "215,250")
    expect(c, "options", "f5971095f39478d2", "140,150")
    expect(c, "mobile_off", "5107ce98ccca36e3", "145,169")
    expect(c, "leave", first, "604,450", HEADER)
    expect(c, "swipe", second, "520,290:400,290:300,290:150,290", HEADER)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile",choices=VERSIONS)
    p.add_argument("tag")
    p.add_argument("actions",nargs="*",help="m, f, x,y, x,y:x,y, @label, keyboard, network, verify or quit")
    args=p.parse_args()
    c=connect(args.tag)
    for action in args.actions:
        if action=="verify":
            verify(c,args.profile)
            print("verified",args.profile,flush=True)
        elif action in ("keyboard","network"):
            if action == "keyboard" and args.profile != "203":
                p.error("keyboard fixture needs the 2.03 Setup 5 layout")
            (keyboard if action=="keyboard" else network)(c)
        elif action=="quit":
            c.execute("quit")
            return
        elif re.fullmatch(r"@[a-z0-9_]+",action):
            print(action,c.frame(action[1:]),flush=True)
        else:
            step(c,action)
            time.sleep(5)


if __name__=="__main__":
    main()
