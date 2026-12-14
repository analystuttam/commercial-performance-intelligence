import sys
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
NAVY = RGBColor(0x1F, 0x2A, 0x44); TEXT = RGBColor(0x19, 0x19, 0x19)
d = Document(sys.argv[1])
for sec in d.sections:
    sec.left_margin = sec.right_margin = Cm(2.2); sec.top_margin = sec.bottom_margin = Cm(2.0)
st = d.styles
def font(name, face, size, color=None, bold=None):
    if name not in [s.name for s in st]: return
    s = [x for x in st if x.name == name][0]; s.font.name = face; s.font.size = Pt(size)
    rpr = s.element.get_or_add_rPr(); rf = rpr.find(qn('w:rFonts'))
    if rf is None: rf = OxmlElement('w:rFonts'); rpr.append(rf)
    for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'): rf.set(qn(a), face)
    for a in ('w:asciiTheme', 'w:hAnsiTheme', 'w:cstheme', 'w:eastAsiaTheme'):
        if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
    if color is not None: s.font.color.rgb = color
    if bold is not None: s.font.bold = bold
for n in ["Normal", "Body Text", "First Paragraph", "Compact"]: font(n, "Calibri", 10.5, TEXT)
font("Title", "Cambria", 26, NAVY, True); font("Subtitle", "Calibri", 13, RGBColor(0x5F, 0x66, 0x70))
font("Author", "Calibri", 11, TEXT); font("Date", "Calibri", 11, TEXT)
font("Heading 1", "Cambria", 16, NAVY, True); font("Heading 2", "Cambria", 13, NAVY, True); font("Heading 3", "Calibri", 11, NAVY, True)
def border(cell_or_tbl_pr, tag):
    b = OxmlElement(tag)
    for e in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{e}"); el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "4"); el.set(qn("w:color"), "D5D9DF"); b.append(el)
    cell_or_tbl_pr.append(b)
for t in d.tables:
    tblPr = t._tbl.tblPr
    for old in tblPr.findall(qn("w:tblBorders")): tblPr.remove(old)
    border(tblPr, "w:tblBorders")
    w = OxmlElement("w:tblW"); w.set(qn("w:w"), "5000"); w.set(qn("w:type"), "pct")
    for old in tblPr.findall(qn("w:tblW")): tblPr.remove(old)
    tblPr.append(w)
    for i, row in enumerate(t.rows):
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                for r in p.runs:
                    r.font.size = Pt(9.5)
                    if i == 0: r.font.bold = True
            if i == 0:
                tcPr = c._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
                sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), "EEF1F5"); tcPr.append(sh)
d.save(sys.argv[2])
