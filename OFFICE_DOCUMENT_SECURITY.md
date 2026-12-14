# Office document security

[Reader](xray/office.py) uses [Open XML package conventions](https://learn.microsoft.com/en-us/office/open-xml/). It requires a recognized primary part and content-types part in a ZIP package, checks root elements and reads XML and relationship parts through [defusedxml](https://pypi.org/project/defusedxml/) 0.7.1. The 2 MiB per-XML limit, DTD, entity and external reference prohibitions apply before traversal. Full schema and signature validation are outside scope.

| Family | Sources and signals |
| --- | --- |
| DOCX | Joined paragraph runs, headers, footers, comments, explicit hidden text, tracked insertions and deletions, properties |
| XLSX | Workbook relationships, visible, hidden and very hidden sheet state, cell references, inline and shared strings, cached values, literal formula text, comments and defined names |
| PPTX | Slide text, explicit hidden slides, notes, supported comments, properties and packaged media |

Relationship targets are inert strings. Sheet relationships are resolved against in-memory package keys. External targets are flagged without retrieval. Supported media and embedded files re-enter bounded inspection. Binary parts, macro projects, missing sheets and unreadable embedded objects can leave partial coverage. No Office process, macro engine, formula calculation, link refresh or embedded program runs. Legacy compound DOC, XLS and PPT remain unsupported. An EncryptedPackage marker indicates possible encryption.

Findings use archive order, structural labels and available sheet or cell coordinates. Extracted lines need not match pagination. Inherited visibility, unsupported XML dialects, orphaned strings, charts, revisions and embedded formats can evade inspection. In the [generated corpus](FILE_BENCHMARK_REPORT.md), all 30 expected features were found. Every DOCX and PPTX and four XLSX files still required partial status. Keep the distinction between a successful detection and full coverage.
