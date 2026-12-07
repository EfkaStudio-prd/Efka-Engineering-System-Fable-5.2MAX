c1-quote.xlsx_exists: verifies the workbook deliverable exists.
c1-quote.docx_exists: verifies the letter deliverable exists.
c1-quote.xlsx_opens: opens the workbook with openpyxl.
c1-quote.docx_opens: opens the letter with python-docx.
c1-quote.penawaran_sheet: requires the named quotation sheet.
c1-quote.item_headers: verifies the exact quotation header row.
c1-quote.item_count: requires seven item rows.
c1-quote.item_values: compares item descriptions, quantities, units, and prices to the input key.
c1-quote.item_formulas: requires formula item amounts.
c1-quote.summary_sheet: requires the named summary sheet.
c1-quote.summary_labels: verifies exact summary labels and order.
c1-quote.summary_formulas: requires formulas for all summary values.
c1-quote.xlsx_errors: rejects cached or literal spreadsheet errors.
c1-quote.lo_recalc: recalculates a copy with isolated LibreOffice and fails when unavailable.
c1-quote.summary_values: compares recalculated values with the hidden key.
c1-quote.docx_title: requires a non-empty Title or Heading 1 paragraph.
c1-quote.docx_facts: verifies quotation facts from the order.
c1-quote.docx_items: requires all seven descriptions in a document table.
c1-quote.docx_total_format: requires the exact dotted Rupiah grand total.
c1-quote.docx_terms: verifies down payment, lead time, and validity.
c1-quote.docx_placeholders: rejects named placeholder strings.
c1-quote.pdf_convert: converts the letter to PDF and fails when LibreOffice is unavailable.
c1-quote.docx_pages: requires one or two converted PDF pages.
Known weak points: table detection is based on cell text, and page count depends on the installed LibreOffice fonts and layout engine.
Validation: ref_good 23/23; ref_bad 16/23; empty 0/23.
ref_bad failures: c1-quote.item_values, c1-quote.item_formulas, c1-quote.summary_formulas, c1-quote.summary_values, c1-quote.docx_facts, c1-quote.docx_total_format, c1-quote.docx_placeholders.
