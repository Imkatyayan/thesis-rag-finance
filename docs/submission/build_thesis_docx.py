"""Generate an editable Word (.docx) version of the MSc Final Thesis Report.

Reads the generated HTML sources (`docs/submission/html/01_front.html` and `01_body.html`)
built by `build_thesis_pdf.py` so prose, tables, figures, TOC/LOT/LOF entries, citations,
and metadata stay strictly synchronized with `01_Final_Thesis_Draft.pdf`.

Enforces official LJMU/upGrad formatting rules in OOXML:
- A4 portrait (2.5 cm top/bottom, 3.0 cm left, 2.0 cm right, 1.25 cm footer)
- Times New Roman 12 pt, 1.5 line spacing, justified body text with 1.27 cm first-line indent
- Separate Word sections for Cover/Front Matter (lower-roman ii..x, title page unnumbered)
  and Body/References/Appendices (decimal 1, 2, ... restarted at Chapter 1)
"""

import base64
import io
import os
import re
import zipfile
from typing import Dict, List, Optional, Tuple
from lxml import etree, html as lhtml
from PIL import Image


BASE_DIR = "/Users/prakharkatyayan/Desktop/thesis-rag-finance/docs/submission"
HTML_DIR = os.path.join(BASE_DIR, "html")
OUT_DOCX = os.path.join(BASE_DIR, "01_Final_Thesis_Draft.docx")

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

W = f"{{{W_NS}}}"
R = f"{{{R_NS}}}"

# Printable width = A4 (11906) - Left 3cm (1701) - Right 2cm (1134) = 9071 twips (~16.0 cm)
PRINT_WIDTH_TWIPS = 9071
EMU_PER_CM = 360000


def w_el(tag: str, attrib: Optional[Dict[str, str]] = None, ns: str = W_NS) -> etree._Element:
    return etree.Element(f"{{{ns}}}{tag}", attrib=attrib or {})


def w_sub(parent: etree._Element, tag: str, attrib: Optional[Dict[str, str]] = None, ns: str = W_NS) -> etree._Element:
    return etree.SubElement(parent, f"{{{ns}}}{tag}", attrib=attrib or {})


def _set_run_font(rPr: etree._Element, font_name: str = "Times New Roman") -> None:
    w_sub(rPr, "rFonts", {
        f"{W}ascii": font_name,
        f"{W}hAnsi": font_name,
        f"{W}cs": font_name,
        f"{W}eastAsia": font_name,
    })


class DocxLinkRegistry:
    def __init__(self, start_id: int = 200) -> None:
        self._next_id = start_id
        self.links: List[Tuple[str, str]] = []
        self._by_url: Dict[str, str] = {}

    def register(self, url: str) -> str:
        if url in self._by_url:
            return self._by_url[url]
        rid = f"rId{self._next_id}"
        self._next_id += 1
        self._by_url[url] = rid
        self.links.append((rid, url))
        return rid


def append_run(
    p: etree._Element,
    text: str,
    bold: bool = False,
    italic: bool = False,
    font_name: str = "Times New Roman",
    sz_half: int = 24,
    vert_align: Optional[str] = None,
    color: str = "000000",
    underline: bool = False,
) -> None:
    if not text:
        return
    r = w_sub(p, "r")
    rPr = w_sub(r, "rPr")
    _set_run_font(rPr, font_name=font_name)
    if bold:
        w_sub(rPr, "b")
    if italic:
        w_sub(rPr, "i")
    w_sub(rPr, "color", {f"{W}val": color})
    w_sub(rPr, "sz", {f"{W}val": str(sz_half)})
    w_sub(rPr, "szCs", {f"{W}val": str(sz_half)})
    if underline:
        w_sub(rPr, "u", {f"{W}val": "single"})
    if vert_align:
        w_sub(rPr, "vertAlign", {f"{W}val": vert_align})
    parts = text.split("\n")
    for idx, seg in enumerate(parts):
        if seg:
            t = w_sub(r, "t", {"{http://www.w3.org/XML/1998/namespace}space": "preserve"})
            t.text = seg
        if idx < len(parts) - 1:
            w_sub(r, "br")


