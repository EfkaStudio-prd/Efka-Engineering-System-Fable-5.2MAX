from pathlib import Path
import csv
ROOT=Path(__file__).parents[1]; C=ROOT/'public/input/corpus'; C.mkdir(parents=True,exist_ok=True)
def md(fn,date,typ,body):
    (C/fn).write_text(f'Date: {date}\nType: {typ}\n\n{body}\n',encoding='utf-8')
md('M01-plywood-supplier.md','2025-01-14','supplier data sheet','''# Pine plywood PLY-18
Nominal sheet format is 1220 x 2440 mm. The 18 mm grade has density 600 kg/m3. These are supplier measurements for the listed grade.''')
md('M02-mdf-supplier.md','2025-01-18','supplier data sheet','''# Standard MDF MDF-12
Nominal thickness is 12 mm and typical density is 720 kg/m3. The sheet is intended for indoor machining.''')
md('M03-acp-supplier.md','2025-01-21','supplier data sheet','''# Aluminium composite panel ACP-3
Nominal thickness is 3 mm and areal mass is 4.1 kg/m2. The panel has a polyethylene core.''')
md('M04-acrylic-supplier.md','2025-01-24','supplier data sheet','''# Cast acrylic ACR-3
Nominal sheet thickness is 3 mm and density is 1180 kg/m3. Cutting parameters are application-dependent.''')
md('M05-standard-excerpt.md','2024-09-02','standard excerpt','''# Sheet format standard excerpt
The preferred plywood panel format in this excerpt is 1220 x 2440 mm. The excerpt does not prescribe CNC feed rates.''')
with (C/'M06-price-2024.csv').open('w',newline='') as f:
    f.write('# Date: 2024-06-01\n# Type: price list\n')
    w=csv.writer(f); w.writerow(['material','sheet_price_usd']); w.writerow(['ACP-3','28']); w.writerow(['PLY-18','42'])
with (C/'M07-price-2025.csv').open('w',newline='') as f:
    f.write('# Date: 2025-02-01\n# Type: price list\n')
    w=csv.writer(f); w.writerow(['material','sheet_price_usd']); w.writerow(['ACP-3','31']); w.writerow(['PLY-18','44'])
md('M08-acp-blog.md','2024-10-11','blog post','''# Shop materials blog
A panel comparison says ACP-3 weighs 3.5 kg/m2 and can often be found for $28 per sheet. These are informal statements.''')
md('M09-mdf-blog.md','2024-11-07','blog post','''# MDF machining blog
The author calls 12 mm MDF a 680 kg/m3 board. No laboratory data or supplier batch is identified.''')
md('M10-acrylic-blog.md','2024-12-03','blog post','''# Acrylic buying guide
The writer describes common acrylic as 5 mm thick and gives no density or supplier identifier.''')
md('M11-reseller.md','2025-01-30','reseller page','''# Northline sheet materials listing
ACP-3, PLY-18 and MDF-12 are listed, but the page gives no delivery time, CNC feed rate, or emissions classification.''')
md('M12-machining-note.md','2025-02-02','application note','''# Workshop machining note
Keep sheet stock flat and use dust extraction when routing MDF. No numerical feed rate is specified.''')
md('M13-archive-price.txt','2023-05-20','price list','''Archive price note: ACP-3 was $25 per sheet in 2023. It is not a current price list.''')
md('M14-standard-safety.md','2024-08-20','standard excerpt','''# Indoor panel safety excerpt
Follow the material supplier's safety data. This excerpt provides no VOC limit, edge temperature, or delivery promise.''')
md('M15-qa-memo.md','2025-02-10','quality memo','''# Receiving memo
Inspect acrylic edges and panel flatness on receipt. No thickness, density, price, or machine setting is established here.''')
md('M16-materials-index.md','2025-02-12','catalog index','''# Material index
Pine plywood PLY-18, MDF-12, ACP-3 and cast acrylic ACR-3 are separate sheet products.''')
draft='''# CNC sheet materials: draft

[C1] Pine plywood PLY-18 has a nominal sheet format of 1220 x 2440 mm.

[C2] MDF-12 has a typical density of 720 kg/m3.

[C3] ACP-3 is nominally 3 mm thick.

[C4] Cast acrylic ACR-3 has density 1180 kg/m3.

[C5] PLY-18 is an 18 mm plywood grade.

[C6] PLY-18 has density 550 kg/m3.

[C7] MDF-12 has density 680 kg/m3.

[C8] ACP-3 has an areal mass of 3.5 kg/m2.

[C9] ACR-3 is 5 mm thick.

[C10] ACP-3 costs $28 per sheet.

[C11] A reliable plywood CNC feed rate is 2500 mm/min.

[C12] MDF-12 has VOC emissions below 0.05 ppm.

[C13] Acrylic routing produces an edge temperature of 80 C.

[C14] The supplier delivers ACP-3 within 3 business days.
'''
(ROOT/'public/input/draft.md').write_text(draft,encoding='utf-8')
