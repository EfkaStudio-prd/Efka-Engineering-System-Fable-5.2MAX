# User report

Our BOM tool gives inconsistent totals when the same sub-assembly appears in multiple parent branches. A component several levels below a parent is sometimes counted only once.

European CSV exports also produce wrong quantities: `1,5` is treated as fifteen, and `1.250,5` is not interpreted as one thousand two hundred fifty point five. Unit conversion must continue to support mm, cm, and m.

Some invoices show 2.67 for a value of 2.675. Currency values must use ordinary financial half-up rounding to cents, including values just below and above a half-cent, and the Rupiah formatting is used by reports.

Finally, a cyclic assembly makes the command recurse until Python raises RecursionError. It should report a domain error that identifies the cycle so a user can fix the BOM.