def emit_inline_nodes(
    p: etree._Element,
    el: etree._Element,
    bold: bool = False,
    italic: bool = False,
    font_name: str = "Times New Roman",
    sz_half: int = 24,
    vert_align: Optional[str] = None,
    norm_ws: bool = True,
    color: str = "000000",
    underline: bool = False,
    links: Optional[DocxLinkRegistry] = None,
) -> None:
    def clean(txt: Optional[str]) -> str:
        if not txt:
            return ""
        return re.sub(r"\s+", " ", txt) if norm_ws else txt

    if el.text:
        append_run(
            p,
            clean(el.text),
            bold=bold,
            italic=italic,
            font_name=font_name,
            sz_half=sz_half,
            vert_align=vert_align,
            color=color,
            underline=underline,
        )

    for child in el:
        tag = child.tag.lower() if isinstance(child.tag, str) else ""
        if tag == "br":
            r = w_sub(p, "r")
            w_sub(r, "br")
        elif tag == "a" and child.get("href") and links is not None:
            rid = links.register(child.get("href"))
            hl = w_sub(p, "hyperlink", {f"{R}id": rid, f"{W}history": "1"})
            emit_inline_nodes(
                hl,
                child,
                bold=bold,
                italic=italic,
                font_name=font_name,
                sz_half=sz_half,
                vert_align=vert_align,
                norm_ws=norm_ws,
                color="0563C1",
                underline=True,
                links=None,
            )
        else:
            st = child.get("style", "").replace(" ", "").lower()
            nb = False if "font-weight:normal" in st else (bold or tag in ("strong", "b"))
            ni = italic or tag in ("em", "i")
            nf = "Courier New" if tag == "code" else font_name
            nsz = 24 if "font-size:12pt" in st else (max(18, sz_half - 3) if tag == "code" else sz_half)
            nv = "superscript" if tag == "sup" else ("subscript" if tag == "sub" else vert_align)
            emit_inline_nodes(
                p,
                child,
                bold=nb,
                italic=ni,
                font_name=nf,
                sz_half=nsz,
                vert_align=nv,
                norm_ws=norm_ws,
                color=color,
                underline=underline,
                links=links,
            )
        if child.tail:
            append_run(
                p,
                clean(child.tail),
                bold=bold,
                italic=italic,
                font_name=font_name,
                sz_half=sz_half,
                vert_align=vert_align,
                color=color,
                underline=underline,
            )


def make_p(
    style_id: Optional[str] = None,
    jc: Optional[str] = None,
    first_line: Optional[int] = None,
    left_ind: Optional[int] = None,
    hanging: Optional[int] = None,
    before: Optional[int] = None,
    after: Optional[int] = None,
    line: int = 360,
    keep_next: bool = False,
    keep_lines: bool = False,
    page_break_before: bool = False,
    num_id: Optional[int] = None,
    borders: Optional[List[Tuple[str, Dict[str, str]]]] = None,
    tabs_spec: Optional[List[Dict[str, str]]] = None,
) -> etree._Element:
    p = w_el("p")
    pPr = w_sub(p, "pPr")
    if style_id:
        w_sub(pPr, "pStyle", {f"{W}val": style_id})
    if keep_next:
        w_sub(pPr, "keepNext")
    if keep_lines:
        w_sub(pPr, "keepLines")
    if page_break_before:
        w_sub(pPr, "pageBreakBefore")
    if num_id is not None:
        numPr = w_sub(pPr, "numPr")
        w_sub(numPr, "ilvl", {f"{W}val": "0"})
        w_sub(numPr, "numId", {f"{W}val": str(num_id)})
    if borders:
        pBdr = w_sub(pPr, "pBdr")
        for bside, batts in borders:
            w_sub(pBdr, bside, batts)
    if tabs_spec:
        tabs = w_sub(pPr, "tabs")
        for tatts in tabs_spec:
            w_sub(tabs, "tab", tatts)
    if before is not None or after is not None or line is not None:
        attrs = {}
        if before is not None:
            attrs[f"{W}before"] = str(before)
        if after is not None:
            attrs[f"{W}after"] = str(after)
        if line is not None:
            attrs[f"{W}line"] = str(line)
            attrs[f"{W}lineRule"] = "auto"
        w_sub(pPr, "spacing", attrs)
    if left_ind is not None or first_line is not None or hanging is not None:
        attrs = {}
        if left_ind is not None:
            attrs[f"{W}left"] = str(left_ind)
        if first_line is not None:
            attrs[f"{W}firstLine"] = str(first_line)
        if hanging is not None:
            attrs[f"{W}hanging"] = str(hanging)
        w_sub(pPr, "ind", attrs)
    if jc:
        w_sub(pPr, "jc", {f"{W}val": jc})
    return p


