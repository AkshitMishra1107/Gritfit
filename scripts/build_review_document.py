"""Build the documentation-only Android review pack from its Markdown sources."""
from html import escape
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle, PageBreak

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'docs/planning'
STEM = 'Gritfit-Android-Review-v006'
FILES = ['iteration-006-review-introduction.md', 'iteration-006-android-product-spec.md', 'iteration-006-gap-matrix.md']

for face, filename in [('ReviewRegular', 'times.ttf'), ('ReviewBold', 'timesbd.ttf'), ('ReviewItalic', 'timesi.ttf'), ('ReviewBoldItalic', 'timesbi.ttf')]:
    pdfmetrics.registerFont(TTFont(face, str(Path('C:/Windows/Fonts') / filename)))
pdfmetrics.registerFontFamily('ReviewRegular', normal='ReviewRegular', bold='ReviewBold', italic='ReviewItalic', boldItalic='ReviewBoldItalic')

styles = getSampleStyleSheet()
for name in ['Normal', 'BodyText', 'Title', 'Heading1', 'Heading2', 'Heading3']:
    styles[name].fontName = 'ReviewRegular'
    styles[name].textColor = colors.HexColor('#182027')
styles['Normal'].fontSize = 12
styles['Normal'].leading = 15
styles['Normal'].spaceAfter = 6
styles['Title'].fontName = 'ReviewBold'
styles['Title'].fontSize = 23
styles['Title'].leading = 27
styles['Title'].spaceAfter = 12
for name, size, leading in [('Heading1', 18, 22), ('Heading2', 14, 18), ('Heading3', 12, 15)]:
    styles[name].fontName = 'ReviewBold'
    styles[name].fontSize = size
    styles[name].leading = leading
    styles[name].spaceBefore = 15
    styles[name].spaceAfter = 7
    styles[name].keepWithNext = True
cell = ParagraphStyle('ReviewCell', parent=styles['Normal'], fontSize=10.2, leading=12.6, spaceAfter=0, splitLongWords=True)
small = ParagraphStyle('ReviewSmall', parent=styles['Normal'], fontSize=9, leading=11)

def inline(value, pdf=False):
    value = escape(value)
    def link(match):
        label, url = match.groups()
        if url.startswith(('https://', 'http://')):
            return '<a href="'+url+'" color="#94390f">'+label+'</a>'
        return label + (' (' + url + ')' if pdf else '') if pdf else '<a href="'+url+'">'+label+'</a>'
    value = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link, value)
    value = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', value)
    value = re.sub(r'`([^`]+)`', r'\1', value)
    return value

