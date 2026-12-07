from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.text import MSO_AUTO_SIZE

OUT = '/home/user/work/arena/A/c2-deck/deck.pptx'
prs = Presentation()
prs.slide_width = Inches(13.333333)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[5]

# Palette and typography
INK = RGBColor(20, 45, 38)
FOREST = RGBColor(18, 60, 52)
FOREST_2 = RGBColor(29, 91, 77)
CREAM = RGBColor(247, 244, 238)
WHITE = RGBColor(255, 253, 249)
ORANGE = RGBColor(220, 104, 62)
PEACH = RGBColor(240, 210, 191)
MINT = RGBColor(205, 224, 214)
MUTED = RGBColor(69, 94, 84)
LINE = RGBColor(183, 202, 192)
FONT = 'Aptos'


def set_bg(slide, color=CREAM):
    fill = slide.background.fill
    fill.solid(); fill.fore_color.rgb = color


def add_box(slide, x, y, w, h, fill, line=None, radius=True):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                   Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid(); shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line if line else fill
    shape.line.width = Pt(1)
    if radius:
        shape.adjustments[0] = 0.12
    return shape


def add_text(slide, text, x, y, w, h, size=20, color=INK, bold=False, font=FONT,
             align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, margin=0, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear(); tf.word_wrap = True
    tf.margin_left = Inches(margin); tf.margin_right = Inches(margin)
    tf.margin_top = Inches(margin); tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]; p.alignment = align
    run = p.add_run(); run.text = text
    run.font.name = font; run.font.size = Pt(size); run.font.bold = bold; run.font.italic = italic
    run.font.color.rgb = color
    return box


def add_rich_text(slide, runs, x, y, w, h, size=20, color=INK, align=PP_ALIGN.LEFT,
                  valign=MSO_ANCHOR.TOP, margin=0, spacing=1.1):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]; p.alignment = align; p.line_spacing = spacing
    for txt, opts in runs:
        run = p.add_run(); run.text = txt
        run.font.name = opts.get('font', FONT); run.font.size = Pt(opts.get('size', size))
        run.font.bold = opts.get('bold', False); run.font.italic = opts.get('italic', False)
        run.font.color.rgb = opts.get('color', color)
    return box


def set_title_placeholder(slide, text, x, y, w, h, size, color):
    ph = slide.shapes.title
    ph.left = Inches(x); ph.top = Inches(y); ph.width = Inches(w); ph.height = Inches(h)
    tf = ph.text_frame; tf.clear(); tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    run = p.add_run(); run.text = text
    run.font.name = FONT; run.font.size = Pt(size); run.font.bold = True; run.font.color.rgb = color
    return ph

def title(slide, kicker, heading, number):
    add_text(slide, kicker.upper(), .72, .48, 4.3, .3, size=18, color=ORANGE, bold=True)
    set_title_placeholder(slide, heading, .72, .88, 11.4, .78, 30, INK)
    add_text(slide, f'{number:02d}  /  07', 11.55, .5, 1.05, .28, size=18, color=MUTED, bold=True, align=PP_ALIGN.RIGHT)
    # quiet divider
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.72), Inches(1.78), Inches(11.9), Inches(.015))
    line.fill.solid(); line.fill.fore_color.rgb = LINE; line.line.fill.background()


def footer(slide, text='Bengkel Rupa CNC  ·  Tinjauan kuartal ketiga 2026'):
    add_text(slide, text, .72, 7.08, 8.5, .22, size=18, color=MUTED)


def notes(slide, text):
    tf = slide.notes_slide.notes_text_frame
    tf.text = text


def metric(slide, x, label, value, accent=FOREST_2):
    add_box(slide, x, 2.35, 2.75, 2.0, WHITE, LINE)
    add_text(slide, label.upper(), x+.22, 2.62, 2.3, .3, size=18, color=MUTED, bold=True)
    add_text(slide, value, x+.22, 3.05, 2.35, .62, size=27, color=accent, bold=True)

# Slide 1: title
s = prs.slides.add_slide(blank); set_bg(s, FOREST)
# subtle blocks
add_box(s, 9.72, -.35, 4.5, 8.2, FOREST_2, FOREST_2, False)
add_box(s, 10.35, 1.3, 2.7, 4.9, PEACH, PEACH)
add_text(s, 'BENGKEL RUPA CNC', .78, .72, 5.2, .35, size=18, color=PEACH, bold=True)
set_title_placeholder(s, 'Tinjauan Kuartal\nBengkel Rupa CNC', .78, 1.55, 8.6, 1.85, 38, WHITE)
add_text(s, 'Kuartal ketiga 2026', .82, 4.02, 4.5, .42, size=22, color=MINT, bold=True)
add_text(s, 'Ringkas untuk keputusan operasional kuartal berikutnya.', .82, 5.1, 6.9, .55, size=22, color=WHITE)
add_text(s, '01  /  07', 11.35, 6.72, 1.2, .3, size=18, color=FOREST, bold=True, align=PP_ALIGN.RIGHT)
notes(s, 'Pembuka ini menempatkan laporan kuartal ketiga 2026 sebagai bahan keputusan operasional utama, bukan proyeksi penjualan.')