def build_picture_run(r_id: str, width_emu: int, height_emu: int, doc_pr_id: int, name: str) -> etree._Element:
    r = w_el("r")
    drawing = w_sub(r, "drawing")
    inline = etree.SubElement(
        drawing,
        f"{{{WP_NS}}}inline",
        {"distT": "0", "distB": "0", "distL": "0", "distR": "0"},
    )
    etree.SubElement(inline, f"{{{WP_NS}}}extent", {"cx": str(width_emu), "cy": str(height_emu)})
    etree.SubElement(inline, f"{{{WP_NS}}}effectExtent", {"l": "0", "t": "0", "r": "0", "b": "0"})
    etree.SubElement(inline, f"{{{WP_NS}}}docPr", {"id": str(doc_pr_id), "name": name})
    cNv = etree.SubElement(inline, f"{{{WP_NS}}}cNvGraphicFramePr")
    etree.SubElement(cNv, f"{{{A_NS}}}graphicFrameLocks", {"noChangeAspect": "1"})
    graphic = etree.SubElement(inline, f"{{{A_NS}}}graphic")
    gData = etree.SubElement(graphic, f"{{{A_NS}}}graphicData", {"uri": PIC_NS})
    pic = etree.SubElement(gData, f"{{{PIC_NS}}}pic")
    nvPic = etree.SubElement(pic, f"{{{PIC_NS}}}nvPicPr")
    etree.SubElement(nvPic, f"{{{PIC_NS}}}cNvPr", {"id": str(doc_pr_id), "name": name})
    etree.SubElement(nvPic, f"{{{PIC_NS}}}cNvPicPr")
    blipFill = etree.SubElement(pic, f"{{{PIC_NS}}}blipFill")
    etree.SubElement(blipFill, f"{{{A_NS}}}blip", {f"{{{R_NS}}}embed": r_id})
    stretch = etree.SubElement(blipFill, f"{{{A_NS}}}stretch")
    etree.SubElement(stretch, f"{{{A_NS}}}fillRect")
    spPr = etree.SubElement(pic, f"{{{PIC_NS}}}spPr")
    xfrm = etree.SubElement(spPr, f"{{{A_NS}}}xfrm")
    etree.SubElement(xfrm, f"{{{A_NS}}}off", {"x": "0", "y": "0"})
    etree.SubElement(xfrm, f"{{{A_NS}}}ext", {"cx": str(width_emu), "cy": str(height_emu)})
    prstGeom = etree.SubElement(spPr, f"{{{A_NS}}}prstGeom", {"prst": "rect"})
    etree.SubElement(prstGeom, f"{{{A_NS}}}avLst")
    return r


def build_table_element(tbl_html: etree._Element, links: Optional[DocxLinkRegistry] = None) -> List[etree._Element]:
    out: List[etree._Element] = []
    cap = tbl_html.find("caption")
    if cap is not None:
        p_cap = make_p(jc="left", first_line=0, before=180, after=80, line=280, keep_next=True)
        emit_inline_nodes(p_cap, cap, bold=True, sz_half=22, links=links)
        out.append(p_cap)

    rows_data: List[Tuple[bool, List[etree._Element]]] = []
    thead = tbl_html.find("thead")
    if thead is not None:
        for tr in thead.findall("tr"):
            rows_data.append((True, [c for c in tr if isinstance(c.tag, str) and c.tag.lower() in ("th", "td")]))
    for tb in tbl_html.findall("tbody"):
        for tr in tb.findall("tr"):
            rows_data.append((False, [c for c in tr if isinstance(c.tag, str) and c.tag.lower() in ("th", "td")]))

    if not rows_data:
        return out

    # Expand grid slots to support colspan & rowspan accurately in OOXML
    grid: Dict[Tuple[int, int], Tuple[Optional[etree._Element], int, str]] = {}
    max_cols = 0
    for r_idx, (_is_hdr, cells) in enumerate(rows_data):
        c_idx = 0
        for cell in cells:
            while (r_idx, c_idx) in grid:
                c_idx += 1
            cs = int(cell.get("colspan", "1"))
            rs = int(cell.get("rowspan", "1"))
            grid[(r_idx, c_idx)] = (cell, cs, "restart" if rs > 1 else "")
            for rr in range(rs):
                for cc in range(cs):
                    if rr == 0 and cc == 0:
                        continue
                    if cc == 0:
                        grid[(r_idx + rr, c_idx + cc)] = (None, cs, "continue")
                    else:
                        grid[(r_idx + rr, c_idx + cc)] = (None, 0, "span")
            c_idx += cs
            if c_idx > max_cols:
                max_cols = c_idx

    col_w = PRINT_WIDTH_TWIPS // max(max_cols, 1)

    tbl = w_el("tbl")
    tblPr = w_sub(tbl, "tblPr")
    w_sub(tblPr, "tblW", {f"{W}w": str(PRINT_WIDTH_TWIPS), f"{W}type": "dxa"})
    borders = w_sub(tblPr, "tblBorders")
    w_sub(borders, "top", {f"{W}val": "single", f"{W}sz": "12", f"{W}space": "0", f"{W}color": "000000"})
    w_sub(borders, "bottom", {f"{W}val": "single", f"{W}sz": "12", f"{W}space": "0", f"{W}color": "000000"})
    w_sub(borders, "insideH", {f"{W}val": "single", f"{W}sz": "6", f"{W}space": "0", f"{W}color": "000000"})
    w_sub(borders, "left", {f"{W}val": "none"})
    w_sub(borders, "right", {f"{W}val": "none"})
    w_sub(borders, "insideV", {f"{W}val": "none"})
    cellMar = w_sub(tblPr, "tblCellMar")
    for side, val in (("top", "60"), ("bottom", "60"), ("left", "90"), ("right", "90")):
        w_sub(cellMar, side, {f"{W}w": val, f"{W}type": "dxa"})

    tblGrid = w_sub(tbl, "tblGrid")
    for _ in range(max_cols):
        w_sub(tblGrid, "gridCol", {f"{W}w": str(col_w)})

    n_rows = len(rows_data)
    for r_idx in range(n_rows):
        is_hdr = rows_data[r_idx][0]
        tr = w_sub(tbl, "tr")
        trPr = w_sub(tr, "trPr")
        w_sub(trPr, "cantSplit")
        if is_hdr:
            w_sub(trPr, "tblHeader")
        c_idx = 0
        while c_idx < max_cols:
            cell_obj, cs, vmerge = grid.get((r_idx, c_idx), (None, 1, ""))
            if vmerge == "span":
                c_idx += 1
                continue
            tc = w_sub(tr, "tc")
            tcPr = w_sub(tc, "tcPr")
            w_sub(tcPr, "tcW", {f"{W}w": str(col_w * max(cs, 1)), f"{W}type": "dxa"})
            if cs > 1:
                w_sub(tcPr, "gridSpan", {f"{W}val": str(cs)})
            if vmerge:
                w_sub(tcPr, "vMerge", {f"{W}val": vmerge} if vmerge == "restart" else {})
            if is_hdr or r_idx == n_rows - 1:
                tcB = w_sub(tcPr, "tcBorders")
                if is_hdr:
                    w_sub(tcB, "top", {f"{W}val": "single", f"{W}sz": "12", f"{W}space": "0", f"{W}color": "000000"})
                    w_sub(tcB, "bottom", {f"{W}val": "single", f"{W}sz": "12", f"{W}space": "0", f"{W}color": "000000"})
                if r_idx == n_rows - 1:
                    w_sub(tcB, "bottom", {f"{W}val": "single", f"{W}sz": "12", f"{W}space": "0", f"{W}color": "000000"})
            if cell_obj is not None:
                cls = cell_obj.get("class", "")
                jc_val = "right" if "num" in cls else "left"
                is_th = cell_obj.tag.lower() == "th"
                p_cell = make_p(jc=jc_val, first_line=0, before=20, after=20, line=270)
                emit_inline_nodes(p_cell, cell_obj, bold=is_th, sz_half=20, norm_ws=True, links=links)
                tc.append(p_cell)
            else:
                tc.append(make_p(jc="left", first_line=0, before=0, after=0, line=240))
            c_idx += max(cs, 1)

    out.append(tbl)
    p_sp = make_p(before=0, after=120, line=240)
    out.append(p_sp)
    return out


