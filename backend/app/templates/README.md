The versioned RTI and consumer-grievance templates are defined in `catalog.py`. They provide
generic, user-editable structures with English and Telugu labels and output. Version and
jurisdiction metadata are stored with every generated draft.

These are **unreviewed starting points**, not official forms or legal advice. They deliberately
contain no statutory citations, asserted filing rules, fees, deadlines, eligibility statements,
or outcome promises. Every draft carries warnings to confirm the receiving authority and current
process, and remains marked for human review. Telugu wording has not received qualified legal
translation review.

Changing a template's content requires a version increment and a qualified legal-language review
before describing it as reviewed. Export is blocked until required fields are complete. PDF text
extraction is for digital/selectable text only; OCR is not configured for image-only pages.
English PDF export uses ReportLab's built-in font. Telugu PDF export requires a Telugu TrueType
font configured through `NYAYAMITRA_TELUGU_FONT` or available in a known system font location;
otherwise it fails with guidance to use DOCX. Verify Telugu shaping and glyph coverage on the
deployment host before relying on Telugu PDFs.
