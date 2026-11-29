"""SIM columns as consumed by R_DrawSegTextureColumn and R_DrawMaskedColumn."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare import parse_patch_pixels
from sim_episode import sim_material, sim_pixel, clean_hud_background, hangar_demo
from sim_walls import baked_patch, coverage_mask


class TestBakedWalls(unittest.TestCase):
    def test_wrapped_short_and_masked_columns_have_two_safe_views(self):
        for height in (8, 16, 24, 56, 72, 128):
            full = bytearray([1]) * height
            holes = full[:]
            holes[2:5] = bytes(3)
            mask = [full, holes, bytearray(height), full]
            paint = lambda x, y: y // 8 + 1
            blob, prefixed = baked_patch(4, height, mask, paint, bytes(range(16)))
            self.assertTrue(prefixed)
            self.assertEqual(struct.unpack_from("<hhhh", blob), (4, height, 0, 0))
            _, _, pixels = parse_patch_pixels(blob)
            offsets = struct.unpack_from("<4I", blob, 8)
            self.assertEqual(offsets[0], offsets[3])
            for x, pos in enumerate(offsets):
                self.assertGreaterEqual(pos-128, 8+4*4)
                expected = [paint(0, y*64//height) if mask[x][y] else 0 for y in range(height)]
                self.assertEqual(blob[pos-128:pos], bytes(expected[y % height] for y in range(128)))
                for y in range(height):
                    self.assertEqual((x, y) in pixels, bool(mask[x][y]))
                    if mask[x][y]:
                        self.assertEqual(pixels[x, y][1], expected[y])

    def test_full_height_solid_uses_one_shared_standard_post(self):
        blob, prefixed = baked_patch(256, 128, [bytes([1])*128]*256,
                                     lambda x,y: 7, bytes(range(16)))
        self.assertFalse(prefixed)
        offsets = set(struct.unpack_from("<256I", blob, 8))
        self.assertEqual(len(offsets), 1)
        start = offsets.pop()
        self.assertEqual(blob[start:start+3], bytes((0,128,0)))
        self.assertEqual(blob[start+3:start+131], bytes([7])*128)
        self.assertEqual(len(blob), 8+4*256+133)

    def test_negative_and_overlapping_patch_origins_clip_to_texture(self):
        parts = [[[(0,3)], [(1,2)]], [[(0,1)], [(0,2)]]]
        mask = coverage_mask(3,4, [(-1,-1,0), (0,2,1), (2,3,1)], parts.__getitem__)
        self.assertEqual(mask, [b"\1\1\1\0", b"\0\0\1\1", b"\0\0\0\1"])

    def test_cues_survive_full_texture_assembly(self):
        self.assertNotEqual(sim_material("DOORTRAK"),sim_material("BIGDOOR2"))
        self.assertNotEqual(sim_material("NUKE24"),sim_material("STEP6"))
        self.assertEqual({sim_pixel(sim_material("LITE3"),32,y) for y in range(64)}, {15})
        self.assertEqual({sim_pixel(sim_material("EXITSIGN"),x,y) for x in range(64)
                          for y in range(64)}, {4,8,15})
        for s, at, ink in (("SW1STRTN",47,12),("SW2STRTN",40,10)):
            self.assertEqual(sim_pixel(sim_material(s),32,at),ink)
        self.assertEqual(sim_pixel(sim_material("SW1STRTN"),32,20),
                         sim_pixel(sim_material("SW2STRTN"),32,20))

    def test_optional_hud_edits_only_label_strips(self):
        old = bytes([0x88])*1920
        new = clean_hud_background(old)
        self.assertEqual(new[:23*60], old[:23*60])
        def nibble(data,x,y):
            return (data[60*y+x//2] >> (0 if x%2 else 4)) & 15
        for y in range(23,32):
            for x in range(120):
                if x < 52 or 67 <= x < 88:
                    self.assertIn(nibble(new,x,y),(0,15))
                else:
                    self.assertEqual(nibble(new,x,y),8)

    def test_demo_selects_hangar_and_ends_at_96_commands(self):
        data = hangar_demo()
        self.assertEqual(data[:4], bytes((109,2,1,1)))
        self.assertEqual(data[-1],0x80)
        self.assertEqual(len(data),13+96*4+1)
        self.assertTrue(any(data[13:-1:4]))
        self.assertTrue(any(data[15:-1:4]))