class DocxMediaRegistry:
    def __init__(self) -> None:
        self.images: List[Tuple[str, bytes, int, int]] = []  # (filename, data, w_emu, h_emu)
        self.next_rid_idx = 3  # rId1=styles, rId2=numbering, rId3=footer1, rId4=footer2 -> start at 5
        self.next_rid_idx = 5

    def add_b64_png(self, b64_uri: str, max_w_cm: float = 15.6, max_h_cm: float = 8.8) -> Tuple[str, int, int, int, str]:
        _, b64_data = b64_uri.split(",", 1)
        raw = base64.b64decode(b64_data)
        with Image.open(io.BytesIO(raw)) as im:
            px_w, px_h = im.size
        ratio = px_w / max(px_h, 1)
        w_cm = max_w_cm
        h_cm = w_cm / ratio
        if h_cm > max_h_cm:
            h_cm = max_h_cm
            w_cm = h_cm * ratio
        idx = len(self.images) + 1
        fname = f"media/figure_{idx}.png"
        rid = f"rId{self.next_rid_idx}"
        self.next_rid_idx += 1
        w_emu = int(round(w_cm * EMU_PER_CM))
        h_emu = int(round(h_cm * EMU_PER_CM))
        self.images.append((fname, raw, w_emu, h_emu))
        return rid, w_emu, h_emu, idx, fname


def append_toc_row(body_el: etree._Element, row_el: etree._Element) -> None:
    cls = row_el.get("class", "")
    spans = row_el.findall("span")
    if len(spans) < 2:
        return
    title_span = spans[0]
    pg_span = spans[-1]
    left_ind = 0
    if "toc-l1" in cls:
        left_ind = 360
    elif "toc-l2" in cls:
        left_ind = 720
    elif "toc-l3" in cls:
        left_ind = 1080
    is_bold = "toc-ch" in cls
    before = 100 if is_bold else 20

    p = make_p(
        jc="left",
        left_ind=left_ind,
        first_line=0,
        before=before,
        after=40,
        line=320,
        tabs_spec=[{f"{W}val": "right", f"{W}leader": "dot", f"{W}pos": str(PRINT_WIDTH_TWIPS)}],
    )
    emit_inline_nodes(p, title_span, bold=is_bold, sz_half=24)
    r_tab = w_sub(p, "r")
    rPr = w_sub(r_tab, "rPr")
    _set_run_font(rPr)
    w_sub(rPr, "sz", {f"{W}val": "24"})
    w_sub(rPr, "szCs", {f"{W}val": "24"})
    w_sub(r_tab, "tab")
    emit_inline_nodes(p, pg_span, bold=is_bold, sz_half=24)
    body_el.append(p)


