from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_VERTICAL_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.text import MSO_AUTO_SIZE

OUT='/home/user/work/arena/B/c2-deck/deck.pptx'
prs=Presentation()
prs.slide_width=Inches(13.333)
prs.slide_height=Inches(7.5)
blank=prs.slide_layouts[6]
# palette
NAVY=RGBColor(18,38,54)
INK=RGBColor(29,48,60)
CREAM=RGBColor(250,247,239)
WHITE=RGBColor(255,255,255)
TEAL=RGBColor(22,112,108)
ORANGE=RGBColor(229,112,42)
MINT=RGBColor(224,241,235)
PALE=RGBColor(239,235,222)
MUTED=RGBColor(84,102,109)
LINE=RGBColor(194,210,207)


def fill_bg(slide, color=NAVY):
    bg=slide.background.fill
    bg.solid(); bg.fore_color.rgb=color

def shape(slide, kind, x,y,w,h, fill, line=None, radius=False):
    sh=slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb=fill
    sh.line.color.rgb = line if line else fill
    return sh

def text(slide, txt, x,y,w,h, size=20, color=WHITE, bold=False, align=PP_ALIGN.LEFT, font='Aptos', valign=MSO_ANCHOR.MIDDLE):
    tb=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=tb.text_frame; tf.clear(); tf.margin_left=Inches(.02); tf.margin_right=Inches(.02); tf.margin_top=Inches(.01); tf.margin_bottom=Inches(.01)
    tf.vertical_anchor=valign; tf.word_wrap=True
    p=tf.paragraphs[0]; p.alignment=align
    run=p.add_run(); run.text=txt; run.font.name=font; run.font.size=Pt(size); run.font.bold=bold; run.font.color.rgb=color
    return tb

def rich_text(slide, runs, x,y,w,h, size=20, color=WHITE, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.MIDDLE):
    tb=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)); tf=tb.text_frame; tf.clear(); tf.margin_left=Inches(.02); tf.margin_right=Inches(.02); tf.margin_top=Inches(.01); tf.margin_bottom=Inches(.01); tf.vertical_anchor=valign; tf.word_wrap=True
    p=tf.paragraphs[0]; p.alignment=align
    for item in runs:
        r=p.add_run(); r.text=item[0]; r.font.name='Aptos'; r.font.size=Pt(item[1] if len(item)>1 else size); r.font.bold=item[2] if len(item)>2 else False; r.font.color.rgb=item[3] if len(item)>3 else color
    return tb

def title(slide, label, kicker=None):
    if kicker: text(slide,kicker.upper(),.7,.48,11.7,.28,18,ORANGE,True)
    text(slide,label,.7,.78,11.8,.62,30,WHITE,True)

def footer(slide, n):
    text(slide,f'Bengkel Rupa CNC  /  Q3 2026',.7,7.09,5,.2,18,RGBColor(188,205,207),False)
    text(slide,f'{n:02d}  —  07',12.0,7.09,.6,.2,18,RGBColor(188,205,207),True,PP_ALIGN.RIGHT)

def notes(slide, words):
    tf=slide.notes_slide.notes_text_frame
    tf.text=words

def metric_card(slide, x, y, w, label, value, accent=ORANGE):
    sh=shape(slide,MSO_SHAPE.ROUNDED_RECTANGLE,x,y,w,1.25,WHITE,WHITE)
    text(slide,label,x+.22,y+.18,w-.44,.25,18,MUTED,True)
    text(slide,value,x+.22,y+.51,w-.44,.52,25,accent,True)

# 1 title
s=prs.slides.add_slide(blank); fill_bg(s)
shape(s,MSO_SHAPE.OVAL,10.5,-1.2,4.7,4.7,TEAL,TEAL)
shape(s,MSO_SHAPE.OVAL,11.45,.05,2.6,2.6,NAVY,NAVY)
text(s,'TINJAUAN KUARTAL',.75,.7,5,.35,18,ORANGE,True)
text(s,'Bengkel Rupa CNC',.75,1.38,9.7,1.0,40,WHITE,True)
text(s,'Kinerja, kualitas, dan prioritas operasional\nKuartal ketiga 2026',.78,2.63,7.5,1.0,24,RGBColor(220,232,230),False)
shape(s,MSO_SHAPE.RECTANGLE,.78,4.45,1.1,.08,ORANGE,ORANGE)
text(s,'Bahan diskusi pemilik bengkel',.78,5.0,6,.38,20,WHITE,True)
text(s,'Laporan internal  •  pesanan selesai selama periode pelaporan',.78,5.48,8,.35,18,RGBColor(188,205,207))
footer(s,1)
notes(s,'Pembukaan ini menempatkan laporan kuartal ketiga 2026 sebagai bahan diskusi pemilik bengkel tentang prioritas operasional.')

