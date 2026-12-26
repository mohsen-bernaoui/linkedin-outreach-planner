"""PDF and Word from the same blocks: one column, real text, no tables, images or text boxes.

Resumes use tight margins, letters are roomier.
"""
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate

BLUE = '#12477A'
# Point sizes at the base body size; all of them scale together to fit one page. 'air' is the most extra
# space each section may get to reach the bottom of the page without making the text bigger.
LAYOUTS = {
    'resume': {'body': 9.7, 'name': 19.7, 'title': 11.7, 'heading': 10.7, 'after': 0, 'side': 10, 'top': 8,
               'bottom': 7, 'sizes': (9.9, 8.6), 'air': 8},
    'letter': {'body': 11.5, 'name': 21.5, 'title': 13.5, 'heading': 12.0, 'after': 9, 'side': 20, 'top': 16,
               'bottom': 14, 'sizes': (11.5, 10.0), 'air': 0},
}
FONT_DIR = Path('/usr/share/fonts/truetype/crosextra')   # Carlito, a free font with Calibri's widths


def _fonts():
    regular, bold = FONT_DIR / 'Carlito-Regular.ttf', FONT_DIR / 'Carlito-Bold.ttf'
    if not regular.exists():
        raise SystemExit('Carlito font missing: run this through Docker.')
    if 'Carlito' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('Carlito', str(regular)))
        pdfmetrics.registerFont(TTFont('Carlito-Bold', str(bold)))
        pdfmetrics.registerFontFamily('Carlito', normal='Carlito', bold='Carlito-Bold', italic='Carlito',
                                      boldItalic='Carlito-Bold')
    return 'Carlito', 'Carlito-Bold'


def runs(text):
    """'a **b** c' -> [('a ', False), ('b', True), (' c', False)]."""
    return [(part, i % 2 == 1) for i, part in enumerate(re.split(r'\*\*', text)) if part]


def markup(text):
    return ''.join(f'<b>{escape(part)}</b>' if bold else escape(part) for part, bold in runs(text)).replace('\n', '<br/>')


def _story(blocks, layout, size, air):
    regular, bold = _fonts()
    scale = size / layout['body']
    after = layout['after'] * scale

    def style(name, points=layout['body'], lead=1.22, **kwargs):
        options = {'fontName': regular, 'fontSize': points * scale, 'leading': points * scale * lead, **kwargs}
        return ParagraphStyle(name, **options)

    blue = HexColor(BLUE)
    styles = {
        'name': style('name', layout['name'], 1.1, fontName=bold, textColor=blue),
        'title': style('title', layout['title'], 1.24, fontName=bold),
        'contact': style('contact'),
        'text': style('text', spaceAfter=after),
        'lead': style('lead'),
        'subject': style('subject', fontName=bold, spaceAfter=after),
        'heading': style('heading', layout['heading'], 1.19, fontName=bold, textColor=blue, spaceBefore=6 * scale + air),
        'role': style('role', lead=1.25, fontName=bold, spaceBefore=3 * scale + air / 3),
        'bullet': style('bullet', leftIndent=11, bulletIndent=2, bulletFontName='Helvetica',
                        bulletFontSize=10 * scale),
    }

    def rule(thickness, before, then):
        return HRFlowable(width='100%', thickness=thickness, color=blue, spaceBefore=before, spaceAfter=then)

    story = []
    for kind, value in blocks:
        if kind == 'heading':
            story += [Paragraph(markup(value), styles['heading']), rule(.6, 1, 3 * scale)]
        elif kind == 'rule':
            story.append(rule(.8, 8 * scale, 14 * scale))
        elif kind == 'lead':
            story.append(Paragraph(f'<b>{escape(value[0])}</b>{markup(value[1])}', styles['lead']))
        elif kind == 'bullet':
            story.append(Paragraph(markup(value), styles['bullet'], bulletText='•'))
        else:
            story.append(Paragraph(markup(value), styles[kind]))
    return story


