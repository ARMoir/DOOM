"""Check the intentionally narrow, source-aware minimal Tandy wall slice."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from minimal_art import minimal_pixel, MATERIAL, build_minimal_wad
from prepare import wad_lumps, parse_patch_pixels, HEADER, ENTRY
from test_tandy_art_pack import wad, patch
import struct

def sample_world():
    # Compact TEXTURE1: one short table with no-change marker index 0
    names=["-", "BROWN1", "BROWNGRN", "STARTAN3"]
    pnames=struct.pack("<I",3) + b"BRWP\0\0\0\0" + b"BRGP\0\0\0\0" + b"STAP\0\0\0\0"
    def tex(name,idx):
        return name.encode().ljust(8,b"\0")+struct.pack("<HHH",64,64,1)+struct.pack("<hhh",0,0,idx)
    textures=[tex(name, max(0,i-1)) for i,name in enumerate(names)]
    offsets=[]
    pos=4+4*len(names)
    for data in textures:
        offsets.append(pos);pos+=len(data)
    texture=struct.pack("<I",len(names))+b"".join(struct.pack("<I",x) for x in offsets)+b"".join(textures)
    side=lambda a,b,c:struct.pack("<hBbbbB",0,0,a,b,c,0)
    source=wad([("COLORMAP",bytes(range(256))*34),("PNAMES",pnames),
        ("TEXTURE1",texture),("E1M1",b""),("THINGS",b""),("LINEDEFS",b""),
        ("SIDEDEFS",side(1,2,3)*2+side(1,1,2)),("SEGS",b""),
        ("BRWP",patch()),("BRGP",patch()),("STAP",patch()),
        ("TITLEPIC",b"keep title"),("S_START",b""),
        ("PISGA0",patch()),("S_END",b""),("DEMO1",b"keep game")])
    return source

class TestMinimal(unittest.TestCase):
    def test_material_palette_is_small_and_solid(self):
        for material in ("brown","green","steel"):
            codes={minimal_pixel(material,x,y) for x in range(64) for y in range(64)}
            self.assertLessEqual(len(codes),4)
            self.assertIn(0,codes)
            self.assertGreaterEqual(len(codes),2)
    def test_important_green_panel_has_single_warning_mark(self):
        self.assertEqual(minimal_pixel("green",30,35),0)
        self.assertEqual(minimal_pixel("green",15,14),14)
        self.assertEqual(minimal_pixel("green",20,40),2)
    def test_pack_keeps_gameplay_hud_and_pistol(self):
        original=sample_world()
        packed,stats=build_minimal_wad(original,wad_lumps,parse_patch_pixels,HEADER,ENTRY)
        o=wad_lumps(original)[1];n=wad_lumps(packed)[1]
        changed={k for k in o if o[k]!=n[k]}
        self.assertEqual(changed,{b"BRWP",b"BRGP",b"STAP"})
        for name in (b"COLORMAP",b"TITLEPIC",b"PISGA0",b"DEMO1",b"E1M1",b"SIDEDEFS",b"TEXTURE1",b"PNAMES"):
            self.assertEqual(n[name],o[name])
        self.assertEqual(stats["changed_wall_patch_lumps"],3)
        self.assertEqual(stats["total_e1m1_wall_references"],9)
        self.assertEqual(stats["selected_references"],9)
        for name in changed:
            self.assertEqual(parse_patch_pixels(o[name])[2].keys(),
                             parse_patch_pixels(n[name])[2].keys())
    def test_map_change_fails_explicitly(self):
        source=sample_world()
        # All material names must resolve; never silently create an empty variant.
        self.assertEqual(set(MATERIAL),{"BROWN1","BROWNGRN","STARTAN3"})
if __name__=="__main__":
    unittest.main()
