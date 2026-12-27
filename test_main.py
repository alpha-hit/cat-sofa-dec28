import os
import struct
import unittest
import zlib

import main


class TestEntry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rgb = main.render()
        cls.png = main.png_bytes(cls.rgb)

    def test_render_size(self):
        self.assertEqual(len(self.rgb), 1024 * 1024 * 3)

    def test_deterministic(self):
        self.assertEqual(main.render(), self.rgb)

    def test_png_header_and_dimensions(self):
        self.assertTrue(self.png.startswith(b"\x89PNG\r\n\x1a\n"))
        w, h = struct.unpack(">II", self.png[16:24])
        self.assertEqual((w, h), (1024, 1024))

    def test_png_under_one_mib(self):
        self.assertLessEqual(len(self.png), 1048576)

    def test_png_decodes(self):
        pos, idat = 8, b""
        while pos < len(self.png):
            ln = struct.unpack(">I", self.png[pos:pos + 4])[0]
            tag = self.png[pos + 4:pos + 8]
            if tag == b"IDAT":
                idat += self.png[pos + 8:pos + 8 + ln]
            pos += 12 + ln
        raw = zlib.decompress(idat)
        self.assertEqual(len(raw), 1024 * (1 + 1024 * 3))

    def test_scene_colours_present(self):
        # orange cat, teal sofa, cream wall all actually drawn
        for col in (main.ORANGE, main.TEAL, main.CREAM):
            self.assertIn(bytes(col), self.rgb)

    def test_output_path_env(self):
        old = os.environ.get("MAKEFUN_OUTPUT_DIR")
        os.environ["MAKEFUN_OUTPUT_DIR"] = "/tmp/somewhere"
        try:
            self.assertEqual(main.output_path(), "/tmp/somewhere/entry.png")
        finally:
            if old is None:
                del os.environ["MAKEFUN_OUTPUT_DIR"]
            else:
                os.environ["MAKEFUN_OUTPUT_DIR"] = old


if __name__ == "__main__":
    unittest.main()
