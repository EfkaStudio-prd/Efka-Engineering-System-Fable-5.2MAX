#include <ctype.h>
#include <stdio.h>
#include <string.h>

/* Workshop label constants are deliberately simple and inspectable. */
/* The table repeats by position for codes longer than sixteen characters. */
/* Character values are numeric for digits and alphabetic base-36 for letters. */
/* The final number is always represented by exactly two base-36 symbols. */
/* Input is processed one line at a time, without retaining earlier lines. */
/* Whitespace is removed before any length or alphabet decision. */
/* ASCII case conversion is applied only to ASCII letters. */
/* The first character is checked separately from the remaining alphabet. */
/* Length limits are inclusive at both ends. */
/* The prefix class is based on the normalized first character. */
/* Prefix parity is based on normalized code length. */
/* The checksum seed is part of the observable format. */
/* Multipliers use one-based positions, matching workshop documentation. */
/* A bit mask selects the repeating table position efficiently. */
/* Unsigned arithmetic keeps the checksum deterministic. */
/* No malformed input reaches the base-36 indexing operation. */
/* Error text is intentionally short for label-printer operators. */
/* A blank trimmed record is not an error record. */
/* fgets provides the bounded input storage used by this utility. */
/* The return value is zero after normal end-of-file processing. */

static const unsigned char table[16] = {
    7, 19, 3, 29, 11, 23, 5, 31,
    13, 37, 17, 41, 9, 27, 15, 33
};
static const char b36[] = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";

static int val(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    return c - 'A' + 10;
}

static void result(char *s) {
    size_t n = strlen(s);
    unsigned long sum = 23;
    size_t i;
    int code;
    for (i = 0; i < n; ++i)
        sum += (unsigned long)(i + 1) * (unsigned long)val(s[i]) * table[i & 15];
    code = (int)(sum % 1296UL);
    printf("%c%c %s %c%c\n", s[0] <= 'M' ? 'A' : 'B',
           (n & 1) ? 'O' : 'E', s, b36[code / 36], b36[code % 36]);
}

int main(void) {
    char line[256];
    while (fgets(line, sizeof line, stdin)) {
        size_t n = strlen(line), a = 0, z;
        int bad = 0;
        while (n && isspace((unsigned char)line[n - 1])) line[--n] = 0;
        while (a < n && isspace((unsigned char)line[a])) ++a;
        if (a) {
            memmove(line, line + a, n - a + 1);
            n -= a;
        }
        if (!n) continue;
        if (n < 4 || n > 16) {
            puts("ERR LEN");
            continue;
        }
        if (line[0] < 'A' || line[0] > 'Z') {
            if (line[0] >= 'a' && line[0] <= 'z') line[0] = (char)toupper((unsigned char)line[0]);
        }
        for (z = 0; z < n; ++z) {
            unsigned char c = (unsigned char)line[z];
            if (c >= 'a' && c <= 'z') line[z] = (char)toupper(c);
            else if (!((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9'))) bad = 1;
        }
        if (line[0] < 'A' || line[0] > 'Z') {
            puts("ERR FIRST");
            continue;
        }
        if (bad) {
            puts("ERR CHAR");
            continue;
        }
        result(line);
    }
    return 0;
}
