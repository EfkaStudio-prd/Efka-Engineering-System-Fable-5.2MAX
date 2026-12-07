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
diagram=load("diagram")
class DiagramTests(unittest.TestCase):
    def make(self,s):
        d=tempfile.mkdtemp(); p=os.path.join(d,"a.svg"); open(p,"w").write(s); return p
    def row(self,s,cid):
        r=diagram.check_diagram(self.make(s)); return {x["id"]:x["status"] for x in r.rows}["diagram."+cid]
    def base(self):
        ns=''.join('<rect data-node="n%d" x="%d" y="10" width="20" height="20"/><text x="%d" y="20">N%d</text>'%(i,i*25+5,i*25+8,i) for i in range(5))
        es=''.join('<line data-edge="n%d->n%d" x1="%d" y1="20" x2="%d" y2="20" marker-end="url(#a)"/>'%(i,i+1,i*25+25,(i+1)*25+5) for i in range(4))
        return '<svg viewBox="0 0 150 50" aria-label="Flow" role="img"><title>Flow</title><desc>Nodes</desc>'+ns+es+'</svg>'
    def test_01_clean(self): self.assertEqual(self.row(self.base(),"parse"),"PASS")
    def test_02_overlap(self):
        svg = ('<svg viewBox="0 0 100 100"><title>x</title>'
               '<rect data-node="a" x="10" y="10" width="30" height="30"/>'
               '<rect data-node="b" x="20" y="20" width="30" height="30"/></svg>')
        self.assertEqual(self.row(svg, "node_overlap"), "FAIL")
    def test_03_overflow(self):
        svg = '<svg viewBox="0 0 100 100"><title>x</title>' \
              '<rect x="90" y="90" width="20" height="20"/></svg>'
        self.assertEqual(self.row(svg, "in_view"), "FAIL")
    def test_04_text_fit(self):
        svg = ('<svg viewBox="0 0 100 100"><title>x</title>'
               '<rect x="10" y="10" width="10" height="10"/>'
               '<text x="10" y="15">Very long text here</text></svg>')
        self.assertEqual(self.row(svg, "text_fit"), "WARN")
    def test_05_required_node(self):
        rows = diagram.check_diagram(self.make(self.base()), {"nodes": ["missing"]}).rows
        self.assertEqual([x for x in rows if x["id"] == "diagram.required_nodes"][0]["status"], "FAIL")
    def test_06_required_edge(self):
        r=diagram.check_diagram(self.make(self.base()), {"edges": ["x->y"]})
        rows = [x for x in r.rows if x["id"] == "diagram.required_edges"]
        self.assertEqual(rows[0]["status"], "FAIL")
    def test_07_remote(self):
        svg = '<svg viewBox="0 0 10 10"><title>x</title>' \
              '<image href="https://x/a.png"/></svg>'
        self.assertEqual(self.row(svg, "external"), "FAIL")
    def test_08_tiny(self):
        svg = '<svg viewBox="0 0 10 10"><title>x</title>' \
              '<text font-size="4">x</text></svg>'
        self.assertEqual(self.row(svg, "font_size"), "FAIL")
    def test_09_translate(self):
        svg = ('<svg viewBox="0 0 20 20"><title>x</title>'
               '<g transform="translate(1,2)"><rect data-node="a" width="5" height="5"/></g></svg>')
        r=diagram.check_diagram(self.make(svg))
        rows = [x for x in r.rows if x["id"] == "diagram.node_overlap"]
        self.assertEqual(rows[0]["status"], "PASS")
    def test_10_other_transform(self):
        svg = ('<svg viewBox="0 0 20 20"><title>x</title>'
               '<g transform="scale(2)"><rect data-node="a" width="5" height="5"/></g></svg>')
        self.assertEqual(self.row(svg, "node_overlap"), "INFO")
    def test_11_accessible(self): self.assertEqual(self.row('<svg viewBox="0 0 10 10"></svg>',"accessible"),"FAIL")
    def test_12_parse(self): self.assertEqual(self.row('<svg>',"parse"),"FAIL")
    def test_13_edges(self):
        svg = ('<svg viewBox="0 0 10 10"><title>x</title>'
               '<line data-edge="a->b" x1="1" y1="1" x2="2" y2="2"/></svg>')
        self.assertEqual(self.row(svg, "arrows"), "WARN")
    def test_14_group_node_bbox(self):
        svg = ('<svg viewBox="0 0 40 20"><title>x</title>'
               '<g data-node="a" transform="translate(5,0)"><rect x="0" y="0" '
               'width="10" height="10"/><text x="2" y="5">A</text></g></svg>')
        r=diagram.check_diagram(self.make(svg), {"nodes": ["a"]})
        rows = [x for x in r.rows if x["id"] == "diagram.required_nodes"]
        self.assertEqual(rows[0]["status"], "PASS")
    def test_15_all_edges_need_arrows(self):
        svg = ('<svg viewBox="0 0 40 20"><title>x</title>'
               '<line data-edge="a->b" x1="1" y1="1" x2="5" y2="5" marker-end="x"/>'
               '<line data-edge="b->c" x1="5" y1="5" x2="9" y2="9"/></svg>')
        self.assertEqual(self.row(svg, "arrows"), "WARN")
    def test_16_undirected_edge_allowed(self):
        svg='<svg viewBox="0 0 40 20"><title>x</title><line data-edge="a-b" data-undirected="true" x1="1" y1="1" x2="5" y2="5"/></svg>'
        self.assertEqual(self.row(svg, "arrows"), "PASS")
    def test_17_transform_row(self):
        svg='<svg viewBox="0 0 40 20"><title>x</title><g transform="scale(2)"><rect data-node="a" width="5" height="5"/></g></svg>'
        self.assertEqual(self.row(svg, "transforms"), "WARN")
    def test_18_diagonal_edge_through_node(self):
        svg = ('<svg viewBox="0 0 100 100"><title>x</title>'
               '<rect data-node="mid" x="40" y="40" width="20" height="20"/>'
               '<line data-edge="a->b" x1="0" y1="0" x2="100" y2="100" marker-end="x"/></svg>')
        self.assertEqual(self.row(svg, "edge_through_node"), "WARN")

if __name__ == "__main__": unittest.main()
