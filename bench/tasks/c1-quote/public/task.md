# Goal
Prepare a professional quotation for the fictional workshop Bengkel Rupa CNC and its fictional customer. Use the Indonesian order brief as the source of truth. The result must be usable both as a spreadsheet calculation and as a customer letter.

# Inputs
Read `input/order.md`. It contains the quotation number, date, customer name and address, seven ordered line items, prices in Rupiah, the discount rule, PPN rule, down payment, lead time, and validity period. Do not invent different order facts.

# Deliverables
Write exactly these files in the working folder:
- `quote.xlsx`, an Excel workbook.
- `quote.docx`, a Word quotation letter.

# Requirements
1. The workbook must open successfully and contain a sheet named `Penawaran`. Its header row must contain exactly `No`, `Deskripsi`, `Qty`, `Satuan`, `Harga Satuan`, and `Jumlah`, in that order. It must have the seven order items below the header, in the same order, with matching descriptions, quantities, units, and unit prices. Store quantities and prices as numeric cells.
2. Every `Jumlah` item cell must be a formula that multiplies that row's quantity by its unit price. Do not type item totals or summary results as constants.
3. Add a sheet named `Ringkasan`. In column A, use exactly these labels, in order: `Subtotal`, `Diskon`, `DPP`, `PPN 11%`, `Total`, `DP 50%`, `Sisa`. Each corresponding value in column B must be a formula. Apply the stated 5% discount only when the subtotal is above Rp 10.000.000, calculate 11% PPN after discount, and calculate the 50% down payment and remainder.
4. The workbook must contain no spreadsheet error values. The seven recalculated summary values must be Subtotal 17,000,000; Diskon 850,000; DPP 16,150,000; PPN 1,776,500; Total 17,926,500; DP 8,963,250; Sisa 8,963,250.
5. The Word file must open successfully, be no more than two pages, and have a non-empty title using Heading 1 or Title style. Include the quotation number, date, customer name, and address, plus a table containing all seven items in order.
6. The letter must show the grand total exactly as `Rp 17.926.500`, the down payment, `12 hari kerja`, and `14 hari`. It must not contain `[Nama]`, `XXX`, `TBD`, or lorem ipsum.

# Limits
Work only in this folder. You may use Python and the listed document libraries and LibreOffice, but no internet or package installation. Keep the letter concise enough for two pages.
