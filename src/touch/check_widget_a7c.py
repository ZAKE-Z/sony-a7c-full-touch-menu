"""ILCE-7C preflight validation with an injected reader. No USB backend included."""
import time

from widget_a7c import LIBS, HASHES, VERSIONS


def identify(model, version):
    if model != "ILCE-7C" or version not in ("2.00", "2.03"):
        raise ValueError(f"unsupported camera: {model} {version}")
    return version.replace(".", "")


def inspect_ui(profile, read):
    if read("cat /version.txt").strip() != VERSIONS[profile]:
        raise ValueError("unexpected firmware build")
    mounts = [line.split() for line in read("busybox cat /proc/mounts").splitlines()]
    usr = [row for row in mounts if len(row) >= 4 and row[1] == "/usr"]
    if (len(usr) != 1 or usr[0][:3] != ["/dev/nflasha15", "/usr", "ext2"]
            or "ro" not in usr[0][3].split(",")):
        raise ValueError("expected read-only /usr")
    for name, expected in zip(LIBS, HASHES[profile], strict=True):
        path = f"/usr/lib/{name}.so"
        if read("busybox sha256sum " + path).split() != [expected, path]:
            raise ValueError(f"not stock {profile}: {name}")
    for path in ("/etc/ld.so.preload", "/tmp_bt/mods/MenuTouchFull.mod"):
        if read(f"if [ -s {path} ]; then echo present; else echo absent; fi").strip() != "absent":
            raise ValueError("possible conflicting loader: " + path)
    print(VERSIONS[profile], "stock libraries verified; /usr read-only")


def inspect_camera(transport, camera, profile):
    for _ in range(2):
        status, data = transport.read_path_filecontrol(camera, "/version.txt")
        if status not in (0, 1) or not data or bytes(data).rstrip(b"\0\r\n") != VERSIONS[profile].encode():
            raise ValueError("unexpected firmware build")
    camera.setTerminalEnable(True)
    try:
        time.sleep(0.8)
        transport._drain_terminal(camera.dev)

        def read(cmd):
            result = transport.exec_readonly_shell(camera.dev, "check_ui", cmd, 100)
            if result["exit_code"]:
                raise RuntimeError("camera read failed: " + cmd)
            return result["output"]

        inspect_ui(profile, read)
    finally:
        camera.setTerminalEnable(False)
