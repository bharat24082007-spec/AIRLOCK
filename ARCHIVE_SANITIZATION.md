# ZIP rebuild

The [package worker](xray/clean_package.py) accepts explicitly selected top-level exclusions and text replacements. A flagged encrypted member may be excluded without decryption when its ordinal is available. There is no password prompt. Unsupported names or ambiguous member identity can prevent even an exclusion. Member numbers in the plan refer to the original central directory.

The writer starts an empty stored ZIP and adds only retained entries. The new parent archive discards original timestamps, extra fields, compression layout, permissions and comments. An unchanged nested archive remains byte-identical, including its own metadata. Output can be larger. Nested entries cannot be edited individually. Exclude the enclosing top-level entry instead.

Checks include duplicate and normalized aliases, unsafe Windows components, absolute and traversal names, streams, symlink modes, reparse attributes, compression, declared and actual lengths and read errors. Limits are 256 cumulative entries, three nested levels, 4 MiB per retained member, 16 MiB cumulative expansion, a maximum ratio of 100 to 1 and 4 MiB final output. The X-Ray pass also enforces its own limits.

Only supported text and bounded nested ZIPs can be retained for verified export. Text changes must match selected offsets, survive syntax checks and pass a normalized search across retained text and names. The verifier compares membership and ordering, unaffected member bytes and exact canonical outer archive encoding. Incomplete inspection blocks release. Excluding a file proves exclusion of that entry. Copies in retained content can survive, especially when a target is unknown. Review the output tree and any remaining findings.