# 2 summary
s=prs.slides.add_slide(blank); fill_bg(s)
title(s,'Ringkasan kinerja','01  /  Ikhtisar')
text(s,'Kapasitas dasar cukup, dengan ruang perbaikan pada aliran material dan koordinasi desain.',.72,1.53,11.7,.55,21,RGBColor(220,232,230))
metric_card(s,.72,2.35,2.85,'Pendapatan','Rp 185.400.000',ORANGE)
metric_card(s,3.75,2.35,2.05,'Pekerjaan','47',TEAL)
metric_card(s,5.98,2.35,2.55,'Tepat waktu','92%',TEAL)
metric_card(s,8.74,2.35,3.85,'Rata-rata lead time','8 hari kerja',ORANGE)
shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,.72,4.25,11.87,1.25,MINT,MINT)
text(s,'Temuan utama',.98,4.48,2.1,.3,18,TEAL,True)
text(s,'Jadwal pelanggan terpenuhi ketika bahan baku dan mesin tersedia sesuai rencana.',.98,4.83,10.9,.4,21,INK,False)
footer(s,2)
notes(s,'Empat metrik ini merangkum skala kerja, pendapatan, ketepatan waktu, dan waktu penyelesaian rata-rata selama kuartal pelaporan.')

# 3 results
s=prs.slides.add_slide(blank); fill_bg(s)
title(s,'Hasil yang perlu dipertahankan','02  /  Hasil')
# left big stat
shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,.72,1.7,4.15,4.55,TEAL,TEAL)
text(s,'92%',.98,2.13,3.6,1.0,43,WHITE,True)
text(s,'pengiriman tepat waktu',.98,3.12,3.5,.45,22,WHITE,True)
text(s,'47 pekerjaan selesai\ndengan rata-rata 8 hari kerja',.98,4.22,3.6,.95,22,RGBColor(224,241,235),False)
# right points
shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,5.3,1.7,7.3,1.28,WHITE,WHITE)
text(s,'Kapasitas dasar',5.62,1.95,2.35,.3,19,ORANGE,True)
text(s,'Cukup untuk memenuhi jadwal pelanggan saat input tersedia sesuai rencana.',8.02,1.88,4.18,.54,20,INK)
shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,5.3,3.25,7.3,1.28,WHITE,WHITE)
text(s,'Koordinasi',5.62,3.5,2.35,.3,19,ORANGE,True)
text(s,'Variasi desain tinggi membutuhkan koordinasi lebih awal antara desain, operator, dan pemeriksa akhir.',8.02,3.38,4.18,.78,20,INK)
shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,5.3,4.8,7.3,1.28,PALE,PALE)
text(s,'Fokus kuartal berikutnya',5.62,5.05,2.35,.3,19,TEAL,True)
text(s,'Jaga ketepatan waktu sambil mengurangi hambatan setup dan revisi gambar.',8.02,4.98,4.18,.55,20,INK)
footer(s,3)
notes(s,'Hasil menunjukkan fondasi operasi sudah memadai, tetapi koordinasi lintas peran dan pemeriksaan awal perlu dimulai lebih awal.')

# 4 delays
s=prs.slides.add_slide(blank); fill_bg(s)
title(s,'Tiga sumber keterlambatan','03  /  Hambatan')
text(s,'Ketiga penyebab saling memperkuat pada minggu dengan pesanan padat.',.72,1.5,11.7,.4,21,RGBColor(220,232,230))
causes=[('01','Bahan baku','Bahan datang tidak lengkap dan memaksa operator memindahkan jadwal.'),('02','Setup mesin','Pergantian material tanpa daftar persiapan menambah waktu tunggu.'),('03','Revisi gambar','Perubahan setelah antrean produksi memerlukan pemeriksaan dan program potong baru.')]
for i,(num,head,body) in enumerate(causes):
    x=.72+i*4.0
    shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,x,2.35,3.55,3.4,WHITE,WHITE)
    text(s,num,x+.28,2.65,.7,.35,24,ORANGE,True)
    text(s,head,x+.28,3.22,2.9,.42,22,INK,True)
    text(s,body,x+.28,3.95,2.92,1.25,19,MUTED,False,valign=MSO_ANCHOR.TOP)
footer(s,4)
notes(s,'Prioritas perbaikan perlu mengikuti tiga sumber hambatan utama: bahan, setup mesin, dan perubahan gambar pelanggan.')