def _one_page(blocks, layout, size, air, subject):
    """The PDF bytes, or None if it runs onto a second page."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=layout['side'] * mm, rightMargin=layout['side'] * mm,
                            topMargin=layout['top'] * mm, bottomMargin=layout['bottom'] * mm, title=subject,
                            author=next(v for k, v in blocks if k == 'name'), subject=subject)
    doc.build(_story(blocks, layout, size, air))
    return buffer.getvalue() if doc.page == 1 else None


def pdf(blocks, path, subject, kind='resume'):
    """Writes one page at the largest size that fits, then spreads the sections. Returns (size, air)."""
    layout = LAYOUTS[kind]
    largest, smallest = layout['sizes']
    for step in range(round((largest - smallest) * 10) + 1):
        size = round(largest - step / 10, 1)
        data = _one_page(blocks, layout, size, 0, subject)
        if data:
            break
    else:
        raise SystemExit(f'{path.name} does not fit on one page. Shorten its text in resume_content.toml.')
    air = 0
    while air < layout['air']:
        wider = _one_page(blocks, layout, size, air + .5, subject)
        if not wider:
            break
        data, air = wider, air + .5
    path.write_bytes(data)
    return size, air


def _plain_font(style):
    """Word's built-in styles point at theme fonts, which win over a font name. Remove that link."""
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for attribute in ('w:asciiTheme', 'w:hAnsiTheme', 'w:eastAsiaTheme', 'w:cstheme'):
        fonts.attrib.pop(qn(attribute), None)
    fonts.set(qn('w:ascii'), 'Calibri')
    fonts.set(qn('w:hAnsi'), 'Calibri')


def _underline(paragraph, points, gap=1):
    border = OxmlElement('w:bottom')
    for key, value in (('val', 'single'), ('sz', str(round(points * 8))), ('space', str(gap)), ('color', BLUE[1:])):
        border.set(qn(f'w:{key}'), value)
    box = OxmlElement('w:pBdr')
    box.append(border)
    paragraph._p.get_or_add_pPr().insert(0, box)


def docx(blocks, path, subject, kind='resume', size=None, air=0):
    """The same look in Word. Calibri has the same letter widths as Carlito, so lines break alike."""
    layout = LAYOUTS[kind]
    scale = (size or layout['body']) / layout['body']
    body, after = layout['body'] * scale, layout['after'] * scale
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Pt(layout['side'] * mm + 6)
    section.top_margin = section.bottom_margin = Pt(layout['top'] * mm)
    settings = (('Normal', body, 1.22, False, None, 0, 0), ('Heading 1', layout['heading'] * scale, 1.19, True, BLUE, 6, 3),
                ('Heading 2', body, 1.25, True, '#000000', 3, 0), ('List Bullet', body, 1.22, False, None, 0, 0))
    for name, points, lead, heavy, colour, space_before, space_after in settings:
        style = doc.styles[name]
        _plain_font(style)
        style.font.size, style.font.bold, style.font.italic = Pt(points), heavy, False
        if colour:
            style.font.color.rgb = RGBColor.from_string(colour[1:])
        form = style.paragraph_format
        form.line_spacing_rule, form.line_spacing = WD_LINE_SPACING.EXACTLY, Pt(points * lead)
        extra = {'Heading 1': air, 'Heading 2': air / 3}.get(name, 0)
        form.space_before, form.space_after = Pt(space_before * scale + extra), Pt(space_after * scale)
    bullets = doc.styles['List Bullet'].paragraph_format
    bullets.left_indent, bullets.first_line_indent = Pt(11), Pt(-9)
    doc.core_properties.title, doc.core_properties.author = subject, next(v for k, v in blocks if k == 'name')

    def add(text, style='Normal', points=None, colour=None, heavy=False, then=None):
        paragraph = doc.add_paragraph(style=style)
        for part, bold in runs(text):
            run = paragraph.add_run(part)
            run.bold = True if bold or heavy else None
            if points:
                run.font.size = Pt(points)
            if colour:
                run.font.color.rgb = RGBColor.from_string(colour[1:])
        if points:
            paragraph.paragraph_format.line_spacing = Pt(points * 1.15)
        if then is not None:
            paragraph.paragraph_format.space_after = Pt(then)
        return paragraph

    last = None
    for what, value in blocks:
        if what == 'name':
            last = add(value, points=layout['name'] * scale, colour=BLUE, heavy=True)
        elif what == 'title':
            last = add(value, points=layout['title'] * scale, heavy=True)
        elif what == 'heading':
            last = add(value, 'Heading 1')
            _underline(last, .6)
        elif what == 'rule':
            _underline(last, .8, 8)
            last.paragraph_format.space_after = Pt(14 * scale)
        elif what == 'role':
            last = add(value, 'Heading 2')
        elif what == 'bullet':
            last = add(value, 'List Bullet')
        elif what == 'lead':
            last = add(f'**{value[0]}**{value[1]}')
        elif what == 'subject':
            last = add(value, heavy=True, then=after)
        else:
            last = add(value, then=after if what == 'text' else None)
    doc.save(path)
