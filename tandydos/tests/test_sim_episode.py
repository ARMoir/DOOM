"""E1M1 Sim profile WAD integrity, hand-drawn materials and font checks."""
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sim_episode import (FONT,sim_material,sim_pixel,glyph_pixel,
                         clean_hud_background,make_sim_wad,recolor_ui_lump)
from test_minimal_art import sample_world
from test_tandy_art_pack import wad,patch
from prepare import HEADER,ENTRY,wad_lumps,parse_patch_pixels
from tandy_art import raster_patch
import struct

class TestSim(unittest.TestCase):
    def test_materials_remain_distinct_and_sparse(self):
        samples={}
        for name in ("STARTAN3","BROWN1","GRAY4","COMP2","BIGDOOR1",
                     "LITE2","SUPPORT1","STONE3","TEKWALL2"):
            material=sim_material(name)
            colors={sim_pixel(material,x,y) for x in range(64) for y in range(64)}
            self.assertGreaterEqual(len(colors),2)
            self.assertLessEqual(len(colors),5)
            samples[name]=material
        self.assertEqual(samples["COMP2"],"computer")
        self.assertNotEqual(samples["STARTAN3"],samples["BIGDOOR1"])
    def test_hud_has_solid_sensible_boundaries(self):
        raw=clean_hud_background(bytes(60*32))
        self.assertEqual(len(raw),1920)
        for color in raw:
            self.assertIn(color>>4,(0,7,8,15))
            self.assertIn(color&15,(0,7,8,15))
    def test_font_is_legible_complete_uppercase(self):
        self.assertTrue(all(c in FONT for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"))
        for ch,glyph in FONT.items():
            self.assertEqual(len(glyph),7)
            self.assertTrue(all(len(row)==5 for row in glyph))
            self.assertTrue(all(set(row)<=set("01") for row in glyph))
        self.assertTrue(glyph_pixel("A",32,32))
    def test_numeric_patch_still_parses_and_preserves_anchor(self):
        old=patch()
        for name in (b"STCFN065",b"STGANUM3",b"STYSNUM8",b"STGNUM2"):
            new=recolor_ui_lump(name,old,parse_patch_pixels,raster_patch)
            self.assertIsNotNone(new)
            self.assertEqual(parse_patch_pixels(new)[:2],(24,24))
            self.assertEqual(new[:8],old[:8])
    def test_no_map_or_colormap_modified(self):
        # Three sample walls + one UI font and raw status bar.
        original=sample_world()
        order,lumps=wad_lumps(original)
        expanded=[]
        for name,off,size in order:
            if name.rstrip(b"\0")==b"TITLEPIC":
                expanded.extend([("STBAR",bytes(60*32)),("STCFN065",patch())])
            expanded.append((name.rstrip(b"\0").decode(),original[off:off+size]))
        src=wad(expanded)
        out,report=make_sim_wad(src,wad_lumps,parse_patch_pixels,HEADER,ENTRY)
        old=wad_lumps(src)[1];new=wad_lumps(out)[1]
        self.assertEqual(report["e1m1_wall_textures"],3)
        for k in (b"COLORMAP",b"E1M1",b"THINGS",b"LINEDEFS",
                  b"SIDEDEFS",b"DEMO1",b"TITLEPIC",b"PISGA0",b"PNAMES",b"TEXTURE1"):
            self.assertEqual(old[k],new[k],k)
        self.assertNotEqual(old[b"STBAR"],new[b"STBAR"])
        self.assertNotEqual(old[b"STCFN065"],new[b"STCFN065"])
if __name__=="__main__": unittest.main()