# 5 scrap table
s=prs.slides.add_slide(blank); fill_bg(s)
title(s,'Scrap rate: sebelum dan sesudah','04  /  Kualitas')
text(s,'Lembar pemeriksaan alat dan urutan inspeksi baru menurunkan scrap rate.',.72,1.5,11.7,.4,21,RGBColor(220,232,230))
# native table
rows,cols=3,3
tbl=s.shapes.add_table(rows,cols,Inches(1.15),Inches(2.28),Inches(11.0),Inches(2.65)).table
tbl.columns[0].width=Inches(4.7); tbl.columns[1].width=Inches(3.15); tbl.columns[2].width=Inches(3.15)
values=[['Ukuran kualitas','Sebelum','Sesudah'],['Scrap rate','6.8%','3.1%'],['Perubahan proses','—','Lembar pemeriksaan alat + urutan inspeksi']]
for r in range(rows):
    tbl.rows[r].height=Inches(.78 if r else .7)
    for c in range(cols):
        cell=tbl.cell(r,c); cell.text=values[r][c]; cell.vertical_anchor=MSO_VERTICAL_ANCHOR.MIDDLE
        cell.fill.solid(); cell.fill.fore_color.rgb = TEAL if r==0 else (WHITE if r==1 else MINT)
        cell.margin_left=Inches(.14); cell.margin_right=Inches(.14); cell.margin_top=Inches(.06); cell.margin_bottom=Inches(.06)
        for p in cell.text_frame.paragraphs:
            p.alignment=PP_ALIGN.LEFT
            for run in p.runs:
                run.font.name='Aptos'; run.font.size=Pt(20); run.font.bold=(r==0 or (r==1 and c>0)); run.font.color.rgb=WHITE if r==0 else (ORANGE if r==1 and c>0 else INK)
# callout
shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,1.15,5.35,11.0,.78,PALE,PALE)
text(s,'Dampak paling terlihat pada akrilik tipis dan bracket aluminium.',1.45,5.54,10.4,.32,20,INK,True,PP_ALIGN.CENTER)
footer(s,5)
notes(s,'Tabel memperlihatkan penurunan scrap rate setelah lembar pemeriksaan alat dan urutan inspeksi baru diterapkan secara konsisten.')

# 6 recommendations
s=prs.slides.add_slide(blank); fill_bg(s)
title(s,'Tiga rekomendasi terarah','05  /  Rekomendasi')
text(s,'Investasi kecil yang langsung menutup celah pada material, setup, dan persetujuan gambar.',.72,1.5,11.7,.4,21,RGBColor(220,232,230))
recs=[('01','Daftar minimum bahan','Tinjau pesanan pemasok setiap Senin.','Rp 4.500.000'),('02','Perawatan + preset alat','Jadwalkan sebelum pergantian material.','Rp 3.200.000'),('03','Batas waktu persetujuan gambar','Sediakan sesi pelatihan pemeriksaan awal.','Rp 2.750.000')]
for i,(num,head,body,cost) in enumerate(recs):
    y=2.25+i*1.3
    shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,.72,y,11.87,1.0,WHITE,WHITE)
    text(s,num,1.0,y+.27,.62,.34,21,ORANGE,True)
    text(s,head,1.8,y+.17,4.25,.32,20,INK,True)
    text(s,body,6.05,y+.2,3.7,.48,18,MUTED)
    text(s,cost,10.1,y+.25,2.15,.35,20,TEAL,True,PP_ALIGN.RIGHT)
footer(s,6)
notes(s,'Tiga rekomendasi menghubungkan biaya penerapan dengan penyebab keterlambatan yang paling sering muncul di operasi bengkel.')

# 7 next steps
s=prs.slides.add_slide(blank); fill_bg(s)
title(s,'Langkah berikutnya','06  /  Tindak lanjut')
text(s,'Mulai dari pencatatan yang konsisten, lalu uji hasilnya setiap minggu.',.72,1.5,11.7,.4,21,RGBColor(220,232,230))
steps=[('01','Tunjuk penanggung jawab bahan'),('02','Catat waktu setup setiap pekerjaan'),('03','Simpan alasan setiap revisi gambar')]
for i,(num,lab) in enumerate(steps):
    x=.72+i*4.0
    shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,x,2.35,3.55,1.42,TEAL,TEAL)
    text(s,num,x+.25,2.62,.7,.3,22,ORANGE,True)
    text(s,lab,x+.25,3.08,2.95,.48,20,WHITE,True)
shape(s,MSO_SHAPE.ROUNDED_RECTANGLE,.72,4.35,11.87,1.2,PALE,PALE)
text(s,'Setiap Jumat sore',1.02,4.62,2.65,.34,20,ORANGE,True)
text(s,'Tinjau ketepatan waktu dan scrap rate; bahas hasil uji pada rapat akhir bulan pertama.',3.78,4.52,8.25,.56,20,INK,False)
text(s,'Target uji: pertahankan waktu rata-rata di bawah 8 hari kerja tanpa menambah lembur.',.72,6.05,11.87,.4,20,WHITE,True)
footer(s,7)
notes(s,'Tindak lanjut menetapkan pemilik data, ritme tinjauan mingguan, dan uji apakah waktu rata-rata dapat dipertahankan tanpa lembur.')

prs.save(OUT)
print(OUT)
