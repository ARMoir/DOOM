"""Regression contract for genuine Tandy 1000 EX cursor scan codes."""
import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"engine"/"i_system.c").read_text()
NATIVE={"UP":"0x29","LEFT":"0x2b","DOWN":"0x4a","RIGHT":"0x4e"}
XT={"UP":"0x48","LEFT":"0x4b","DOWN":"0x50","RIGHT":"0x4d"}
class TandyKeyboardTests(unittest.TestCase):
    def test_native_codes_and_xt_codes_remain_distinct(self):
        for name,code in NATIVE.items():
            self.assertRegex(SOURCE,r"#define\s+SC_TANDY_"+name+r"\s+"+code+r"\b")
        for name,code in XT.items():
            self.assertRegex(SOURCE,r"#define\s+SC_"+name+r"ARROW\s+"+code+r"\b")
        self.assertFalse(set(XT.values())&set(NATIVE.values()))
    def test_mapping_matches_doom_direction_events(self):
        for name in NATIVE:
            self.assertRegex(SOURCE,r"case\s+SC_TANDY_"+name+
                             r":\s*ev.data1\s*=\s*KEYD_"+name+r";")
    def test_hardware_only_and_preinterrupt(self):
        self.assertIn("if (isTandyKeyboard)",SOURCE)
        self.assertIn("MK_FP(0xffff, 0x000e)",SOURCE)
        self.assertIn("MK_FP(0xfc00, 0x0000)",SOURCE)
        self.assertLess(SOURCE.index("isTandyKeyboard = I_HasOriginalTandyKeyboard()"),
                        SOURCE.index("replaceInterrupt(oldkeyboardisr"))
    def test_release_is_decoded_before_native_mapping(self):
        self.assertLess(SOURCE.index("ev.type = ev_keyup"),SOURCE.index("if (isTandyKeyboard)"))
        self.assertLess(SOURCE.index("k &= 0x7f;"),SOURCE.index("if (isTandyKeyboard)"))
        self.assertIn("D_PostEvent(&ev);",SOURCE)
if __name__=="__main__": unittest.main()
