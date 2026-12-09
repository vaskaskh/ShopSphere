from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "Sylfaen"
CODE_FONT = "Consolas"
BLACK = RGBColor(0, 0, 0)


def set_run_font(run, name=FONT, size=None, bold=None, italic=None):
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    if size is not None:
        run.font.size = Pt(size)
        rpr_sz = rpr.find(qn("w:szCs"))
        if rpr_sz is None:
            rpr_sz = OxmlElement("w:szCs")
            rpr.append(rpr_sz)
        rpr_sz.set(qn("w:val"), str(int(size * 2)))
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def style_fonts(style, name=FONT, size=12, bold=False, color=BLACK):
    style.font.name = name
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = False
    style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), name)
    szcs = rpr.find(qn("w:szCs"))
    if szcs is None:
        szcs = OxmlElement("w:szCs")
        rpr.append(szcs)
    szcs.set(qn("w:val"), str(size * 2))


def add_field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run._r.append(fld_begin)
    run2 = paragraph.add_run()
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = f" {instr} "
    run2._r.append(instr_el)
    run3 = paragraph.add_run()
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run3._r.append(sep)
    run4 = paragraph.add_run(placeholder)
    run5 = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run5._r.append(end)
    return [run, run2, run3, run4, run5]


def shade_paragraph(paragraph, fill="F2F2F2"):
    ppr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)
    bdr = OxmlElement("w:pBdr")
    for side in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "4")
        el.set(qn("w:color"), "BFBFBF")
        bdr.append(el)
    ppr.append(bdr)