chunks = [(DEST / filename).read_text(encoding='utf-8') for filename in FILES]
combined = '\n\n'.join(chunks)
(DEST / (STEM+'.md')).write_text(combined, encoding='utf-8')
pdf_story = []
html_sections = []
toc = []
heading_number = 0
for part_index, source in enumerate(chunks):
    if part_index:
        pdf_story.append(PageBreak())
    lines = source.splitlines()
    i = 0
    html_sections.append('<section>')
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                row = [item.strip() for item in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', item.replace(' ', '')) for item in row):
                    rows.append(row)
                i += 1
            width = max(map(len, rows))
            rows = [r+['']*(width-len(r)) for r in rows]
            widths = {2:[130,338], 3:[112,174,182], 4:[91,135,204,38]}.get(width,[468/width]*width)
            tab = LongTable([[Paragraph(inline(v, True),cell) for v in row] for row in rows], colWidths=widths, repeatRows=1, hAlign='LEFT')
            tab.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eceeed')),('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#697078')),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#d6dbdb')),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),7),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5)]))
            pdf_story.extend([tab,Spacer(1,10)])
            html_sections.append('<div class="table-scroll"><table><thead><tr>'+''.join('<th>'+inline(v)+'</th>' for v in rows[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+inline(v)+'</td>' for v in row)+'</tr>' for row in rows[1:])+'</tbody></table></div>')
            continue
        match = re.match(r'^(#{1,3})\s+(.+)',line)
        if match:
            level = len(match.group(1))
            title = match.group(2)
            heading_number += 1
            anchor = 'section-'+str(heading_number)
            name = 'Title' if level==1 and part_index==0 else ('Heading1' if level==1 else 'Heading2' if level==2 else 'Heading3')
            pdf_story.append(Paragraph(inline(title,True), styles[name]))
            html_sections.append('<h'+str(level)+' id="'+anchor+'">'+inline(title)+'</h'+str(level)+'>')
            if level<=2:
                toc.append('<a class="level'+str(level)+'" href="#'+anchor+'">'+escape(title)+'</a>')
            i += 1
            continue
        is_list = bool(re.match(r'^(?:- |\d+\. )',line))
        paragraph = line
        i += 1
        while i<len(lines) and lines[i].strip() and not re.match(r'^(?:#|\||- |\d+\. )',lines[i].strip()):
            paragraph += ' '+lines[i].strip()
            i += 1
        if is_list:
            paragraph = re.sub(r'^- ','• ',paragraph)
        pdf_story.append(Paragraph(inline(paragraph,True),styles['Normal']))
        html_sections.append('<p>'+inline(paragraph)+'</p>')
    html_sections.append('</section>')

class ReviewDocument(SimpleDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ('Title','Heading1','Heading2'):
            self.review_heading = getattr(self, 'review_heading', 0) + 1
            key = 'review-heading-'+str(self.review_heading)
            self.canv.bookmarkPage(key)
            level = 0 if flowable.style.name in ('Title','Heading1') else 1
            self.canv.addOutlineEntry(flowable.getPlainText(), key, level=level, closed=False)

pdf = ReviewDocument(str(DEST/(STEM+'.pdf')),pagesize=letter,rightMargin=72,leftMargin=72,topMargin=62,bottomMargin=58,title='Gritfit Android review pack',author='Gritfit project',subject='Intended Android product, current implementation and gaps. Review edition 006. Development paused.')
def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('ReviewRegular',9)
    canvas.setFillColor(colors.HexColor('#697078'))
    canvas.drawString(72,35,'Gritfit Android review · Proposal 006 · Development paused')
    canvas.drawRightString(540,35,str(doc.page))
    canvas.restoreState()
pdf.build(pdf_story,onFirstPage=footer,onLaterPages=footer)

css='''*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f3f4f4;color:#182027;font:16px/1.65 Georgia,"Times New Roman",serif}.layout{max-width:1360px;margin:auto;display:grid;grid-template-columns:280px minmax(0,1fr);gap:36px;padding:30px}aside{position:sticky;top:18px;align-self:start;max-height:93vh;overflow:auto;font:13px/1.45 "Segoe UI",Arial,sans-serif}aside a{display:block;padding:5px 9px;text-decoration:none}.level1{font-weight:bold;margin-top:12px}.level2{padding-left:18px}a{color:#94390f}article{background:white;padding:40px 48px;min-width:0;border:1px solid #d9dede}h1{font-size:30px;line-height:1.2;margin:12px 0 22px}h2{font-size:22px;line-height:1.3;margin:34px 0 12px;scroll-margin-top:20px}h3{font-size:18px}p{margin:0 0 14px}.table-scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.45;margin:16px 0 24px}th,td{text-align:left;vertical-align:top;padding:10px 11px;border-bottom:1px solid #d6dbdb}th{background:#eceeed}section+section{margin-top:60px;border-top:3px solid #b94716;padding-top:30px}.download{background:#b94716;color:white;display:inline-block;padding:10px 16px;border-radius:8px;margin:8px 0 18px;text-decoration:none}.note{font:13px/1.5 "Segoe UI",Arial,sans-serif;color:#697078}@media(max-width:850px){.layout{display:block;padding:12px}aside{position:relative;max-height:220px;margin-bottom:20px}article{padding:23px 20px}}@media print{aside,.download{display:none}.layout{display:block;padding:0}article{padding:0;border:0}body{background:white}h1,h2,h3,th{break-after:avoid}tr{break-inside:avoid}section+section{break-before:page}}'''
html='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'"><title>Gritfit Android review pack</title><style>'+css+'</style></head><body><div class="layout"><aside><strong>Review edition 006</strong><p class="note">Intended product, current APK and remaining work</p><a class="download" href="'+STEM+'.pdf">Download the review PDF</a>'+''.join(toc)+'</aside><article>'+''.join(html_sections)+'</article></div></body></html>'
(DEST/(STEM+'.html')).write_text(html,encoding='utf-8')
print('Saved PDF, HTML and Markdown review pack.')
