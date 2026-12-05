"""Build a numbered Word report from the checked Markdown using dslab-doc libraries."""
from pathlib import Path
import re
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

root = Path(__file__).resolve().parent
text = (root / 'report.md').read_text(encoding='utf-8')
doc = Document()
section = doc.sections[0]
section.top_margin = section.bottom_margin = Cm(2)
section.left_margin = Cm(3)
section.right_margin = Cm(1.5)
styles = doc.styles
styles['Normal'].font.name = 'Times New Roman'
styles['Normal'].font.size = Pt(12)
for name in ('Title', 'Heading 1', 'Heading 2', 'Heading 3'):
    styles[name].font.name = 'Times New Roman'
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
field = OxmlElement('w:fldSimple')
field.set(qn('w:instr'), 'PAGE')
footer._p.append(field)

def clean(s):
    s = re.sub(r'\[([^]]+)\]\((https?://[^)]+)\)', r'\1 (\2)', s)
    return s.replace('**', '').replace('`', '').replace('  ', ' ').strip()

lines = text.splitlines()
i = 0
while i < len(lines):
    line = lines[i].strip()
    if not line:
        i += 1
        continue
    if line.startswith('|'):
        rows = []
        while i < len(lines) and lines[i].strip().startswith('|'):
            row = [clean(x) for x in lines[i].strip().strip('|').split('|')]
            if not all(re.fullmatch(r':?-+:?', c.replace(' ', '')) for c in row):
                rows.append(row)
            i += 1
        width = len(rows[0])
        if any(len(row) != width for row in rows):
            raise ValueError('Ragged Markdown table')
        table = doc.add_table(rows=0, cols=width)
        table.style = 'Table Grid'
        for row in rows:
            cells = table.add_row().cells
            for cell, value in zip(cells, row):
                cell.text = value
        continue
    if line.startswith('# '):
        doc.add_heading(clean(line[2:]), 0)
    elif line.startswith('### '):
        doc.add_heading(clean(line[4:]), 2)
    elif line.startswith('## '):
        if line.startswith('## 1. '):
            doc.add_page_break()
        doc.add_heading(clean(line[3:]), 1)
    elif line.startswith('> '):
        doc.add_paragraph(clean(line[2:]))
    else:
        doc.add_paragraph(clean(line))
    i += 1
out = root / 'report-submit.docx'
if out.exists():
    raise FileExistsError(out)
doc.save(out)
print(f'Created {out}, paragraphs={len(doc.paragraphs)}, tables={len(doc.tables)}')