# Slide 2: summary
s = prs.slides.add_slide(blank); set_bg(s)
title(s, 'Ringkasan', 'Kinerja kuartal memberi ruang untuk memperkuat konsistensi', 2)
metric(s, .72, 'Pendapatan kuartal', 'Rp 185.400.000')
metric(s, 3.72, 'Pekerjaan selesai', '47')
metric(s, 6.72, 'Lead time rata-rata', '8 hari kerja')
metric(s, 9.72, 'Pengiriman tepat waktu', '92%')
add_text(s, 'Kapasitas dasar cukup memenuhi jadwal ketika bahan baku dan mesin tersedia sesuai rencana.', .82, 5.05, 11.25, .65, size=22, color=INK)
add_text(s, 'Koordinasi lebih awal tetap penting untuk desain dengan variasi tinggi.', .82, 5.86, 11.25, .48, size=20, color=MUTED)
footer(s)
notes(s, 'Empat indikator ini memberi gambaran singkat tentang skala kerja, ketepatan waktu, pendapatan, dan ruang koordinasi yang masih perlu diperkuat.')

# Slide 3: results
s = prs.slides.add_slide(blank); set_bg(s)
title(s, 'Hasil', 'Kualitas pemotongan lebih stabil setelah proses inspeksi diperbarui', 3)
add_box(s, .72, 2.35, 4.25, 3.65, FOREST, FOREST)
add_text(s, 'PERUBAHAN KUALITAS', .98, 2.72, 3.6, .3, size=18, color=PEACH, bold=True)
add_text(s, '6.8%  →  3.1%', .98, 3.38, 3.7, .62, size=30, color=WHITE, bold=True)
add_text(s, 'Scrap rate turun setelah lembar pemeriksaan alat dan urutan inspeksi baru diterapkan.', .98, 4.42, 3.45, 1.05, size=20, color=WHITE)
add_text(s, 'Temuan utama', 5.62, 2.42, 3.5, .38, size=22, color=ORANGE, bold=True)
add_text(s, '• Pemeriksaan titik nol menemukan kesalahan penjepitan lebih cepat.\n\n• Penurunan paling terlihat pada pekerjaan akrilik tipis dan bracket aluminium.\n\n• Pengukuran mingguan tetap diperlukan.', 5.62, 2.98, 6.25, 2.85, size=20, color=INK)
footer(s)
notes(s, 'Perubahan proses sudah menunjukkan hasil nyata, namun laporan menegaskan bahwa pengukuran mingguan masih diperlukan untuk menjaga kualitas.')

# Slide 4: delays
s = prs.slides.add_slide(blank); set_bg(s)
title(s, 'Keterlambatan', 'Tiga hambatan operasional paling sering memindahkan jadwal', 4)
causes = [
    ('01', 'Bahan baku terlambat', 'Kedatangan bahan yang tidak lengkap memaksa operator memindahkan jadwal.'),
    ('02', 'Setup mesin terlalu lama', 'Pergantian material tanpa daftar persiapan menambah waktu tunggu.'),
    ('03', 'Revisi gambar di antrean', 'Pemeriksaan ulang dan program potong baru dapat diperlukan.'),
]
for i, (n, head, body) in enumerate(causes):
    x = .72 + i*4.1
    add_box(s, x, 2.42, 3.72, 3.2, WHITE, LINE)
    add_text(s, n, x+.25, 2.75, .7, .32, size=20, color=ORANGE, bold=True)
    add_text(s, head, x+.25, 3.35, 3.1, .52, size=22, color=INK, bold=True)
    add_text(s, body, x+.25, 4.2, 3.1, .95, size=20, color=MUTED)
footer(s)
notes(s, 'Ketiga penyebab saling memperkuat pada minggu padat: material tertunda, setup panjang, dan revisi gambar setelah antrean produksi.')

# Slide 5: table
s = prs.slides.add_slide(blank); set_bg(s)
title(s, 'Scrap rate', 'Scrap rate turun setelah inspeksi baru diterapkan', 5)
add_text(s, 'PERBANDINGAN PROSES', .82, 2.2, 3.4, .32, size=18, color=ORANGE, bold=True)
table_shape = s.shapes.add_table(3, 2, Inches(.82), Inches(2.7), Inches(6.45), Inches(2.15))
table = table_shape.table
table.columns[0].width = Inches(4.2); table.columns[1].width = Inches(2.25)
rows = [('Tahap proses', 'Scrap rate'), ('Sebelum perubahan proses', '6.8%'), ('Setelah inspeksi baru', '3.1%')]
for r, row in enumerate(rows):
    for c, val in enumerate(row):
        cell = table.cell(r,c); cell.text = val
        cell.fill.solid(); cell.fill.fore_color.rgb = FOREST if r == 0 else (WHITE if r == 1 else PEACH)
        cell.margin_left = Inches(.18); cell.margin_right = Inches(.18); cell.margin_top = Inches(.1); cell.margin_bottom = Inches(.1)
        for p in cell.text_frame.paragraphs:
            p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
            for run in p.runs:
                run.font.name = FONT; run.font.size = Pt(20); run.font.bold = r == 0 or c == 1; run.font.color.rgb = WHITE if r == 0 else INK
