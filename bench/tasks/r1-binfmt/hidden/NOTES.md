r1-binfmt.deliverable.decode: checks decoder exists.
r1-binfmt.deliverable.format: checks documentation exists.
r1-binfmt.static.stdlib: rejects obvious non-standard dependency names.
r1-binfmt.samples.s1: compares visible s1 output.
r1-binfmt.samples.s2: compares visible s2 output.
r1-binfmt.samples.s3: compares visible no-JSON s3 output.
r1-binfmt.samples.s4: compares visible no-JSON s4 output.
r1-binfmt.hidden.hv1: compares hidden version 1 output.
r1-binfmt.hidden.hv2: compares hidden version 2 output.
r1-binfmt.hidden.hzero: compares hidden zero-tool output.
r1-binfmt.hidden.hlong: compares hidden 5000-point output.
r1-binfmt.hidden.hneg: compares hidden negative-coordinate output.
r1-binfmt.hidden.harc: compares hidden arc output.
r1-binfmt.hidden.hnonascii: compares hidden UTF-8 output.
r1-binfmt.errors.crc: mutates covered bytes and requires exit 3 plus stderr.
r1-binfmt.errors.truncated: removes bytes and requires exit 3 plus stderr.
r1-binfmt.docs.crc: requires CRC32 wording.
r1-binfmt.docs.zlib: requires zlib wording.
r1-binfmt.docs.delta: requires delta encoding wording.
r1-binfmt.docs.magic: requires magic wording.
