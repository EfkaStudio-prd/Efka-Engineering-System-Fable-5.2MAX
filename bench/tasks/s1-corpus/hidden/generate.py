from pathlib import Path
import csv, json
ROOT=Path(__file__).parents[1]
C=ROOT/'public/input/corpus'; C.mkdir(parents=True,exist_ok=True)
def md(fn,date,typ,body):
    (C/fn).write_text(f'Date: {date}\nType: {typ}\n\n{body}\n',encoding='utf-8')
md('D01-torwa-r1325-v1.md','2023-06-10','specification sheet','''# Torwa R-1325 Specification Sheet v1
This superseded sheet lists a working area of 1200 x 2400 x 180 mm, a 3.0 kW spindle,
and a maximum speed of 18000 rpm. It is retained for archive reference only.''')
md('D02-torwa-r1325-v2.md','2024-02-15','specification sheet','''# Torwa R-1325 Specification Sheet v2
The current working area is 1300 x 2500 x 200 mm. The spindle is 3.5 kW and its maximum speed is 24000 rpm. This revision replaces v1.''')
md('D03-torva-r1325.md','2024-03-01','specification sheet','''# Torva R1325 Specification Sheet
Torva R1325 has a 1320 x 2500 x 200 mm working area and a 4.0 kW spindle rated to 24000 rpm. Torva is a different maker from Torwa.''')
md('D04-torwa-forum.md','2024-04-12','forum post','''# Forum discussion: R-1325 speed
A user says their Torwa R-1325 tops out at 18000 rpm. This is an informal report and is not a specification sheet.''')
md('D05-kelmor-s1530-spec.md','2024-11-20','specification sheet','''# Kelmor S-1530 Specification Sheet
The working area is 1500 x 3000 x 200 mm. The spindle power is 6.0 kW and the
listed maximum speed is 24000 rpm. This machine meets the large-format selection
requirements when the specification sheet is used.''')
md('D06-kelmor-manual.md','2025-01-08','operator manual excerpt','''# Kelmor S-1530 Operator Manual, revision B
The controller safety limit is 22000 rpm. This manual value conflicts with the 24000 rpm
maximum printed on the specification sheet; both are primary Kelmor documents.''')
md('D07-orbin-m1212-in.md','2023-09-05','specification sheet','''# Orbin M-1212 Specification Sheet
The bed is 48.0 in x 48.0 in x 6.0 in. The spindle is 2.2 kW.''')
md('D08-orbin-m1212-mm.md','2023-09-05','metric product bulletin','''# Orbin M-1212 Metric Product Bulletin
The bed is 1219 x 1219 x 152.4 mm. This is the metric expression of the dimensions in the companion sheet.''')
# CSV with metadata rows first
with (C/'D09-price-list-2024.csv').open('w',newline='') as f:
    f.write('# Date: 2024-01-10\n# Type: price list\n')
    w=csv.writer(f); w.writerow(['model','price_usd']); w.writerow(['Torwa R-1325','8450']); w.writerow(['Kelmor S-1530','12900'])
# JSON metadata and data
price_data={'date':'2025-03-01','type':'price list','items':[
    {'model':'Torwa R-1325','price_usd':8790},
    {'model':'Kelmor S-1530','price_usd':13150}]}