add_box(s, 8.0, 2.7, 4.35, 2.15, FOREST, FOREST)
add_text(s, 'Penurunan paling terlihat', 8.35, 3.05, 3.55, .35, size=20, color=PEACH, bold=True)
add_text(s, 'pada pekerjaan\nakrilik tipis dan\nbracket aluminium.', 8.35, 3.62, 3.45, 1.0, size=25, color=WHITE, bold=True)
add_text(s, 'Pemeriksaan titik nol membantu menemukan kesalahan penjepitan lebih cepat.', .82, 5.52, 11.2, .45, size=20, color=MUTED)
footer(s)
notes(s, 'Tabel ini memperlihatkan perubahan scrap rate secara langsung: proses baru menurunkan angka dari 6.8% menjadi 3.1%.')

# Slide 6: recommendations
s = prs.slides.add_slide(blank); set_bg(s)
title(s, 'Rekomendasi', 'Tiga rekomendasi menargetkan titik hambatan utama', 6)
recs = [
    ('01', 'Daftar minimum bahan', 'Tinjau pesanan pemasok setiap Senin.', 'Rp 4.500.000'),
    ('02', 'Perawatan dan preset alat', 'Jadwalkan sebelum pergantian material.', 'Rp 3.200.000'),
    ('03', 'Batas waktu persetujuan gambar', 'Sediakan pelatihan pemeriksaan awal untuk pelanggan berulang.', 'Rp 2.750.000'),
]
for i, (n, head, body, cost) in enumerate(recs):
    y = 2.2 + i*1.36
    add_box(s, .72, y, 11.9, 1.08, WHITE, LINE)
    add_text(s, n, .98, y+.28, .55, .3, size=20, color=ORANGE, bold=True)
    add_text(s, head, 1.7, y+.2, 4.1, .33, size=22, color=INK, bold=True)
    add_text(s, body, 1.7, y+.62, 6.5, .3, size=18, color=MUTED)
    add_text(s, cost, 9.52, y+.33, 2.65, .32, size=22, color=FOREST_2, bold=True, align=PP_ALIGN.RIGHT)
footer(s)
notes(s, 'Urutan rekomendasi mengikuti tiga sumber hambatan dan mencantumkan biaya awal agar manajemen dapat menetapkan prioritas.')

# Slide 7: next steps
s = prs.slides.add_slide(blank); set_bg(s, FOREST)
add_text(s, 'LANGKAH BERIKUTNYA', .78, .66, 4.6, .34, size=18, color=PEACH, bold=True)
set_title_placeholder(s, 'Tiga kebiasaan operasional\nmenjadi fokus kuartal berikutnya', .78, 1.18, 8.9, 1.35, 34, WHITE)
steps = ['Tunjuk satu penanggung jawab bahan.', 'Catat waktu setup setiap pekerjaan.', 'Simpan alasan setiap revisi gambar.']
for i, step in enumerate(steps):
    y = 3.05 + i*.78
    add_text(s, f'{i+1:02d}', .86, y, .45, .3, size=20, color=PEACH, bold=True)
    add_text(s, step, 1.58, y-.02, 6.9, .38, size=22, color=WHITE, bold=True)
add_box(s, 9.62, 2.1, 2.62, 2.98, PEACH, PEACH)
add_text(s, 'Tinjau setiap Jumat sore', 9.98, 2.56, 1.9, .65, size=24, color=FOREST, bold=True, align=PP_ALIGN.CENTER)
add_text(s, 'Ketepatan waktu\ndan scrap rate', 9.94, 3.65, 1.98, .62, size=20, color=FOREST, align=PP_ALIGN.CENTER)
add_text(s, 'Hasil uji dibahas pada rapat akhir bulan pertama.', .8, 5.86, 8.5, .4, size=20, color=MINT)
add_text(s, '07  /  07', 11.35, 6.72, 1.2, .3, size=18, color=PEACH, bold=True, align=PP_ALIGN.RIGHT)
notes(s, 'Pemilik bengkel perlu mengubah temuan menjadi rutinitas, lalu membandingkan hasil rapat akhir bulan pertama secara konsisten.')

# Remove any accidental empty placeholders from notes text and save.
prs.save(OUT)
print(OUT)
