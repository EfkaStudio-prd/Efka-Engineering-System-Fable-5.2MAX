from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

out = Path('.')
items = [
    ("Plat akrilik", 3, "lembar", 1250000),
    ("Jasa potong CNC", 5, "jam", 950000),
    ("Ukir huruf", 2, "unit", 1100000),
    ("Finishing", 4, "unit", 325000),
    ("Bracket aluminium", 6, "unit", 475000),
    ("Desain CAD", 1, "paket", 1500000),
    ("Packing", 2, "paket", 325000),
]

# Workbook
wb = Workbook()
ws = wb.active
ws.title = "Penawaran"
headers = ["No", "Deskripsi", "Qty", "Satuan", "Harga Satuan", "Jumlah"]
ws.append(headers)
for i, (desc, qty, unit, price) in enumerate(items, start=1):
    row = i + 1
    ws.cell(row, 1, i)
    ws.cell(row, 2, desc)
    ws.cell(row, 3, qty)
    ws.cell(row, 4, unit)
    ws.cell(row, 5, price)
    ws.cell(row, 6, f"=C{row}*E{row}")

# Summary sheet with all derived values as formulas
summary = wb.create_sheet("Ringkasan")
labels = ["Subtotal", "Diskon", "DPP", "PPN 11%", "Total", "DP 50%", "Sisa"]
formulas = [
    "=SUM(Penawaran!F2:F8)",
    "=IF(B1>10000000,B1*5%,0)",
    "=B1-B2",
    "=B3*11%",
    "=B3+B4",
    "=B5*50%",
    "=B5-B6",
]
for idx, (label, formula) in enumerate(zip(labels, formulas), start=1):
    summary.cell(idx, 1, label)
    summary.cell(idx, 2, formula)

# Styling
navy = "1F4E78"
light_blue = "D9EAF7"
white = "FFFFFF"
thin_gray = Side(style="thin", color="B7C9D6")
for sheet in (ws, summary):
    sheet.freeze_panes = "A2"
    sheet.sheet_view.showGridLines = False
for cell in ws[1]:
    cell.font = Font(bold=True, color=white)
    cell.fill = PatternFill("solid", fgColor=navy)
    cell.alignment = Alignment(horizontal="center", vertical="center")
    cell.border = Border(bottom=thin_gray)
for row in ws.iter_rows(min_row=2, max_row=8, min_col=1, max_col=6):
    for cell in row:
        cell.border = Border(bottom=thin_gray)
        cell.alignment = Alignment(vertical="center")
for cell in summary["A"]:
    cell.font = Font(bold=True)
    cell.fill = PatternFill("solid", fgColor=light_blue)
    cell.border = Border(bottom=thin_gray)
for cell in summary["B"]:
    cell.border = Border(bottom=thin_gray)
for cell in ws["A"] + ws["C"]:
    cell.alignment = Alignment(horizontal="center")
for cell in ws["E"] + ws["F"] + summary["B"]:
    cell.number_format = '"Rp "#,##0'
    cell.alignment = Alignment(horizontal="right")
for col, width in {"A": 8, "B": 25, "C": 10, "D": 14, "E": 18, "F": 18}.items():
    ws.column_dimensions[col].width = width
summary.column_dimensions["A"].width = 18
summary.column_dimensions["B"].width = 20
ws.row_dimensions[1].height = 24
ws.auto_filter.ref = "A1:F8"
summary.freeze_panes = "A1"
# Make LibreOffice recalculate formulas on open.
wb.calculation.fullCalcOnLoad = True
wb.calculation.forceFullCalc = True
wb.calculation.calcMode = "auto"
wb.save(out / "quote.xlsx")

# Word letter

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)

def set_cell_margins(cell, top=80, start=100, bottom=80, end=100):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in('w:tcMar')
    if tcMar is None:
        tcMar = OxmlElement('w:tcMar')
        tcPr.append(tcMar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn(f'w:{m}'))
        if node is None:
            node = OxmlElement(f'w:{m}')
            tcMar.append(node)
        node.set(qn('w:w'), str(v))
        node.set(qn('w:type'), 'dxa')

def set_repeat_table_header(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement('w:tblHeader')
    tblHeader.set(qn('w:val'), 'true')
    trPr.append(tblHeader)

def rupiah(n):
    return f"Rp {n:,}".replace(',', '.')

def set_cell_text(cell, text, bold=False, color=None, size=9, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    if align is not None:
        p.alignment = align
    r = p.add_run(str(text))
    r.bold = bold
    r.font.size = Pt(size)
    r.font.name = "Aptos"
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margins(cell)


doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.55)
sec.bottom_margin = Inches(0.55)
sec.left_margin = Inches(0.65)
sec.right_margin = Inches(0.65)
styles = doc.styles
styles['Normal'].font.name = 'Aptos'
styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), 'Aptos')
styles['Normal'].font.size = Pt(9.5)
styles['Title'].font.name = 'Aptos Display'
styles['Title'].font.size = Pt(20)
styles['Title'].font.bold = True
styles['Title'].font.color.rgb = RGBColor.from_string(navy)

