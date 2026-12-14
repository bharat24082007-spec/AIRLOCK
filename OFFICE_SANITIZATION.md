# Limited Office package transformations

[OOXML reader and writer](xray/clean_package.py) accepts a conservative set of existing DOCX, XLSX and PPTX packages. The user approves clearing core and custom property values and removing package thumbnails as one group. This can remove authorship, dates and business metadata. Application properties, embedded picture metadata and arbitrary text elsewhere are outside that claim.

* Word can additionally remove the standard word/comments.xml part, comment anchors in the main document, its relationship and content-type entry. Additional comment dialects are refused for this operation. Hidden text and tracked revisions remain inspection-only.
* Excel preserves cell data, formulas, defined names and hidden or very hidden sheets. No formula recalculation or dependency rewriting is attempted. References to removed custom properties can still affect downstream automation.
* PowerPoint preserves slide and notes parts. No removal of hidden slides, notes or comments is offered. Some common producer defaults such as binary printer settings are refused.

Bounded ZIP reads, [defusedxml](https://pypi.org/project/defusedxml/) validation, restricted lxml parsing for modified parts and relationship checks run without launching Office. Inputs with external targets, active projects, signature paths, binary parts or embeddings outside the supported set can be refused. The package requires recognized main and content-type parts, internal targets and unique relationship IDs. This is a structural check, without full OOXML schema validation.

The verifier reopens the new ZIP, checks its exact expected member set, deterministic package bytes, property roots, relationship targets and preserved part bytes. On edited Word XML it compares retained element sequences, text and attributes. Additional [fidelity checks](FIDELITY_REPORT.md) use python-docx, openpyxl and python-pptx. Keep originals and review the new copy before use. Unsupported or incomplete output remains unavailable for export.
