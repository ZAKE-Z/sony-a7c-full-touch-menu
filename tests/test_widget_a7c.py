"""Offline tests for the two native ILCE-7C menu profiles."""
import io
import struct
import sys
import unittest
from unittest.mock import Mock, call
from pathlib import Path

from elftools.elf.elffile import ELFFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src/touch"))
import widget_a7c as a
import check_widget_a7c as check


class A7CWidget(unittest.TestCase):
    def images(self):
        profiles = [p for p in a.LAYOUT if (a.OUT/p/"libObj.so").exists()]
        if not profiles:
            self.skipTest("no local firmware images built")
        return profiles

    def test_exact_rollback_and_dispatch(self):
        for profile in self.images():
            size,table,handlers = a.LAYOUT[profile]
            with self.subTest(profile=profile):
                work = a.OUT/profile
                data = (work/"libObj.so").read_bytes()
                original = a.revert(profile,data)
                self.assertEqual(a.sha(original),a.HASHES[profile][0])
                self.assertEqual(len(original),size)
                changed = {i for start,n in [(28,4),(44,2),(table,4),(table+8,4),(table+16,4)]
                           for i in range(start,start+n)}
                restored = bytearray(data[:size])
                for i in changed:
                    restored[i] = original[i]
                self.assertTrue(restored == original)
                elf = ELFFile(io.BytesIO(data))
                loads = [s for s in elf.iter_segments() if s["p_type"]=="PT_LOAD"]
                self.assertEqual([s["p_flags"] for s in loads],[5,6,5])
                for left,right in zip(loads,loads[1:]):
                    self.assertLessEqual(left["p_vaddr"]+left["p_memsz"],right["p_vaddr"])
                self.assertEqual(loads[-1]["p_offset"],a.FILE)
                self.assertEqual(loads[-1]["p_vaddr"],a.VA)
                self.assertEqual(elf["e_phoff"]+elf["e_phnum"]*elf["e_phentsize"],len(data))
                self.assertEqual(loads[-1].data()[:-192],(work/"ui.bin").read_bytes())
                with (work/"ui.elf").open("rb") as f:
                    symbols = {s.name:s["st_value"] for s in
                               ELFFile(f).get_section_by_name(".symtab").iter_symbols()}
                self.assertNotIn("mt_input",symbols)
                self.assertEqual(symbols["native_state"],0x1498700)
                self.assertLessEqual(symbols["native_state"]+672,loads[1]["p_vaddr"]+loads[1]["p_memsz"])
                for i,action in enumerate(("move","press","release")):
                    pos = table+8*i
                    self.assertEqual(struct.unpack_from("<II",original,pos),(handlers[i],0))
                    addr,adjust = struct.unpack_from("<II",data,pos)
                    self.assertEqual((addr,adjust),(symbols["widget_"+action]|1,0))
                    self.assertTrue(a.VA < addr < a.VA+loads[-1]["p_filesz"]-192)

    def test_reject_mixed_or_damaged_firmware(self):
        for profile in self.images():
            wrong = "203" if profile == "200" else "200"
            work = a.OUT/profile
            data = (work/"libObj.so").read_bytes()
            original = a.revert(profile,data)
            with self.assertRaises(ValueError):
                a.build(wrong,original,work)
            with self.assertRaises(ValueError):
                a.build(profile,data,work)
            bad = bytearray(data)
            bad[0x100000] ^= 1
            with self.assertRaises(ValueError):
                a.revert(profile,bad)
            with self.assertRaises(ValueError):
                a.revert(profile,data[:-1])

    def test_preflight(self):
        with self.assertRaises(ValueError):
            check.identify("DSC-ZV1", "2.00")
        with self.assertRaises(ValueError):
            check.identify("ILCE-7C", "2.01")
        for p in a.VERSIONS:
            self.assertEqual(check.identify("ILCE-7C", "2."+p[1:]), p)
            reads = {"cat /version.txt": a.VERSIONS[p],
                     "busybox cat /proc/mounts": "/dev/nflasha15 /usr ext2 ro,noatime 0 0"}
            for name, digest in zip(a.LIBS, a.HASHES[p]):
                path = f"/usr/lib/{name}.so"
                reads["busybox sha256sum "+path] = digest+"  "+path
            def read(cmd):
                return "absent" if cmd.startswith("if [ -s ") else reads[cmd]
            check.inspect_ui(p, read)
            for key in reads:
                with self.subTest(profile=p, command=key), self.assertRaises(ValueError):
                    check.inspect_ui(p, lambda cmd: "unexpected" if cmd == key else read(cmd))
            with self.assertRaises(ValueError):
                check.inspect_ui(p, lambda cmd: "present" if cmd.startswith("if ") else read(cmd))

    def test_preflight_stops_before_terminal_on_version_change(self):
        transport, cam = Mock(), Mock()
        transport.read_path_filecontrol.side_effect = [
            (0, a.VERSIONS[p].encode()) for p in ("203", "200")]
        with self.assertRaises(ValueError):
            check.inspect_camera(transport, cam, "203")
        self.assertEqual(transport.mock_calls, [call.read_path_filecontrol(cam, "/version.txt")]*2)
        cam.setTerminalEnable.assert_not_called()

    def test_preflight_closes_terminal_on_error(self):
        transport, cam = Mock(), Mock()
        transport.read_path_filecontrol.return_value = (0, a.VERSIONS["200"].encode())
        transport.exec_readonly_shell.return_value = {"exit_code": 1}
        with self.assertRaises(RuntimeError):
            check.inspect_camera(transport, cam, "200")
        self.assertEqual(cam.method_calls, [call.setTerminalEnable(True), call.setTerminalEnable(False)])
        transport.exec_readonly_shell.assert_called_once_with(cam.dev, "check_ui", "cat /version.txt", 100)

    def test_arm_dispatch_and_foreground(self):
        """Run the compiled Thumb entries at two different load addresses."""
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
        from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC,
                                       UC_ARM_REG_SP, UC_ARM_REG_LR,
                                       UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC)
        for p, base, manager, entry, prefix, keyboard in (
            ("200", 0x05fbc000, 0x1488fdc, 0x40c21d,
             (0xe1ec0,0x85b91,0x85bc5), (0x30ada8,0x23fd6d,0x23fda9)),
            ("203", 0x06339000, 0x148d34c, 0x139231,
             (0xe2370,0x8972d,0x89761), (0x30b950,0x241821,0x24185d)),
        ):
            with self.subTest(profile=p):
                cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
                cpu.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
                cpu.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
                ram = 0x200000
                cpu.mem_map(base, 0x1500000)
                cpu.mem_map(ram, 0x400000)
                work = a.OUT/p
                cpu.mem_write(base+a.VA, (work/"ui.bin").read_bytes())
                with (work/"ui.elf").open("rb") as f:
                    symbols = {s.name:base+s["st_value"] for s in
                               ELFFile(f).get_section_by_name(".symtab").iter_symbols()}

                def word(address, value):
                    cpu.mem_write(address, struct.pack("<I", value))

                def call(addr):
                    cpu.reg_write(UC_ARM_REG_R0, 0)
                    cpu.reg_write(UC_ARM_REG_R1, 0)
                    cpu.reg_write(UC_ARM_REG_SP, ram+0x10000)
                    cpu.reg_write(UC_ARM_REG_LR, ram|1)
                    cpu.emu_start(addr|1, ram, count=2000)
                    self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), ram)
                    return cpu.reg_read(UC_ARM_REG_R0)

                # Before UI initialization every handler must return Sony's
                # own result. Stub only the stock destinations, not the wrappers.
                for i, dest in enumerate(a.LAYOUT[p][2]):
                    cpu.mem_write(base+dest-1, bytes([71+i, 0x20, 0x70, 0x47]))
                    addr = symbols["widget_"+("move","press","release")[i]]
                    self.assertEqual(call(addr), 71+i)
                vm = ram+0x100
                word(base+manager, vm)
                word(vm, 1)
                word(vm+32, vm+64)
                word(vm+68, vm+128)
                for kind, (offset, first, second) in enumerate((keyboard, prefix), 1):
                    vt = ram+offset
                    word(vm+128, vt)
                    word(vt, base+entry)
                    word(vt+32, ram+first)
                    word(vt+36, ram+second)
                    self.assertEqual(call(symbols["keyboard_active"]), kind)
                    word(vt+36, ram+second+4)
                    self.assertEqual(call(symbols["keyboard_active"]), 0)