p = doc.add_paragraph(style='Title')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run('SURAT PENAWARAN')
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('Bengkel Rupa CNC')
r.bold = True
r.font.size = Pt(11)
r.font.color.rgb = RGBColor.from_string(navy)

meta = doc.add_table(rows=4, cols=2)
meta.alignment = WD_TABLE_ALIGNMENT.LEFT
meta.autofit = False
meta.columns[0].width = Inches(1.4)
meta.columns[1].width = Inches(5.9)
metadata = [
    ("Nomor", "BR-CNC/012/2026"),
    ("Tanggal", "6 Desember 2026"),
    ("Pelanggan", "CV Cipta Karya Nusantara"),
    ("Alamat", "Jalan Melati 18, Bandung, Jawa Barat"),
]
for row, (label, value) in zip(meta.rows, metadata):
    set_cell_text(row.cells[0], label, bold=True, color=navy, size=9)
    set_cell_text(row.cells[1], value, size=9)
    row.cells[0].width = Inches(1.4)
    row.cells[1].width = Inches(5.9)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(7)
p.paragraph_format.space_after = Pt(5)
p.add_run('Dengan hormat,').bold = True
p = doc.add_paragraph('Berikut penawaran untuk pekerjaan dan material sesuai pesanan Anda:')
p.paragraph_format.space_after = Pt(5)

# Items table
tbl = doc.add_table(rows=1, cols=6)
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl.autofit = False
widths = [0.35, 2.5, 0.45, 0.75, 1.2, 1.3]
for idx, (cell, h, width) in enumerate(zip(tbl.rows[0].cells, headers, widths)):
    cell.width = Inches(width)
    set_cell_text(cell, h, bold=True, color=white, size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_cell_shading(cell, navy)
set_repeat_table_header(tbl.rows[0])
for i, (desc, qty, unit, price) in enumerate(items, start=1):
    row = tbl.add_row()
    vals = [i, desc, qty, unit, rupiah(price), rupiah(qty * price)]
    for j, (cell, val) in enumerate(zip(row.cells, vals)):
        cell.width = Inches(widths[j])
        align = WD_ALIGN_PARAGRAPH.CENTER if j in (0, 2, 3) else (WD_ALIGN_PARAGRAPH.RIGHT if j in (4, 5) else WD_ALIGN_PARAGRAPH.LEFT)
        set_cell_text(cell, val, size=8.5, align=align)
        if i % 2 == 0:
            set_cell_shading(cell, 'F4F8FB')

# financial summary
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(7)
p.paragraph_format.space_after = Pt(3)
p.add_run('Ringkasan biaya').bold = True
sumtbl = doc.add_table(rows=7, cols=2)
sumtbl.alignment = WD_TABLE_ALIGNMENT.RIGHT
sumtbl.autofit = False
sum_labels = [
    ('Subtotal', rupiah(17000000)),
    ('Diskon 5%', rupiah(850000)),
    ('DPP', rupiah(16150000)),
    ('PPN 11%', rupiah(1776500)),
    ('Total', rupiah(17926500)),
    ('Uang muka 50%', rupiah(8963250)),
    ('Sisa pembayaran', rupiah(8963250)),
]
for i, (row, (label, val)) in enumerate(zip(sumtbl.rows, sum_labels)):
    row.cells[0].width = Inches(5.2)
    row.cells[1].width = Inches(1.8)
    set_cell_text(row.cells[0], label, bold=(label in ('Total', 'Uang muka 50%', 'Sisa pembayaran')), size=9, align=WD_ALIGN_PARAGRAPH.RIGHT)
    set_cell_text(row.cells[1], val, bold=(label in ('Total', 'Uang muka 50%', 'Sisa pembayaran')), size=9, align=WD_ALIGN_PARAGRAPH.RIGHT)
    if label == 'Total':
        set_cell_shading(row.cells[0], light_blue)
        set_cell_shading(row.cells[1], light_blue)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(7)
p.paragraph_format.space_after = Pt(2)
p.add_run('Ketentuan').bold = True
for text in [
    'Waktu pengerjaan: 12 hari kerja.',
    'Masa berlaku penawaran: 14 hari.',
    'Uang muka sebesar 50% dibayarkan sesuai nilai pada ringkasan biaya.',
]:
    p = doc.add_paragraph(style=None)
    p.style = doc.styles['Normal']
    p.paragraph_format.left_indent = Inches(0.2)
    p.paragraph_format.space_after = Pt(1)
    p.add_run('• ' + text)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(7)
p.paragraph_format.space_after = Pt(0)
p.add_run('Hormat kami,').bold = True
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(15)
p.paragraph_format.space_after = Pt(0)
p.add_run('Bengkel Rupa CNC').bold = True

doc.core_properties.title = 'Surat Penawaran Bengkel Rupa CNC'
doc.core_properties.subject = 'Penawaran BR-CNC/012/2026'
doc.core_properties.author = 'Bengkel Rupa CNC'
doc.save(out / 'quote.docx')
print('created quote.xlsx and quote.docx')
