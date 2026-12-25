"""Ordered document blocks; use semantic heading metadata without injecting text."""
import re

# Require a real number or a standalone Roman numeral, not a prefix of a word.
HEADING = re.compile(r'^\s*(?:chương|chapter|phần|part)\s+(?:\d+|[ivxlcdm]+)(?=\s|$|[:.\-–—])|^\s*#{1,3}\s+\S|^\s*第[〇零一二三四五六七八九十百千万兩两\d]+[章节卷部回]', re.I)


def docx_blocks(path):
    from docx import Document
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    doc = Document(str(path))
    def walk(parent, elements):
        for element in elements:
            tag = element.tag.rsplit('}', 1)[-1]
            if tag == 'p':
                p = Paragraph(element, parent)
                style = p.style
                heading = bool(style and (style.style_id == 'Heading1' or style.name.casefold() == 'heading 1'))
                yield p.text, heading
            elif tag == 'tbl':
                table = Table(element, parent)
                seen = set()
                for row in table.rows:
                    for cell in row.cells:
                        if cell._tc in seen:
                            continue
                        seen.add(cell._tc)
                        for text, _ in walk(cell, cell._tc.iterchildren()):
                            yield text, False
    yield from walk(doc, doc.element.body.iterchildren())


def epub_blocks(path):
    from ebooklib import epub, ITEM_DOCUMENT
    from bs4 import BeautifulSoup
    book = epub.read_epub(str(path))
    items = {item.get_id(): item for item in book.get_items_of_type(ITEM_DOCUMENT)}
    ordered = list(dict.fromkeys([entry[0] if isinstance(entry, (tuple, list)) else entry for entry in book.spine] + list(items)))
    for key in ordered:
        item = items.get(key)
        if item is None or isinstance(item, epub.EpubNav):
            continue
        soup = BeautifulSoup(item.get_content(), 'html.parser')
        body = soup.body or soup
        for element in body.find_all(['script', 'style']):
            element.decompose()
        # Walk text nodes once, retaining paragraph boundaries and inline words.
        from bs4 import NavigableString, Tag, Comment
        blocks = {'p','div','section','article','h1','h2','h3','h4','h5','h6','li','tr','td','th','blockquote','pre','br','hr'}
        def walk(node):
            if isinstance(node, Comment): return
            if isinstance(node, NavigableString):
                yield str(node), False, False
            elif isinstance(node, Tag):
                if node.name == 'h1':
                    yield re.sub(r'\s+', ' ', node.get_text()).strip(), True, True
                    return
                if node.name in blocks: yield '', False, True
                for child in node.children: yield from walk(child)
                if node.name in blocks: yield '', False, True
        pending = []
        for text, heading, boundary in walk(body):
            if boundary:
                if pending:
                    value = re.sub(r'\s+', ' ', ''.join(pending)).strip()
                    if value: yield value, False
                    pending.clear()
                if text.strip(): yield text.strip(), heading
            else: pending.append(text)
        if pending:
            value = re.sub(r'\s+', ' ', ''.join(pending)).strip()
            if value: yield value, False


def chapters_from_blocks(blocks, cancel=None):
    from .task_runtime import TaskCancelled
    title, parts, found = 'Mở đầu', [], False
    for text, heading in blocks:
        if cancel is not None and cancel.is_set(): raise TaskCancelled('Đã dừng đọc tài liệu')
        text = text.strip()
        if not text: continue
        if heading or HEADING.match(text):
            if parts: yield title, '\n'.join(parts)
            title, parts, found = text[:180], [], True
        parts.append(text)
    if parts: yield title if found else 'Toàn bộ tài liệu', '\n'.join(parts)
