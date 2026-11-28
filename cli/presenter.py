from core.text import Document, IDocumentVisitor, MarkdownExportVisitor
from core.characters import GameEngine, IGameObserver
from infra.display import IConsoleDisplay

class TextPresenter:
    def __init__(self, display: IConsoleDisplay): self._display = display
    def present_whole_document(self, doc: Document, visitor: IDocumentVisitor = None) -> None:
        v = visitor or MarkdownExportVisitor()
        self._display.show_message(f"=== {doc.title} ===\n" + doc.export(v))

class GamePresenter(IGameObserver):
    def __init__(self, display: IConsoleDisplay): self._display = display
    def on_game_event(self, et: str, msg: str) -> None: self._display.show_message(f"[{et}] {msg}")
    def present_objects(self, engine: GameEngine, mode: str) -> None:
        if mode == "char":
            for i, c in enumerate(engine.characters):
                self._display.show_message(f"[{i}] {c.name} ({c.__class__.__name__}) HP:{c.health}/{c.max_health}")
