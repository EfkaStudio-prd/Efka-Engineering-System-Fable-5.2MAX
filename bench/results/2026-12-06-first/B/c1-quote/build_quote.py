from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path

base = Path('/home/user/work/arena/B/c1-quote')
items = [
    ('Plat akrilik', 3, 'lembar', 1250000),
    ('Jasa potong CNC', 5, 'jam', 950000),
    ('Ukir huruf', 2, 'unit', 1100000),
    ('Finishing', 4, 'unit', 325000),
    ('Bracket aluminium', 6, 'unit', 475000),
    ('Desain CAD', 1, 'paket', 1500000),
    ('Packing', 2, 'paket', 325000),
]
# Workbook
wb = Workbook()
ws = wb.active
ws.title = 'Penawaran'
headers = ['No', 'Deskripsi', 'Qty', 'Satuan', 'Harga Satuan', 'Jumlah']
ws.append(headers)
for idx, (desc, qty, unit, price) in enumerate(items, start=1):
    row = idx + 1
    ws.cell(row, 1, idx)
    ws.cell(row, 2, desc)
    ws.cell(row, 3, qty)
    ws.cell(row, 4, unit)
    ws.cell(row, 5, price)
    ws.cell(row, 6, f'=C{row}*E{row}')

# Summary sheet and formulas
sm = wb.create_sheet('Ringkasan')
labels = ['Subtotal', 'Diskon', 'DPP', 'PPN 11%', 'Total', 'DP 50%', 'Sisa']
for r, label in enumerate(labels, start=1):
    sm.cell(r, 1, label)
formulas = [
    '=SUM(Penawaran!F2:F8)',
    '=IF(B1>10000000,B1*5%,0)',
    '=B1-B2',
    '=B3*11%',
    '=B3+B4',
    '=B5*50%',
    '=B5-B6',
]
for r, formula in enumerate(formulas, start=1):
    sm.cell(r, 2, formula)

# Formatting
blue = '1F4E78'
light = 'D9EAF7'
thin = Side(style='thin', color='B7C9D6')
for sheet in [ws, sm]:
    sheet.freeze_panes = 'A2'
    sheet.sheet_view.showGridLines = False
for cell in ws[1]:
    cell.font = Font(bold=True, color='FFFFFF')
    cell.fill = PatternFill('solid', fgColor=blue)
    cell.alignment = Alignment(horizontal='center', vertical='center')
    cell.border = Border(bottom=thin)
for row in ws.iter_rows(min_row=2, max_row=8, min_col=1, max_col=6):
    for c in row:
        c.border = Border(bottom=thin)
        c.alignment = Alignment(vertical='center')
for r in range(1, 8):
    sm.cell(r, 1).font = Font(bold=True)
    sm.cell(r, 1).fill = PatternFill('solid', fgColor=light)
    sm.cell(r, 1).border = Border(bottom=thin)
    sm.cell(r, 2).border = Border(bottom=thin)
for c in ['E', 'F']:
    for r in range(2, 9):
        ws[f'{c}{r}'].number_format = '#,##0'
for r in range(1, 8):
    sm[f'B{r}'].number_format = '#,##0'
for r in range(2, 9):
    ws[f'A{r}'].alignment = Alignment(horizontal='center')
    ws[f'C{r}'].alignment = Alignment(horizontal='center')
for col, width in {'A': 8, 'B': 25, 'C': 10, 'D': 12, 'E': 17, 'F': 17}.items():
    ws.column_dimensions[col].width = width
sm.column_dimensions['A'].width = 18
sm.column_dimensions['B'].width = 20
ws.row_dimensions[1].height = 24
wb.calculation.fullCalcOnLoad = True
wb.calculation.forceFullCalc = True
wb.calculation.calcMode = 'auto'
wb.save(base / 'quote.xlsx')

# Word quotation

def set_cell_shading(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)

def set_cell_text(cell, text, bold=False, align=None):
    cell.text = ''
    p = cell.paragraphs[0]
    if align is not None:
        p.alignment = align
    run = p.add_run(str(text))
    run.bold = bold
    run.font.size = Pt(8.5)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def rupiah(n):
    return 'Rp ' + f'{n:,}'.replace(',', '.')

doc = Document()
section = doc.sections[0]
section.top_margin = Inches(0.55)
section.bottom_margin = Inches(0.55)
section.left_margin = Inches(0.65)
section.right_margin = Inches(0.65)
styles = doc.styles
styles['Normal'].font.name = 'Arial'
styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), 'Arial')
styles['Normal'].font.size = Pt(9)

