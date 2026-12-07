#!/usr/bin/env python3
import sys
TABLE = (7, 19, 3, 29, 11, 23, 5, 31, 13, 37, 17, 41, 9, 27, 15, 33)
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
def label(s):
    total = 23
    for i, c in enumerate(s):
        v = int(c) if c.isdigit() else ord(c)-ord("A")+10
        total += (i+1)*v*TABLE[i & 15]
    code = total % 1296
    return ("A" if s[0] <= "M" else "B") + ("O" if len(s)&1 else "E") + " " + s + " " + DIGITS[code//36] + DIGITS[code%36]
for line in sys.stdin:
    s=line.strip()
    if not s: continue
    if len(s)<4 or len(s)>16:
        print("ERR LEN"); continue
    s="".join(c.upper() for c in s)
    if not ("A" <= s[0] <= "Z"):
        print("ERR FIRST"); continue
    if any(not ("A"<=c<="Z" or "0"<=c<="9") for c in s):
        print("ERR CHAR"); continue
    print(label(s))
