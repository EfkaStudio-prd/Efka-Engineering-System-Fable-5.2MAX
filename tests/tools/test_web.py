import importlib.util
import os
import sys
import tempfile
import unittest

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

web = load("web")

class WebTests(unittest.TestCase):
    def make(self, body):
        d=tempfile.mkdtemp(); p=os.path.join(d,"index.html"); open(p,"w").write(body); return p
    def ids(self,r): return {x["id"]:x["status"] for x in r.rows}
    def check(self,body,cid,status="FAIL"):
        r=web.check_web(self.make(body)); self.assertEqual(self.ids(r).get("web."+cid),status); return r
    def page(self, body="", head=""):
        prefix = "<html lang=x><head><title>x</title><meta name=viewport content='width=device-width'>"
        return prefix + head + "</head><body>" + body + "</body></html>"
    def test_01_clean(self):
        s = (
            '''<!doctype html><html lang="en"><head><meta name="viewport" content="width=device-width, initial-scale=3">'''
            '''<title>Good page</title><style>:root{--ink:#123;--paper:#fff;--hero:#123;--accent:#06c}*{box-sizing:border-box}'''
            '''body{margin:0;color:var(--ink);font:16px Arial,sans-serif}main{max-width:100%;display:grid;'''
            '''grid-template-columns:repeat(auto-fit,minmax(200px,1fr))}.hero{background:var(--hero);color:#fff;padding:24px}.card{'''
            '''background:#fff;padding:20px}button{min-height:44px;padding:10px}button:focus-visible{outline:3px solid #f90}'''
            '''a{color:#0645ad;transition:color .2s}@media (max-width:700px){main{display:block}}'''
            '''@media (prefers-reduced-motion:reduce){a{transition:none}}</style></head><body><header>'''
            '''<div class="hero"><h1>Welcome</h1><p>Accessible design.</p></div></header><main>'''
            '''<section class="card"><h2>Details</h2><p>Readable card.</p><form><label for="email">Email</label>'''
            '''<input id="email" type="email"></form><button title="Send">Send</button></section>'''
            '''<table><caption>Scores</caption><tr><th>Item</th><th>Value</th></tr><tr><td>A</td><td>1</td></tr>'''
            '''</table></main></body></html>'''
        )
        r=web.check_web(self.make(s)); self.assertEqual(r.count("FAIL"),0)
    def test_02_missing_file(self): self.assertEqual(web.check_web("/missing/no.html").rows[0]["status"],"FAIL")
    def test_03_empty(self): self.check("", "parse")
    def test_04_lang(self): self.check("<html><body><h1>x</h1></body></html>","lang")
    def test_05_title(self): self.check("<html lang=x><body><h1>x</h1></body></html>","title")
    def test_06_viewport(self): self.check("<html lang=x><head><title>x</title></head><body><h1>x</h1></body></html>","viewport")
    def test_07_h1(self):
        self.check(self.page("<h1>a</h1><h1>b</h1>"), "h1")
    def test_08_heading(self):
        self.check(self.page("<h1>a</h1><h3>b</h3>"), "heading_order")
    def test_09_landmarks(self):
        self.check(self.page("<h1>a</h1>"), "landmarks", "FAIL")
    def test_10_img(self):
        self.check(self.page("<h1>a</h1><img src=x>"), "img_alt")
    def test_11_form(self):
        self.check(self.page("<h1>a</h1><input>"), "form_labels")
    def test_12_button(self):
        self.check(self.page("<h1>a</h1><button></button>"), "button_names")
    def test_13_placeholder(self):
        self.check(self.page("<h1>TODO</h1>"), "placeholder_text")
    def test_14_external(self):
        head = "<link rel=stylesheet href='https://cdn.test/a.css'>"
        self.check(self.page("<h1>x</h1>", head), "external")
    def test_15_contrast_grey(self):
        head = "<style>p{color:#999}</style>"
        self.check(self.page("<h1>x</h1><p>x</p>", head), "contrast")
    def test_16_contrast_dark(self):
        head = "<style>.x{background:#123;color:#fff}</style>"
        body = "<h1>x</h1><section class=x>good</section>"
        r=web.check_web(self.make(self.page(body, head)))
        self.assertNotEqual(self.ids(r).get("web.contrast"),"FAIL")
    def test_17_focus(self):
        head = "<style>button{outline:none}</style>"
        self.check(self.page("<h1>x</h1><button>x</button>", head), "focus")
    def test_18_motion(self):
        head = "<style>a{transition:all .2s}</style>"
        self.check(self.page("<h1>x</h1><a href=x>x</a>", head), "motion", "WARN")
    def test_19_tokens(self):
        self.check(self.page("<h1>x</h1>"), "tokens", "WARN")
    def test_20_fonts(self):
        head = "<style>p{font-family:A}h1{font-family:B}h2{font-family:C}</style>"
        body = "<h1>x</h1><h2>x</h2><p>x</p>"
        self.check(self.page(body, head), "fonts", "WARN")
    def test_21_font_size(self):
        head = "<style>p{font-size:8px}</style>"
        self.check(self.page("<h1>x</h1><p>x</p>", head), "font_size")
    def test_22_responsive(self):
        self.check(self.page("<h1>x</h1>"), "responsive", "WARN")
    def test_23_touch(self):
        head = "<style>button{height:20px}</style>"
        self.check(self.page("<h1>x</h1><button>x</button>", head), "touch_targets", "FAIL")
    def test_24_table(self):
        body = "<h1>x</h1><table><tr><td>x</td></tr></table>"
        self.check(self.page(body), "table_semantics", "WARN")
    def test_25_large_threshold(self):
        head = "<style>p{font-size:24px;color:#999}</style>"
        r=web.check_web(self.make(self.page("<h1>x</h1><p>x</p>", head)))
        self.assertEqual(self.ids(r)["web.contrast"],"FAIL")
    def test_26_svg_warn(self):
        body = "<h1>x</h1><svg><path/></svg>"
        r=web.check_web(self.make(self.page(body)))
        self.assertEqual(self.ids(r)["web.img_alt"],"FAIL")
    def test_27_gradient_warn(self):
        head = "<style>p{background:linear-gradient(#fff,#000);color:#777}</style>"
        r=web.check_web(self.make(self.page("<h1>x</h1><p>x</p>", head)))
        self.assertEqual(self.ids(r)["web.contrast"],"WARN")
    def test_28_reference_values(self):
        c=web.css
        self.assertAlmostEqual(c.contrast(c.parse_color("#000"),c.parse_color("#fff")),21,2)
        self.assertLess(c.contrast(c.parse_color("#777"),c.parse_color("#fff")),4.5)
        self.assertGreater(c.contrast(c.parse_color("#767676"),c.parse_color("#fff")),4.5)

    def test_29_svg_presentation_allowed(self):
        body = "<h1>x</h1><svg role=presentation><path/></svg>"
        r=web.check_web(self.make(self.page(body)))
        self.assertEqual(self.ids(r)["web.img_alt"],"PASS")
    def test_30_landmark_roles(self):
        body = "<div role=main><h1>x</h1></div>"
        r=web.check_web(self.make(self.page(body)))
        self.assertEqual(self.ids(r)["web.landmarks"],"WARN")
    def test_31_reduced_motion_disables_all(self):
        head = "<style>a{transition:all .2s}@media (prefers-reduced-motion: reduce){*{transition:none;animation:none}}</style>"
        body = self.page("<h1>x</h1><a href=x>x</a>", head)
        r=web.check_web(self.make(body)); self.assertEqual(self.ids(r)["web.motion"],"PASS")
    def test_32_touch_warn_between_24_and_44(self):
        head = "<style>button{height:30px}</style>"
        body = self.page("<h1>x</h1><button>x</button>", head)
        r=web.check_web(self.make(body)); self.assertEqual(self.ids(r)["web.touch_targets"],"WARN")

if __name__ == "__main__": unittest.main()
