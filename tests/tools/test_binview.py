import importlib.util
import os
import struct
import shutil
import subprocess
import tempfile
import sys
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
for _lib in (os.path.join(HERE, "..", "..", "lib"),):
    if os.path.isdir(os.path.join(_lib, "eesx")) and _lib not in sys.path:
        sys.path.insert(0, _lib)


def load(name):
    for base in (HERE, os.path.join(HERE, "..", "..", "lib", "eesx")):
        p = os.path.join(base, name + ".py")
        if os.path.isfile(p):
            spec = importlib.util.spec_from_file_location("eesx_" + name, p)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
    raise ImportError(name)

# binview is loaded directly because it is not a Report checker.
binview = load("binview")

class BinviewTests(unittest.TestCase):
    def write(self, data):
        folder = tempfile.mkdtemp(); path = os.path.join(folder, "sample.bin")
        with open(path, "wb") as stream: stream.write(data)
        return path

    def elf64(self):
        data = bytearray(0x200)
        data[:16] = b"\x7fELF" + bytes([2, 1, 1, 0]) + bytes(8)
        struct.pack_into("<HHIQQQIHHHHHH", data, 16, 2, 62, 1, 0x401000, 0, 0x80, 0, 64, 0, 0, 64, 2, 1)
        struct.pack_into("<IIQQQQIIQQ", data, 0x80, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
        return bytes(data)

    def test_01_text(self):
        result = binview.view(self.write(b"hello world\nhttps://example.test\n"))
        self.assertTrue(result["ok"]); self.assertEqual(result["kind"], "text")

    def test_02_elf(self):
        result = binview.view(self.write(self.elf64()))
        self.assertEqual(result["kind"], "elf"); self.assertEqual(result["facts"]["machine"], "x86-64")

    def test_03_truncated_elf(self):
        result = binview.view(self.write(b"\x7fELF\x02\x01")); self.assertFalse(result["ok"]); self.assertIn("ERROR:", result["text"])

    def test_04_zip(self):
        folder = tempfile.mkdtemp(); path = os.path.join(folder, "a.zip")
        with zipfile.ZipFile(path, "w") as archive: archive.writestr("word/document.xml", "x")
        result = binview.view(path); self.assertEqual(result["kind"], "zip"); self.assertEqual(result["facts"]["zip_guess"], "docx")

    def test_05_png(self): self.assertEqual(binview.view(self.write(b"\x89PNG\r\n\x1a\n"))["kind"], "png")
    def test_06_entropy(self): self.assertGreater(binview.view(self.write(bytes(range(256))*32))["facts"]["entropy"], 7.5)
    def test_07_hex(self): self.assertIn("Hex 0x0:16", binview.view(self.write(bytes(range(32))), {"hex":"0:16"})["text"])
    def test_08_hex_hexoffset(self): self.assertIn("0x10", binview.view(self.write(bytes(range(64))), {"hex":"0x10:4"})["text"])
    def test_09_at(self): self.assertIn("little:", binview.view(self.write(bytes(range(32))), {"at":"1"})["text"])
    def test_10_budget(self): self.assertIn("truncated", binview.view(self.write(b"x"*1000), {"budget":100})["text"])
    def test_11_missing(self): self.assertFalse(binview.view("/no/such/file")["ok"])
    def test_12_strings_groups(self):
        text = b"https://example.test /tmp/a.txt %s error failed v1.2.3 " + b"A" * 50
        result = binview.view(self.write(text)); self.assertGreater(result["facts"]["ascii_strings"], 0); self.assertIn("URLs:", result["text"])
    def test_13_magic_families(self):
        pe = bytearray(68); pe[:2] = b"MZ"; struct.pack_into("<I", pe, 60, 64)
        pe[64:68] = b"PE\0\0"
        for magic, kind in ((bytes(pe), "pe"), (b"PK\x03\x04", "zip"), (b"\x1f\x8b", "gzip"), (b"%PDF", "pdf"), (b"RIFF", "riff")):
            self.assertEqual(binview.view(self.write(magic))["kind"], kind)

    def pe32(self):
        data = bytearray(0x300); data[:2] = b"MZ"; struct.pack_into("<I", data, 60, 0x80)
        data[0x80:0x84] = b"PE\0\0"
        struct.pack_into("<HHIIIHH", data, 0x84, 0x14c, 1, 1700000000, 0, 0, 0xe0, 0x102)
        opt = 0x98; struct.pack_into("<H", data, opt, 0x10b); struct.pack_into("<I", data, opt + 16, 0x1000)
        struct.pack_into("<I", data, opt + 28, 0x400000); struct.pack_into("<H", data, opt + 68, 3)
        section = opt + 0xe0; data[section:section + 8] = b".text\0\0\0"
        struct.pack_into("<IIII", data, section + 8, 0x10, 0x1000, 0x10, 0x200); data[0x200:0x210] = b"X" * 16
        return bytes(data)

    def test_14_minimal_pe(self):
        result = binview.view(self.write(self.pe32())); self.assertTrue(result["ok"]); self.assertEqual(result["kind"], "pe")

    @unittest.skipUnless(shutil.which("gcc"), "gcc is optional")
    def test_15_stripped_elf(self):
        folder = tempfile.mkdtemp(); source = os.path.join(folder, "x.c"); binary = os.path.join(folder, "x")
        with open(source, "w") as stream: stream.write("int main(void){return 0;}\n")
        subprocess.check_call(["gcc", source, "-s", "-o", binary])
        result = binview.view(binary); self.assertEqual(result["kind"], "elf"); self.assertTrue(result["facts"]["stripped"])

if __name__ == "__main__": unittest.main()
