"""Flat wall path contracts: preserve DOOM tier geometry and significant cues."""
from pathlib import Path
import unittest
ENGINE=Path(__file__).resolve().parents[1]/"engine"
DRAW=(ENGINE/"r_draw.c").read_text()
DATA=(ENGINE/"r_data.c").read_text()
VIDEO=(ENGINE/"i_vcga.c").read_text()
SELECT=(ENGINE.parent/"selector.c").read_text()
class TestTandyShadedWalls(unittest.TestCase):
    def test_no_texture_sampling_in_solid_wall_writer(self):
        block=VIDEO.split("void R_DrawTandySolidWall(",1)[1].split("\n#endif",1)[0]
        self.assertIn("rgbicolor",block)
        self.assertIn("PACKED_STRIDE",block)
        self.assertNotIn("colormap[",block)
        self.assertNotIn("source[",block)
    def test_important_gameplay_materials_remain_textured(self):
        import re
        block = DATA.split("static uint8_t TandyClassifyMaterial(", 1)[1].split("\n}", 1)[0]
        self.assertIn("_fmemcpy(name, texture_name, sizeof(name))", block)
        self.assertTrue(block.rstrip().endswith("return 0;"))
        prefixes = re.findall(r'memcmp\(name, "(\w+)", \d+\)', block)
        self.assertTrue(prefixes)
        for landmark in ("BIGDOOR2", "BIGDOOR4", "DOOR3", "EXITDOOR", "EXITSIGN",
                         "STEP1", "STEP6", "SW1STRTN", "SW2STRTN", "COMPTALL",
                         "TEKWALL1", "SUPPORT2", "LITE3", "SLADWALL", "NUKE24", "PLANET1",
                         "BRNBIGC", "BRNBIGL", "BRNBIGR"):
            self.assertFalse(landmark.startswith(tuple(prefixes)), landmark)
        self.assertIn('memcmp(name, "STARGR1", 7)', block.split("return 0;", 1)[0])
        self.assertIn('memcmp(name, "BROWNGRN", 8)', block.split("return 0;", 1)[0])
        self.assertIn('memcmp(name, "BROWN1", sizeof("BROWN1"))', block.split("return 0;", 1)[0])
        self.assertIn("R_DrawWallTier(textoptexture", DRAW)
        self.assertIn("R_DrawWallTier(texbottomtexture", DRAW)
    def test_no_bsp_or_gameplay_rewrite(self):
        self.assertIn("R_TandyMaterialCode",DRAW)
        self.assertIn("!(use_solid && all_solid)",DRAW)
        self.assertIn("!maskedtexture",DRAW)
        self.assertIn("rw_scale",DRAW)
    def test_switches_are_available(self):
        self.assertIn('same(argv[i], "flat")',SELECT)
        self.assertIn('"-walls"',SELECT)
        self.assertIn('"near"',SELECT)
        self.assertIn('"off"',SELECT)
        self.assertIn('I_TandyWallMode',VIDEO)
    def test_preserve_original_wall_drawer(self):
        self.assertIn("R_DrawColumnSprite(dcvars);",VIDEO)
        self.assertIn("tandy_fastwalls",VIDEO)
if __name__=="__main__": unittest.main()