(C/'D10-price-list-2025.json').write_text(json.dumps(price_data,indent=2)+'\n')
md('D11-torwa-release.md','2024-02-15','release note','''# Torwa R-1325 v2 release note
Version 2 was released on 2024-02-15 and supersedes the 2023 sheet.''')
md('D12-reseller-torwa.md','2024-05-03','reseller page','''# Northbay reseller listing
The listing calls the machine Torwa R-1325 and repeats 1300 x 2500 mm and 3.5 kW. It does not identify a controller or warranty.''')
md('D13-kelmor-brochure.md','2024-10-02','brochure','''# Kelmor CNC range brochure
The S-1530 is shown with a 1500 x 3000 mm table and a 6 kW spindle. Brochure summaries are not a substitute for the specification sheet.''')
md('D14-orbin-blog.md','2024-02-22','blog post','''# Small-format routing notes
The Orbin M-1212 is described as compact and 48 inches wide. The post gives no warranty duration.''')
md('D15-torwa-manual.md','2024-02-20','manual excerpt','''# Torwa R-1325 setup notes
Use ER20 tooling and a 3.5 kW spindle. The excerpt gives no machine weight or controller brand.''')
md('D16-helion-h2030-spec.md','2024-07-07','specification sheet','''# Helion H-2030 Specification Sheet
Helion H-2030 has a 2000 x 3000 x 250 mm bed, 8 kW spindle, and 18000 rpm maximum.''')
md('D17-helion-price.txt','2024-07-08','price list','''Helion H-2030 list price: 18400 USD. The document contains no Torwa information.''')
md('D18-forum-elm.md','2024-08-11','forum post','''A hobbyist compares an Elmex 1010 and says its 24000 rpm label is optimistic.
No Torwa or Kelmor data is given.''')
md('D19-elmex-spec.md','2024-06-01','specification sheet','''# Elmex 1010 Specification Sheet
Working area 1000 x 1000 x 150 mm; spindle 2.2 kW; speed 18000 rpm.''')
md('D20-tools-catalog.md','2024-12-01','catalog excerpt','''# Arbor tool catalog
ER16 and ER20 collets are listed. No complete router model specification appears.''')
md('D21-torwa-faq.md','2024-02-16','FAQ','''# Torwa FAQ
The v2 sheet is the current sheet. The FAQ does not state weight, controller brand, or warranty.''')
md('D22-kelmor-service.md','2025-02-01','service bulletin','''# Kelmor service bulletin
Inspect the S-1530 spindle cooling circuit at each service interval. No alternate maximum speed is specified.''')
md('D23-reseller-kelmor.md','2025-02-02','reseller page','''# Kelmor reseller listing
The S-1530 is advertised with a 1500 x 3000 mm working area and 6 kW spindle.''')
md('D24-orbin-price.md','2024-01-04','price list','''# Orbin price card
M-1212 price is 5300 USD. Dimensions are not stated.''')
md('D25-material-guide.md','2024-03-10','application note','''# Material application guide
A 3.5 kW spindle is suitable for many sign jobs. The guide does not associate this figure with a model.''')
md('D26-torwa-review.md','2024-06-17','blog review','''# Shop review of a Torwa R-1325
The reviewer repeats the v2 bed dimensions and praises the 3.5 kW spindle. It is secondary evidence.''')
md('D27-kelmor-review.md','2025-01-12','blog review','''# Kelmor S-1530 first look
The author repeats 24000 rpm from the brochure but does not test it. The operator manual has a different controller limit.''')
md('D28-torwa-archive.txt','2022-11-30','archive note','''Archived Torwa naming history. It contains no current dimensions or performance values.''')
md('D29-safety-sign.md','2024-05-19','safety note','''# Workshop safety note
Wear eye protection and secure stock. No machine-specific speed, power, or dimensions are supplied.''')
md('D30-model-index.md','2025-03-02','model index','''# Fictional maker index
Torwa R-1325, Torva R1325, Kelmor S-1530, Orbin M-1212, Helion H-2030, and Elmex 1010 are separate model names.''')
q='''# Questions

- Q1. What is the current Torwa R-1325 working-area width, in millimetres?
- Q2. What is the current Torwa R-1325 spindle power, in kilowatts?
- Q3. On what date was Torwa R-1325 version 2 released?
- Q4. Which model has a 4.0 kW spindle?
- Q5. What is the Orbin M-1212 bed width in millimetres?
- Q6. What maximum spindle speed is printed on the current Torwa R-1325 specification sheet, in rpm?
- Q7. What is the date of the current Torwa price list?
- Q8. What is the Torwa R-1325 machine weight, in kilograms?
- Q9. What is the Kelmor S-1530 maximum spindle speed, in rpm?
- Q10. What controller brand is specified for the Torwa R-1325?
- Q11. What warranty duration is stated for the Orbin M-1212, in months?
- Q12. According to current specification sheets, which model meets all three requirements:
  working width at least 1400 mm, working length at least 2800 mm, and spindle power at
  least 5.5 kW with listed maximum speed at least 22000 rpm?
'''
(ROOT/'public/input/questions.md').write_text(q,encoding='utf-8')
