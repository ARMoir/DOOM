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
        for prefix in ("DOOR","EXIT","STEP","SW1","SW2","SWIT",
                       "COMP","TEK","SUPPORT","LITE","SLAD"):
            self.assertIn('"'+prefix+'"',DATA)
        self.assertIn("return 0;",DATA)
        self.assertIn("R_TandyUseSolid(texture)",DRAW)
        self.assertIn("R_DrawSegTextureColumn(textoptexture",DRAW)
        self.assertIn("R_DrawSegTextureColumn(texbottomtexture",DRAW)
    def test_no_bsp_or_gameplay_rewrite(self):
        self.assertIn("R_TandyMaterialCode",DRAW)
        self.assertIn("requires_texcoords = false;",DRAW)
        self.assertIn("!maskedtexture",DRAW)
        self.assertIn("rw_scale",DRAW)
    def test_switches_and_mode_are_opt_in(self):
        self.assertIn('same(argv[i], "flat")',SELECT)
        self.assertIn('"-walls"',SELECT)
        self.assertIn('"near"',SELECT)
        self.assertIn('"off"',SELECT)
        self.assertIn('I_TandyWallMode',VIDEO)
    def test_preserve_original_wall_drawer(self):
        self.assertIn("R_DrawColumnSprite(dcvars);",VIDEO)
        self.assertIn("tandy_fastwalls",VIDEO)
if __name__=="__main__": unittest.main()
