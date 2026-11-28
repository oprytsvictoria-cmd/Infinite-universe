from abc import ABC, abstractmethod
from typing import List
import copy

class IDocumentVisitor(ABC):
    @abstractmethod
    def visit_paragraph(self, el: 'Paragraph') -> str: pass
    @abstractmethod
    def visit_heading(self, el: 'Heading') -> str: pass
    @abstractmethod
    def visit_link(self, el: 'Link') -> str: pass
    @abstractmethod
    def visit_image(self, el: 'Image') -> str: pass

class MarkdownExportVisitor(IDocumentVisitor):
    def visit_paragraph(self, el: 'Paragraph') -> str: return el.content
    def visit_heading(self, el: 'Heading') -> str: return f"{'#' * el.level} {el.text.upper() if el.level == 1 else el.text}"
    def visit_link(self, el: 'Link') -> str: return f"{el.text} ({el.url})"
    def visit_image(self, el: 'Image') -> str: return f"[IMAGE: {el.alt_text} -> {el.src}]"

class PlainTextExportVisitor(IDocumentVisitor):
    def visit_paragraph(self, el: 'Paragraph') -> str: return el.content
    def visit_heading(self, el: 'Heading') -> str: return el.text.upper() if el.level == 1 else el.text
    def visit_link(self, el: 'Link') -> str: return f"{el.text} [{el.url}]"
    def visit_image(self, el: 'Image') -> str: return f"Image: {el.alt_text} ({el.src})"

class TextElement(ABC):
    @abstractmethod
    def accept(self, visitor: IDocumentVisitor) -> str: pass

class Paragraph(TextElement):
    def __init__(self, content: str): self.content = content
    def accept(self, v: IDocumentVisitor) -> str: return v.visit_paragraph(self)

class Link(TextElement):
    def __init__(self, text: str, url: str): self.text, self.url = text, url
    def accept(self, v: IDocumentVisitor) -> str: return v.visit_link(self)

class Image(TextElement):
    def __init__(self, alt_text: str, src: str): self.alt_text, self.src = alt_text, src
    def accept(self, v: IDocumentVisitor) -> str: return v.visit_image(self)

class Heading(TextElement):
    def __init__(self, text: str, level: int = 1):
        if not (1 <= level <= 6): raise ValueError("Level 1-6")
        self.text, self.level = text, level
    def accept(self, v: IDocumentVisitor) -> str: return v.visit_heading(self)

class DocumentMemento:
    def __init__(self, title: str, elements: List[TextElement]):
        self._title, self._elements = title, copy.deepcopy(elements)
    def get_saved(self): return self._title, copy.deepcopy(self._elements)

class DocumentHistory:
    def __init__(self): self._h: List[DocumentMemento] = []
    def push(self, m: DocumentMemento): self._h.append(m)
    def pop(self) -> DocumentMemento:
        if not self._h: raise IndexError("Nothing to undo")
        return self._h.pop()

class Document:
    def __init__(self, title: str): self.title, self.elements = title, []
    def create_memento(self) -> DocumentMemento: return DocumentMemento(self.title, self.elements)
    def restore_memento(self, m: DocumentMemento): self.title, self.elements = m.get_saved()
    def export(self, v: IDocumentVisitor) -> str: return "\n\n".join(e.accept(v) for e in self.elements)
    def add_element(self, el: TextElement): self.elements.append(el)

class DocumentBuilder:
    def __init__(self, title: str): self._doc = Document(title)
    def get_document(self) -> Document: return self._doc
