"""E1M1 Sim profile WAD integrity, hand-drawn materials and font checks."""
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sim_episode import (FONT,sim_material,sim_pixel,glyph_pixel,
                         clean_hud_background,make_sim_wad,recolor_ui_lump,outlined_text_patch)
from test_minimal_art import sample_world
from test_tandy_art_pack import wad,patch
from prepare import HEADER,ENTRY,wad_lumps,parse_patch_pixels
from tandy_art import raster_patch
import struct

class TestSim(unittest.TestCase):
    def test_materials_remain_distinct_and_sparse(self):
        samples={}
        for name in ("STARTAN3","BROWN1","GRAY4","COMP2","BIGDOOR1",
                     "LITE2","SUPPORT1","STONE3","TEKWALL2","STEP6"):
            material=sim_material(name)
            colors={sim_pixel(material,x,y) for x in range(64) for y in range(64)}
            self.assertGreaterEqual(len(colors),2)
            self.assertLessEqual(len(colors),5)
            samples[name]=material
        self.assertEqual(samples["COMP2"],"computer")
        self.assertNotEqual(samples["STARTAN3"],samples["BIGDOOR1"])
        self.assertEqual(samples["STEP6"],"step")
        self.assertNotEqual(samples["STEP6"],"switch")
        # A stair riser must have a continuous light leading edge, not
        # a computer/switch button or detached patchwork at its center.
        self.assertEqual({sim_pixel("step",x,12) for x in range(64)},{15})
        self.assertEqual({sim_pixel("step",x,20) for x in range(64)},{7})
    def test_font_is_legible_complete_uppercase(self):
        self.assertTrue(all(c in FONT for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"))
        for ch,glyph in FONT.items():
            self.assertEqual(len(glyph),7)
            self.assertTrue(all(len(row)==5 for row in glyph))
            self.assertTrue(all(set(row)<=set("01") for row in glyph))
        self.assertTrue(glyph_pixel("A",32,32))
    def test_original_hud_font_is_not_modified(self):
        old=patch()
        for name in (b"STCFN065",b"STGANUM3",b"STYSNUM8",b"STGNUM2",b"STFST00"):
            self.assertIsNone(recolor_ui_lump(name,old,parse_patch_pixels,raster_patch))
    def test_outline_preserves_inner_ink_and_origin(self):
        old=patch()
        outlined=outlined_text_patch(old,parse_patch_pixels)
        self.assertIsNotNone(outlined)
        w,h,orig=parse_patch_pixels(old)
        nw,nh,changed=parse_patch_pixels(outlined)
        self.assertEqual((nw,nh),(w+4,h+2))
        xoff,yoff=struct.unpack_from("<hh",old,4)
        self.assertEqual(struct.unpack_from("<hh",outlined,4),(xoff+2,yoff+1))
        for (x,y),(off,_) in orig.items():
            newoff,_=changed[(x+2,y+1)]
            self.assertEqual(old[off],outlined[newoff])
        self.assertTrue(any(outlined[off]==0 for off,_ in changed.values()))
    def test_no_map_or_colormap_modified(self):
        # Three sample walls + one UI font and raw status bar.
        original=sample_world()
        order,lumps=wad_lumps(original)
        expanded=[]
        for name,off,size in order:
            if name.rstrip(b"\0")==b"TITLEPIC":
                expanded.extend([("STBAR",bytes(60*32)),("STCFN065",patch()),("M_NEWG",patch())])
            expanded.append((name.rstrip(b"\0").decode(),original[off:off+size]))
        src=wad(expanded)
        out,report=make_sim_wad(src,wad_lumps,parse_patch_pixels,HEADER,ENTRY)
        old=wad_lumps(src)[1];new=wad_lumps(out)[1]
        self.assertEqual(report["e1m1_wall_textures"],3)
        for k in (b"COLORMAP",b"E1M1",b"THINGS",b"LINEDEFS",
                  b"SIDEDEFS",b"DEMO1",b"TITLEPIC",b"BRWP",b"BRGP",b"STAP"):
            self.assertEqual(old[k],new[k],k)
        self.assertNotEqual(old[b"PISGA0"],new[b"PISGA0"])
        self.assertEqual(old[b"PISGA0"][:8],new[b"PISGA0"][:8])
        self.assertEqual(new[b"PNAMES"][4:len(old[b"PNAMES"])], old[b"PNAMES"][4:])
        self.assertEqual(new[b"TEXTURE1"][:4], old[b"TEXTURE1"][:4])
        self.assertEqual([n for n,_,_ in wad_lumps(out)[0]][:len(expanded)],
                         [n for n,_,_ in wad_lumps(src)[0]])
        self.assertEqual(old[b"STBAR"],new[b"STBAR"])
        self.assertEqual(old[b"STCFN065"],new[b"STCFN065"])
        self.assertNotEqual(old[b"M_NEWG"],new[b"M_NEWG"])
    def test_centered_and_right_aligned_words_keep_their_ink_position(self):
        old = patch()
        width = struct.unpack_from("<h", old)[0]
        for name, alignment in ((b"WILV00",2),(b"WIENTER",2),(b"WIF",2),(b"WISUCKS",1)):
            out = recolor_ui_lump(name, old, parse_patch_pixels)
            new_width, _, left, _ = struct.unpack_from("<hhhh", out)
            self.assertEqual((320 - width)//alignment, (320 - new_width)//alignment - left + 2)
if __name__=="__main__": unittest.main()
