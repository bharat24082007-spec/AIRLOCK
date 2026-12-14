# Recursive ZIP inspection

[Implementation](xray/extract.py) reads a [Python ZipFile](https://docs.python.org/3/library/zipfile.html) over bytes. Stored and deflated data enter bounded in-memory readers. Nothing is extracted onto disk. The same limits cover Office packages and nested ZIPs.

| Resource | Limit |
| --- | ---: |
| Outermost source | 16 MiB |
| Nesting below root | 3 levels |
| Cumulative entries | 256 |
| One expanded member | 8 MiB |
| Sum of expanded bytes, including nested containers | 32 MiB |
| Declared expansion ratio | 100 to 1 |
| Name length | 512 characters |

Reject duplicate directory names as corrupt. Skip unsafe paths after normalizing separators, including absolute paths, parent segments, colons, NULs and Unix symlink entries. A skipped unsafe entry or unsupported compression makes coverage incomplete. Check the encryption flag before reading and stop on protected content. No decryption or guessing. Check declared sizes before reading, bound each read and check delivered length. These are layered controls. Header values can lie, and central directory parsing allocates before entry-count checks. [Process limits](PARSER_SECURITY.md) still matter.

The report uses one-based archive order. Member `1/2` is the second entry inside the first. Names never appear in reports. Rules mark selected dot files, hidden attributes, .env variants, credential and key filenames, double extensions and some direction-control characters. These signals alone do not establish the contents. Supported files run through normal extraction and local detection. Archive comments, unusual attributes, unrecognized formats and alternative streams have no exhaustive coverage.

[Tests](tests/xray_checks.py) exercise traversal, nested line references, protected flags and limits. [Generated guards](benchmarks/file_cases.py) include a link, excessive ratio, excessive count and excess depth. The encryption-bit test checks refusal only.
