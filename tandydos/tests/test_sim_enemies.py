import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import parse_patch_pixels
from sim_enemies import build_enemy
from test_tandy_art_pack import patch


class TestSimEnemies(unittest.TestCase):
    def test_shared_ega_columns_can_have_independent_vga_materials(self):
        ega = bytearray(patch(4, 6))
        vga = bytearray(patch(4, 6, value=112))  # green uniform
        for x in (1, 2, 3):
            struct.pack_into("<I", ega, 8+4*x, struct.unpack_from("<I", ega, 8)[0])
        for (x, _), (offset, _) in parse_patch_pixels(vga)[2].items():
            if x >= 2:
                vga[offset] = 92  # steel
        result = build_enemy(b"POSSA1", ega, vga, parse_patch_pixels)
        pixels = parse_patch_pixels(result)[2]
        self.assertEqual({c for (x, _), (_, c) in pixels.items() if x < 2}, {0x22})
        self.assertEqual({c for (x, _), (_, c) in pixels.items() if x >= 2}, {0x77})
        a, b, c, d = struct.unpack_from("<4I", result, 8)
        self.assertEqual(a, b)
        self.assertEqual(c, d)
        self.assertNotEqual(a, c)

    def test_rejects_incompatible_reference_art(self):
        original = patch(2, 5)
        different_mask = bytearray(original)
        different_mask[struct.unpack_from("<I", original, 8)[0]] = 255
        for reference in (None, patch(3, 5), different_mask):
            with self.subTest(reference=type(reference)), self.assertRaises(ValueError):
                build_enemy(b"TROOA1", original, reference, parse_patch_pixels)