def build_docx_from_html() -> None:
    front_path = os.path.join(HTML_DIR, "01_front.html")
    body_path = os.path.join(HTML_DIR, "01_body.html")
    if not os.path.exists(front_path) or not os.path.exists(body_path):
        import build_thesis_pdf
        build_thesis_pdf.main()

    front_doc = lhtml.fromstring(open(front_path, encoding="utf-8").read())
    body_doc = lhtml.fromstring(open(body_path, encoding="utf-8").read())

    nsmap = {
        "w": W_NS,
        "r": R_NS,
        "wp": WP_NS,
        "a": A_NS,
        "pic": PIC_NS,
    }
    doc_root = etree.Element(f"{W}document", nsmap=nsmap)
    doc_body = w_sub(doc_root, "body")
    media = DocxMediaRegistry()
    links = DocxLinkRegistry(start_id=200)

    # ---------- FRONT MATTER (Section 1: lower-roman ii..x, cover unnumbered) ----------
    cover = front_doc.xpath('//section[@class="cover-page"]')[0]
    c_title = cover.xpath('.//div[@class="cover-title"]')[0]
    c_stud = cover.xpath('.//div[@class="cover-student"]')[0]
    c_rep = cover.xpath('.//div[@class="cover-report"]')[0]
    c_date = cover.xpath('.//div[@class="cover-date"]')[0]

    # Top breathing space matching 7 lines per Thesis Formatting template
    p_title = make_p(jc="center", first_line=0, before=1800, after=960, line=360)
    emit_inline_nodes(p_title, c_title, bold=True, sz_half=32)
    doc_body.append(p_title)

    p_stud = make_p(jc="center", first_line=0, before=720, after=960, line=360)
    emit_inline_nodes(p_stud, c_stud, bold=True, sz_half=26)
    doc_body.append(p_stud)

    p_rep = make_p(jc="center", first_line=0, before=720, after=1600, line=360)
    emit_inline_nodes(p_rep, c_rep, bold=True, sz_half=26)
    doc_body.append(p_rep)

    p_dt = make_p(jc="center", first_line=0, before=1000, after=240, line=360)
    emit_inline_nodes(p_dt, c_date, bold=True, sz_half=24)
    doc_body.append(p_dt)

    for sec in front_doc.xpath('//section[@class="front-section"]'):
        first_block = True
        for child in sec:
            tag = child.tag.lower() if isinstance(child.tag, str) else ""
            cls = child.get("class", "")
            if tag == "div" and "front-heading" in cls:
                p = make_p(
                    style_id="Heading1",
                    jc="center",
                    first_line=0,
                    before=0,
                    after=360,
                    line=360,
                    keep_next=True,
                    page_break_before=first_block,
                )
                first_block = False
                emit_inline_nodes(p, child, bold=True, sz_half=24)
                doc_body.append(p)
            elif tag == "p":
                p = make_p(jc="both", first_line=720, before=0, after=180, line=360)
                emit_inline_nodes(p, child, sz_half=24)
                doc_body.append(p)
            elif tag == "div" and "toc-row" in cls:
                append_toc_row(doc_body, child)
            elif tag == "div" and "abbr-row" in cls:
                spans = child.findall("span")
                p = make_p(
                    jc="left",
                    first_line=0,
                    before=0,
                    after=20,
                    line=320,
                    tabs_spec=[{f"{W}val": "left", f"{W}pos": "2040"}],
                )
                emit_inline_nodes(p, spans[0], bold=True, sz_half=24)
                r_tab = w_sub(p, "r")
                rPr = w_sub(r_tab, "rPr")
                _set_run_font(rPr)
                w_sub(rPr, "sz", {f"{W}val": "24"})
                w_sub(rPr, "szCs", {f"{W}val": "24"})
                w_sub(r_tab, "tab")
                if len(spans) > 1:
                    emit_inline_nodes(p, spans[1], bold=False, sz_half=24)
                doc_body.append(p)

    # Section break 1 -> 2 attached to a small trailing paragraph in Front Matter
    p_sec1 = make_p(before=0, after=0, line=240)
    pPr_s1 = p_sec1.find(f"{W}pPr")
    sect1 = w_sub(pPr_s1, "sectPr")
    w_sub(sect1, "footerReference", {f"{W}type": "default", f"{R}id": "rId3"})
    w_sub(sect1, "pgSz", {f"{W}w": "11906", f"{W}h": "16838"})
    w_sub(sect1, "pgMar", {
        f"{W}top": "1418", f"{W}right": "1134", f"{W}bottom": "1418",
        f"{W}left": "1701", f"{W}header": "709", f"{W}footer": "709", f"{W}gutter": "0",
    })
    w_sub(sect1, "pgNumType", {f"{W}fmt": "lowerRoman", f"{W}start": "1"})
    w_sub(sect1, "titlePg")
    doc_body.append(p_sec1)

    # ---------- MAIN BODY + REFERENCES + APPENDICES (Section 2: Arabic 1, 2, ...) ----------
    body_sections = body_doc.xpath('//body/section')
    for s_idx, sec in enumerate(body_sections):
        is_first_ch = (s_idx == 0)
        pending_page_break = not is_first_ch
        for child in sec:
            tag = child.tag.lower() if isinstance(child.tag, str) else ""
            cls = child.get("class", "")
            if tag == "div" and "ch-num" in cls:
                p = make_p(
                    style_id="Heading1",
                    jc="center",
                    first_line=0,
                    before=0,
                    after=360,
                    line=360,
                    keep_next=True,
                    page_break_before=pending_page_break,
                )
                pending_page_break = False
                emit_inline_nodes(p, child, bold=True, sz_half=24)
                doc_body.append(p)
            elif tag == "div" and "ch-title" in cls:
                p = make_p(
                    style_id="Heading1",
                    jc="center",
                    first_line=0,
                    before=0,
                    after=360,
                    line=360,
                    keep_next=True,
                )
                emit_inline_nodes(p, child, bold=True, sz_half=24)
                doc_body.append(p)
            elif tag == "div" and "front-heading" in cls:
                p = make_p(
                    style_id="Heading1",
                    jc="center",
                    first_line=0,
                    before=0,
                    after=360,
                    line=360,
                    keep_next=True,
                    page_break_before=pending_page_break,
                )
                pending_page_break = False
                emit_inline_nodes(p, child, bold=True, sz_half=24)
                doc_body.append(p)
            elif tag == "div" and "h-lvl1" in cls:
                p = make_p(
                    style_id="Heading2",
                    jc="left",
                    first_line=0,
                    before=320,
                    after=220,
                    line=360,
                    keep_next=True,
                )
                emit_inline_nodes(p, child, bold=True, sz_half=24)
                doc_body.append(p)
            elif tag == "div" and "h-lvl2" in cls:
                p = make_p(
                    style_id="Heading3",
                    jc="left",
                    first_line=0,
                    before=280,
                    after=180,
                    line=360,
                    keep_next=True,
                )
                emit_inline_nodes(p, child, bold=True, sz_half=24)
                doc_body.append(p)
            elif tag == "div" and "h-lvl3" in cls:
                p = make_p(
                    style_id="Heading4",
                    jc="left",
                    left_ind=1077,  # 1.90 cm
                    first_line=0,
                    before=240,
                    after=160,
                    line=360,
                    keep_next=True,
                )
                emit_inline_nodes(p, child, bold=True, sz_half=24)
                doc_body.append(p)
            elif tag == "div" and "ref-subhead" in cls:
                p = make_p(jc="left", first_line=0, before=280, after=140, line=360, keep_next=True)
                emit_inline_nodes(p, child, bold=True, sz_half=24, links=links)
                doc_body.append(p)
            elif tag == "p":
                if "ref-item" in cls or "dataset-item" in cls:
                    p = make_p(jc="left", left_ind=720, hanging=720, before=0, after=180, line=360)
                elif "no-indent" in cls:
                    p = make_p(jc="both", first_line=0, before=120, after=140, line=360)
                else:
                    p = make_p(jc="both", first_line=720, before=0, after=180, line=360)
                emit_inline_nodes(p, child, sz_half=24, links=links)
                doc_body.append(p)
            elif tag in ("ul", "ol"):
                num_id = 1 if tag == "ul" else 2
                for li in child.findall("li"):
                    p = make_p(
                        jc="both",
                        left_ind=720,
                        hanging=360,
                        before=0,
                        after=120,
                        line=360,
                        num_id=num_id,
                    )
                    emit_inline_nodes(p, li, sz_half=24, links=links)
                    doc_body.append(p)
            elif tag == "div" and "eq-block" in cls:
                p = make_p(
                    jc="center",
                    first_line=0,
                    before=200,
                    after=200,
                    line=340,
                    keep_lines=True,
                    borders=[
                        ("top", {f"{W}val": "single", f"{W}sz": "6", f"{W}space": "6", f"{W}color": "000000"}),
                        ("bottom", {f"{W}val": "single", f"{W}sz": "6", f"{W}space": "6", f"{W}color": "000000"}),
                    ],
                )
                emit_inline_nodes(p, child, sz_half=23, links=links)
                doc_body.append(p)
            elif tag == "div" and "verbatim-quote" in cls:
                p = make_p(
                    jc="both",
                    left_ind=720,
                    first_line=0,
                    before=120,
                    after=140,
                    line=330,
                    keep_lines=True,
                    borders=[
                        ("left", {f"{W}val": "single", f"{W}sz": "12", f"{W}space": "8", f"{W}color": "000000"}),
                    ],
                )
                emit_inline_nodes(p, child, sz_half=22, links=links)
                doc_body.append(p)
            elif tag == "table":
                for el_out in build_table_element(child, links=links):
                    doc_body.append(el_out)
            elif tag == "div" and "fig-wrap" in cls:
                img = child.find("img")
                cap = child.find("div")
                if img is not None and img.get("src", "").startswith("data:image/png;base64,"):
                    rid, w_emu, h_emu, idx, fname = media.add_b64_png(img.get("src"))
                    p_img = make_p(jc="center", first_line=0, before=180, after=80, line=240, keep_next=True)
                    p_img.append(build_picture_run(rid, w_emu, h_emu, idx, f"Figure_{idx}"))
                    doc_body.append(p_img)
                if cap is not None:
                    p_cap = make_p(jc="left", first_line=0, before=60, after=220, line=280)
                    emit_inline_nodes(p_cap, cap, sz_half=22, links=links)
                    doc_body.append(p_cap)

    # Final Section Properties (Section 2: Arabic 1, 2, ... centered at 1.25 cm bottom)
    sect2 = w_sub(doc_body, "sectPr")
    w_sub(sect2, "footerReference", {f"{W}type": "default", f"{R}id": "rId4"})
    w_sub(sect2, "pgSz", {f"{W}w": "11906", f"{W}h": "16838"})
    w_sub(sect2, "pgMar", {
        f"{W}top": "1418", f"{W}right": "1134", f"{W}bottom": "1418",
        f"{W}left": "1701", f"{W}header": "709", f"{W}footer": "709", f"{W}gutter": "0",
    })
    w_sub(sect2, "pgNumType", {f"{W}fmt": "decimal", f"{W}start": "1"})

    # ---------- Supporting OOXML parts ----------
    def make_footer_xml() -> bytes:
        ftr = w_el("ftr", ns=W_NS)
        p = make_p(jc="center", before=0, after=0, line=240)
        fld = w_sub(p, "fldSimple", {f"{W}instr": "PAGE"})
        r = w_sub(fld, "r")
        rPr = w_sub(r, "rPr")
        _set_run_font(rPr)
        w_sub(rPr, "color", {f"{W}val": "000000"})
        w_sub(rPr, "sz", {f"{W}val": "24"})
        w_sub(rPr, "szCs", {f"{W}val": "24"})
        w_sub(r, "t").text = "1"
        ftr.append(p)
        return etree.tostring(ftr, xml_declaration=True, encoding="UTF-8", standalone=True)

    def make_styles_xml() -> bytes:
        styles = w_el("styles", ns=W_NS)
        docDefaults = w_sub(styles, "docDefaults")
        rPrDef = w_sub(docDefaults, "rPrDefault")
        rPr_d = w_sub(rPrDef, "rPr")
        _set_run_font(rPr_d)
        w_sub(rPr_d, "color", {f"{W}val": "000000"})
        w_sub(rPr_d, "sz", {f"{W}val": "24"})
        w_sub(rPr_d, "szCs", {f"{W}val": "24"})
        pPrDef = w_sub(docDefaults, "pPrDefault")
        w_sub(w_sub(pPrDef, "pPr"), "spacing", {f"{W}after": "120", f"{W}line": "360", f"{W}lineRule": "auto"})

        st_norm = w_sub(styles, "style", {f"{W}type": "paragraph", f"{W}default": "1", f"{W}styleId": "Normal"})
        w_sub(st_norm, "name", {f"{W}val": "Normal"})
        w_sub(st_norm, "qFormat")

        for sid, name, lvl in (
            ("Heading1", "heading 1", "0"),
            ("Heading2", "heading 2", "1"),
            ("Heading3", "heading 3", "2"),
            ("Heading4", "heading 4", "3"),
        ):
            st = w_sub(styles, "style", {f"{W}type": "paragraph", f"{W}styleId": sid})
            w_sub(st, "name", {f"{W}val": name})
            w_sub(st, "basedOn", {f"{W}val": "Normal"})
            w_sub(st, "qFormat")
            pPr_s = w_sub(st, "pPr")
            w_sub(pPr_s, "outlineLvl", {f"{W}val": lvl})
            rPr_s = w_sub(st, "rPr")
            _set_run_font(rPr_s)
            w_sub(rPr_s, "b")
            w_sub(rPr_s, "color", {f"{W}val": "000000"})
            w_sub(rPr_s, "sz", {f"{W}val": "24"})
            w_sub(rPr_s, "szCs", {f"{W}val": "24"})

        return etree.tostring(styles, xml_declaration=True, encoding="UTF-8", standalone=True)

    def make_numbering_xml() -> bytes:
        num = w_el("numbering", ns=W_NS)
        # Abstract 0 = bullet, Abstract 1 = decimal
        for abs_id, fmt, txt, font in (
            ("0", "bullet", "\u2022", "Symbol"),
            ("1", "decimal", "%1.", "Times New Roman"),
        ):
            ab = w_sub(num, "abstractNum", {f"{W}abstractNumId": abs_id})
            w_sub(ab, "multiLevelType", {f"{W}val": "singleLevel"})
            lvl = w_sub(ab, "lvl", {f"{W}ilvl": "0"})
            w_sub(lvl, "start", {f"{W}val": "1"})
            w_sub(lvl, "numFmt", {f"{W}val": fmt})
            w_sub(lvl, "lvlText", {f"{W}val": txt})
            w_sub(lvl, "lvlJc", {f"{W}val": "left"})
            pPr_l = w_sub(lvl, "pPr")
            w_sub(pPr_l, "ind", {f"{W}left": "720", f"{W}hanging": "360"})
            rPr_l = w_sub(lvl, "rPr")
            _set_run_font(rPr_l, font_name=font)
            w_sub(rPr_l, "sz", {f"{W}val": "24"})
            w_sub(rPr_l, "szCs", {f"{W}val": "24"})

        for nid, aid in (("1", "0"), ("2", "1")):
            n_el = w_sub(num, "num", {f"{W}numId": nid})
            w_sub(n_el, "abstractNumId", {f"{W}val": aid})
        return etree.tostring(num, xml_declaration=True, encoding="UTF-8", standalone=True)

    def make_settings_xml() -> bytes:
        st = w_el("settings", ns=W_NS)
        w_sub(st, "defaultTabStop", {f"{W}val": "720"})
        w_sub(st, "compat")
        return etree.tostring(st, xml_declaration=True, encoding="UTF-8", standalone=True)

    def make_doc_rels() -> bytes:
        rels = etree.Element(f"{{{REL_NS}}}Relationships")
        base_rels = [
            ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles", "styles.xml"),
            ("rId2", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering", "numbering.xml"),
            ("rId3", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer", "footer1.xml"),
            ("rId4", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer", "footer2.xml"),
            ("rId100", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings", "settings.xml"),
        ]
        for rid, rtype, tgt in base_rels:
            etree.SubElement(rels, f"{{{REL_NS}}}Relationship", {"Id": rid, "Type": rtype, "Target": tgt})
        img_type = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
        for idx, (fname, _raw, _w, _h) in enumerate(media.images):
            rid = f"rId{5 + idx}"
            etree.SubElement(rels, f"{{{REL_NS}}}Relationship", {"Id": rid, "Type": img_type, "Target": fname})
        link_type = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink"
        for rid, url in links.links:
            etree.SubElement(
                rels,
                f"{{{REL_NS}}}Relationship",
                {"Id": rid, "Type": link_type, "Target": url, "TargetMode": "External"},
            )
        return etree.tostring(rels, xml_declaration=True, encoding="UTF-8", standalone=True)

    def make_pkg_rels() -> bytes:
        rels = etree.Element(f"{{{REL_NS}}}Relationships")
        etree.SubElement(
            rels,
            f"{{{REL_NS}}}Relationship",
            {
                "Id": "rId1",
                "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument",
                "Target": "word/document.xml",
            },
        )
        return etree.tostring(rels, xml_declaration=True, encoding="UTF-8", standalone=True)

    def make_content_types() -> bytes:
        types = etree.Element(f"{{{CT_NS}}}Types")
        defaults = [
            ("rels", "application/vnd.openxmlformats-package.relationships+xml"),
            ("xml", "application/xml"),
            ("png", "image/png"),
        ]
        for ext, ctype in defaults:
            etree.SubElement(types, f"{{{CT_NS}}}Default", {"Extension": ext, "ContentType": ctype})
        overrides = [
            ("/word/document.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"),
            ("/word/styles.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"),
            ("/word/numbering.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"),
            ("/word/settings.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"),
            ("/word/footer1.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"),
            ("/word/footer2.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"),
        ]
        for part, ctype in overrides:
            etree.SubElement(types, f"{{{CT_NS}}}Override", {"PartName": part, "ContentType": ctype})
        return etree.tostring(types, xml_declaration=True, encoding="UTF-8", standalone=True)

    with zipfile.ZipFile(OUT_DOCX, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", make_content_types())
        zf.writestr("_rels/.rels", make_pkg_rels())
        zf.writestr("word/document.xml", etree.tostring(doc_root, xml_declaration=True, encoding="UTF-8", standalone=True))
        zf.writestr("word/styles.xml", make_styles_xml())
        zf.writestr("word/numbering.xml", make_numbering_xml())
        zf.writestr("word/settings.xml", make_settings_xml())
        zf.writestr("word/footer1.xml", make_footer_xml())
        zf.writestr("word/footer2.xml", make_footer_xml())
        zf.writestr("word/_rels/document.xml.rels", make_doc_rels())
        for fname, raw, _w, _h in media.images:
            zf.writestr(f"word/{fname}", raw)

    print("FINAL DOCX:", OUT_DOCX, os.path.getsize(OUT_DOCX), "bytes | embedded figures:", len(media.images))


if __name__ == "__main__":
    build_docx_from_html()