p = doc.add_paragraph(style='Heading 1')
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('SURAT PENAWARAN')
run.font.name = 'Arial'
run.font.size = Pt(16)
run.bold = True

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('Bengkel Rupa CNC')
r.bold = True
r.font.size = Pt(11)

meta = doc.add_table(rows=4, cols=2)
meta.alignment = WD_TABLE_ALIGNMENT.LEFT
meta.autofit = False
meta.columns[0].width = Inches(1.55)
meta.columns[1].width = Inches(5.8)
meta_data = [
    ('Nomor penawaran', 'BR-CNC/012/2026'),
    ('Tanggal', '6 Desember 2026'),
    ('Pelanggan', 'CV Cipta Karya Nusantara'),
    ('Alamat', 'Jalan Melati 18, Bandung, Jawa Barat'),
]
for i, (label, value) in enumerate(meta_data):
    set_cell_text(meta.cell(i, 0), label, bold=True)
    set_cell_text(meta.cell(i, 1), value)
    meta.cell(i, 0).width = Inches(1.55)
    meta.cell(i, 1).width = Inches(5.8)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(5)
p.paragraph_format.space_after = Pt(4)
p.add_run('Dengan hormat,').bold = False
p = doc.add_paragraph('Berikut kami sampaikan penawaran untuk kebutuhan CNC sesuai pesanan berikut:')
p.paragraph_format.space_after = Pt(4)

table = doc.add_table(rows=1, cols=6)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False
widths = [0.35, 2.2, 0.45, 0.7, 1.15, 1.25]
for i, w in enumerate(widths):
    table.columns[i].width = Inches(w)
for i, h in enumerate(headers):
    set_cell_text(table.cell(0, i), h, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    set_cell_shading(table.cell(0, i), blue)
    for run in table.cell(0, i).paragraphs[0].runs:
        run.font.color.rgb = __import__('docx').shared.RGBColor(255,255,255)
for idx, (desc, qty, unit, price) in enumerate(items, start=1):
    total = qty * price
    vals = [idx, desc, qty, unit, rupiah(price), rupiah(total)]
    row_cells = table.add_row().cells
    for i, val in enumerate(vals):
        align = WD_ALIGN_PARAGRAPH.CENTER if i in (0,2,3) else (WD_ALIGN_PARAGRAPH.RIGHT if i in (4,5) else WD_ALIGN_PARAGRAPH.LEFT)
        set_cell_text(row_cells[i], val, align=align)
        row_cells[i].width = Inches(widths[i])

subtotal = sum(q*p for _,q,_,p in items)
discount = int(subtotal * 0.05) if subtotal > 10000000 else 0
dpp = subtotal - discount
ppn = int(dpp * 0.11)
total = dpp + ppn
dp = int(total * 0.50)
sisa = total - dp

summary = doc.add_table(rows=7, cols=2)
summary.alignment = WD_TABLE_ALIGNMENT.RIGHT
summary.autofit = False
summary.columns[0].width = Inches(1.2)
summary.columns[1].width = Inches(1.5)
summary_data = [
    ('Subtotal', rupiah(subtotal)),
    ('Diskon', rupiah(discount)),
    ('DPP', rupiah(dpp)),
    ('PPN 11%', rupiah(ppn)),
    ('Total', rupiah(total)),
    ('DP 50%', rupiah(dp)),
    ('Sisa', rupiah(sisa)),
]
for i, (label, value) in enumerate(summary_data):
    set_cell_text(summary.cell(i, 0), label, bold=(label in ('Total','DP 50%','Sisa')), align=WD_ALIGN_PARAGRAPH.RIGHT)
    set_cell_text(summary.cell(i, 1), value, bold=(label in ('Total','DP 50%','Sisa')), align=WD_ALIGN_PARAGRAPH.RIGHT)
    summary.cell(i, 0).width = Inches(1.2)
    summary.cell(i, 1).width = Inches(1.5)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(5)
p.paragraph_format.space_after = Pt(2)
p.add_run('Ketentuan:').bold = True
for text in [
    'Uang muka sebesar 50% dari total penawaran.',
    'Waktu pengerjaan: 12 hari kerja.',
    'Masa berlaku penawaran: 14 hari.',
]:
    p = doc.add_paragraph(style=None)
    p.style = doc.styles['Normal']
    p.paragraph_format.left_indent = Inches(0.2)
    p.paragraph_format.space_after = Pt(0)
    p.add_run('• ' + text)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(5)
p.add_run('Demikian penawaran ini kami sampaikan. Terima kasih atas kepercayaan Anda.').font.size = Pt(9)
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(8)
p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
p.add_run('Hormat kami,\nBengkel Rupa CNC').bold = True

doc.save(base / 'quote.docx')