def shade_cell(cell, fill="E7E6E6"):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def set_repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def keep_row_together(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trpr.append(el)


INLINE = re.compile(r"(\*\*.+?\*\*|`.+?`)")


class Coursework:
    def __init__(self, refs: dict[str, str]):
        self.doc = Document()
        self.refs = refs
        self.cited: list[str] = []
        self.chapter = 0
        self.fig_no = 0
        self.tab_no = 0
        self._setup()

    def _setup(self):
        sec = self.doc.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.left_margin, sec.right_margin = Cm(3.8), Cm(2.5)
        sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.5)
        sec.footer_distance = Cm(1.3)
        sec.header_distance = Cm(1.25)
        sec.different_first_page_header_footer = True

        footer_p = sec.footer.paragraphs[0]
        footer_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        footer_p.paragraph_format.space_before = Pt(0)
        footer_p.paragraph_format.space_after = Pt(0)
        for run in add_field(footer_p, "PAGE", "1"):
            set_run_font(run, size=11)
        sec.first_page_footer.paragraphs[0].text = ""

        styles = self.doc.styles
        normal = styles["Normal"]
        style_fonts(normal, size=12)
        pf = normal.paragraph_format
        pf.line_spacing = 1.5
        pf.space_before = Pt(0)
        pf.space_after = Pt(6)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.first_line_indent = Cm(1.0)
        pf.widow_control = True

        for name, before, after in (("Heading 1", 0, 18), ("Heading 2", 12, 6)):
            st = styles[name]
            style_fonts(st, size=14, bold=True)
            st.paragraph_format.space_before = Pt(before)
            st.paragraph_format.space_after = Pt(after)
            st.paragraph_format.line_spacing = 1.5
            st.paragraph_format.keep_with_next = True
            st.paragraph_format.first_line_indent = Cm(0)
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER if name == "Heading 1" else WD_ALIGN_PARAGRAPH.LEFT
            if name == "Heading 1":
                st.paragraph_format.page_break_before = True

        cap = styles["Caption"]
        style_fonts(cap, size=11, bold=False)
        cap.paragraph_format.line_spacing = 1.0
        cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.paragraph_format.space_before = Pt(4)
        cap.paragraph_format.space_after = Pt(10)

        lb = styles["List Bullet"]
        style_fonts(lb, size=12)
        lb.paragraph_format.line_spacing = 1.5
        lb.paragraph_format.space_after = Pt(2)
        lb.paragraph_format.first_line_indent = None
        lb.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        ln = styles["List Number"]
        style_fonts(ln, size=12)
        ln.paragraph_format.line_spacing = 1.5
        ln.paragraph_format.space_after = Pt(2)
        ln.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def cite(self, key: str) -> int:
        if key not in self.refs:
            raise KeyError(key)
        if key not in self.cited:
            self.cited.append(key)
        return self.cited.index(key) + 1

    def _expand_cites(self, text: str) -> str:
        def repl(m):
            keys = [k.strip() for k in m.group(1).split(",")]
            nums = [self.cite(k) for k in keys]
            return "[" + ", ".join(str(n) for n in nums) + "]"

        return re.sub(r"\{c:([^}]+)\}", repl, text)

    def _add_inline(self, paragraph, text, size=None):
        text = self._expand_cites(text)
        for part in INLINE.split(text):
            if not part:
                continue
            if part.startswith("**") and part.endswith("**"):
                set_run_font(paragraph.add_run(part[2:-2]), size=size, bold=True)
            elif part.startswith("`") and part.endswith("`"):
                set_run_font(paragraph.add_run(part[1:-1]), name=CODE_FONT, size=(size or 12) - 1.5)
            else:
                set_run_font(paragraph.add_run(part), size=size)

    def p(self, text, *, indent=True, align=None, size=None, space_after=None, keep_next=False):
        para = self.doc.add_paragraph()
        if not indent:
            para.paragraph_format.first_line_indent = Cm(0)
        if align is None and text.count("`") >= 8:
            align = WD_ALIGN_PARAGRAPH.LEFT
        if align is not None:
            para.alignment = align
        if space_after is not None:
            para.paragraph_format.space_after = Pt(space_after)
        if keep_next:
            para.paragraph_format.keep_with_next = True
        self._add_inline(para, text, size=size)
        return para

    def bullets(self, items, numbered=False):
        for item in items:
            para = self.doc.add_paragraph(style="List Number" if numbered else "List Bullet")
            self._add_inline(para, item)

    def h1(self, text, numbered=True):
        if numbered:
            self.chapter += 1
            self.fig_no = 0
            self.tab_no = 0
        para = self.doc.add_heading(level=1)
        set_run_font(para.add_run(text), size=14, bold=True)
        for r in para.runs:
            r.font.color.rgb = BLACK
        return para

    def h2(self, text):
        para = self.doc.add_heading(level=2)
        set_run_font(para.add_run(text), size=14, bold=True)
        for r in para.runs:
            r.font.color.rgb = BLACK
        return para

    def code(self, text, size=9):
        lines = text.strip("\n").split("\n")
        para = self.doc.add_paragraph()
        pf = para.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.left_indent = Cm(0.2)
        pf.right_indent = Cm(0.2)
        pf.line_spacing = 1.0
        pf.space_before = Pt(4)
        pf.space_after = Pt(10)
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.keep_together = len(lines) <= 14
        for i, line in enumerate(lines):
            run = para.add_run(line)
            set_run_font(run, name=CODE_FONT, size=size)
            if i < len(lines) - 1:
                run.add_break()
        shade_paragraph(para)
        return para

    def figure(self, path: Path, width_cm: float, caption: str, source: str | None = None):
        self.fig_no += 1
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.keep_with_next = True
        para.paragraph_format.space_before = Pt(6)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.line_spacing = 1.0
        para.add_run().add_picture(str(path), width=Cm(width_cm))
        number = f"{self.chapter}.{self.fig_no}"
        cap = self.doc.add_paragraph(style="Caption")
        text = f"ნახ. {number}. {caption}"
        if source:
            text += f" ({source})"
        self._add_inline(cap, text, size=11)
        return number

    def table(self, headers, rows, caption, widths_cm, font_size=10, header_fill="E7E6E6"):
        self.tab_no += 1
        number = f"{self.chapter}.{self.tab_no}"
        cap = self.doc.add_paragraph(style="Caption")
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.space_before = Pt(8)
        cap.paragraph_format.space_after = Pt(4)
        self._add_inline(cap, f"ცხრილი {number}. {caption}", size=11)

        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        for i, h in enumerate(headers):
            cell = table.rows[0].cells[i]
            shade_cell(cell, header_fill)
            self._cell_text(cell, h, font_size, bold=True, center=True)
        set_repeat_header(table.rows[0])
        for row in rows:
            cells = table.add_row().cells
            for i, value in enumerate(row):
                self._cell_text(cells[i], str(value), font_size)
        for row in table.rows:
            keep_row_together(row)
            for i, w in enumerate(widths_cm):
                row.cells[i].width = Cm(w)
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        spacer.paragraph_format.line_spacing = 1.0
        set_run_font(spacer.add_run(""), size=6)
        return number

    def _cell_text(self, cell, text, size, bold=False, center=False):
        cell.text = ""
        para = cell.paragraphs[0]
        pf = para.paragraph_format
        pf.first_line_indent = Cm(0)
        pf.line_spacing = 1.0
        pf.space_after = Pt(0)
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        if bold:
            set_run_font(para.add_run(text), size=size, bold=True)
        else:
            self._add_inline(para, text, size=size)

    def page_break(self):
        para = self.doc.add_paragraph()
        para.paragraph_format.first_line_indent = Cm(0)
        para.add_run().add_break(WD_BREAK.PAGE)

    def toc(self):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.page_break_before = True
        para.paragraph_format.space_after = Pt(18)
        set_run_font(para.add_run("სარჩევი"), size=14, bold=True)
        tp = self.doc.add_paragraph()
        tp.paragraph_format.first_line_indent = Cm(0)
        for run in add_field(tp, 'TOC \\o "1-2" \\h \\z \\u', "სარჩევი განახლდება Word-ში (F9)."):
            set_run_font(run, size=12)

    def references(self, title="გამოყენებული ლიტერატურა"):
        self.h1(title, numbered=False)
        unused = [k for k in self.refs if k not in self.cited]
        if unused:
            raise RuntimeError(f"ციტირების გარეშე წყაროები: {unused}")
        for i, key in enumerate(self.cited, 1):
            para = self.doc.add_paragraph()
            pf = para.paragraph_format
            pf.line_spacing = 1.0
            pf.first_line_indent = Cm(-0.9)
            pf.left_indent = Cm(0.9)
            pf.space_after = Pt(6)
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            set_run_font(para.add_run(f"[{i}]\t"), size=12)
            set_run_font(para.add_run(self.refs[key]), size=12)
            para.paragraph_format.tab_stops.add_tab_stop(Cm(0.9))

    def save(self, path):
        self.doc.save(str(path))
