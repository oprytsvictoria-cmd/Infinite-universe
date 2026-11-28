from abc import ABC, abstractmethod
from typing import Dict, List
from core.text import DocumentBuilder, Heading, Paragraph, Image, DocumentHistory, MarkdownExportVisitor, PlainTextExportVisitor
from core.characters import GameEngine, Warrior, Mage, MeleeAttackStrategy, ShieldSlamStrategy, PyroblastAttackStrategy
from infra.remote import GenshinHttpClient
from infra.data import FileStorageRepository

class Command(ABC):
    @abstractmethod
    def execute(self, args: List[str]) -> None: pass
    @abstractmethod
    def get_help(self) -> str: pass

class Interpreter(ABC):
    def __init__(self, display):
        self._commands: Dict[str, Command] = {}
        self._running, self.display = True, display
    def register_command(self, name: str, cmd: Command): self._commands[name] = cmd
    def run(self):
        self.show_welcome()
        while self._running:
            try:
                line = self.display.read_input("> ")
                if not line: continue
                parts = line.split()
                cmd, args = parts[0].lower(), parts[1:]
                if cmd in ["exit", "quit", "back"]: break
                elif cmd == "help": self.show_help()
                elif cmd in self._commands: self._commands[cmd].execute(args)
                else: self.display.show_message(f"Unknown: {cmd}")
            except Exception as e: self.display.show_error(str(e))
    def show_help(self):
        for k, v in self._commands.items(): self.display.show_message(f"{k}: {v.get_help()}")
    @abstractmethod
    def show_welcome(self): pass

class CatalogInterpreter(Interpreter):
    def __init__(self, display, presenter, engine: GameEngine, storage: FileStorageRepository):
        super().__init__(display)
        self.presenter, self.engine, self.storage = presenter, engine, storage
        self.http_client = GenshinHttpClient()
        self.register_command("list", ListCatalogCommand(self))
        self.register_command("sync", SyncApiCatalogCommand(self))
        self.register_command("info", CharInfoCommand(self))
        self.register_command("create", CreateCharDialogCommand(self))
        self.register_command("save", SaveCatalogCommand(self))
        self.register_command("load", LoadCatalogCommand(self))
    def show_welcome(self): self.display.show_message("=== CATALOG MODE ===")

class ListCatalogCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "List characters"
    def execute(self, args): self.cli.presenter.present_objects(self.cli.engine, "char")

class SyncApiCatalogCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Sync API & cache portraits"
    def execute(self, args):
        ids = self.cli.http_client.fetch_character_list()[:3]
        existing = {c.name for c in self.cli.engine.characters}
        for cid in ids:
            data = self.cli.http_client.fetch_character_details(cid)
            name = data.get("name", cid.capitalize())
            if name in existing: continue
            st = self.cli.http_client.generate_stats_by_rarity(data.get("rarity", 4))
            url = f"https://jmp.blue{cid.lower()}/icon-big"
            cached = self.cli.http_client.download_and_cache_image(name, url, self.cli.storage.images_dir)
            cls = Warrior if data.get("weapon") in ["Sword", "Claymore", "Polearm"] else Mage
            self.cli.engine.add_character(cls(name, st["hp"], st["armor"], st["attack"], data.get("description", ""), image_url=url, local_image_path=cached))

class CharInfoCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "info <id>"
    def execute(self, args):
        c = self.cli.engine.characters[int(args[0])]
        if not c.local_image_path: c.local_image_path = self.cli.http_client.download_and_cache_image(c.name, c.image_url, self.cli.storage.images_dir)
        self.cli.display.show_message(f"{c.name} | URL: {c.image_url} | Cache: {c.local_image_path}")

class CreateCharDialogCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Create character"
    def execute(self, args):
        d = self.cli.display
        name = d.read_input("Name: ").strip()
        role = d.read_input("Class (1-Warrior, 2-Mage): ").strip()
        hp = int(d.read_input("HP: ").strip() or "100")
        arm = int(d.read_input("ARM: ").strip() or "10")
        atk = int(d.read_input("ATK: ").strip() or "15")
        desc = d.read_input("Desc: ").strip() or "Hero"
        url = d.read_input("URL: ").strip()
        cached = self.cli.http_client.download_and_cache_image(name, url, self.cli.storage.images_dir)
        cls = Mage if role == "2" else Warrior
        self.cli.engine.add_character(cls(name, hp, arm, atk, desc, image_url=url, local_image_path=cached))

class SaveCatalogCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Save catalog"
    def execute(self, args): self.cli.storage.save_characters(self.cli.engine.characters)

class LoadCatalogCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Load catalog"
    def execute(self, args): self.cli.engine.characters = self.cli.storage.load_characters()

class GameInterpreter(Interpreter):
    def __init__(self, display, presenter, engine: GameEngine, storage: FileStorageRepository):
        super().__init__(display)
        self.presenter, self.engine, self.storage = presenter, engine, storage
        self.engine.events.subscribe(self.presenter)
        self.register_command("roster", RosterCommand(self))
        self.register_command("select", SelectFightersCommand(self))
        self.register_command("start", StartMatchCommand(self))
        self.register_command("attack", TurnAttackCommand(self))
        self.register_command("strategy", SwitchTurnStrategyCommand(self))
        self.register_command("status", MatchStatusCommand(self))
        self.register_command("save-game", SaveGameStateCommand(self))
        self.register_command("load-game", LoadGameStateCommand(self))
        self.register_command("save-result", SaveMatchResultCommand(self))
    def show_welcome(self): self.display.show_message("=== COMBAT MODE ===")

class RosterCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Roster"
    def execute(self, args): self.cli.presenter.present_objects(self.cli.engine, "char")

class SelectFightersCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "select <p1> <p2>"
    def execute(self, args): self.cli.engine.select_fighters(int(args[0]), int(args[1]))

class StartMatchCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Start"
    def execute(self, args): self.cli.engine.start_game()

class TurnAttackCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Attack"
    def execute(self, args): self.cli.engine.execute_turn_attack()

class SwitchTurnStrategyCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "strategy <melee|shield|pyroblast>"
    def execute(self, args):
        f = self.cli.engine.player1 if self.cli.engine.active_turn == 1 else self.cli.engine.player2
        m = {"melee": MeleeAttackStrategy(), "shield": ShieldSlamStrategy(), "pyroblast": PyroblastAttackStrategy()}
        f.set_attack_strategy(m[args[0].lower()])

class MatchStatusCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Status"
    def execute(self, args):
        e = self.cli.engine
        if e.player1 and e.player2: self.cli.display.show_message(f"P1:{e.player1.health} P2:{e.player2.health}")

class SaveGameStateCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Save game state"
    def execute(self, args): self.cli.storage.save_game_state(self.cli.engine.export_game_state())

class LoadGameStateCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Load game state"
    def execute(self, args): self.cli.engine.import_game_state(self.cli.storage.load_game_state())

class SaveMatchResultCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "Save match result"
    def execute(self, args): self.cli.storage.save_match_result(self.cli.engine.get_match_summary())

class TextInterpreter(Interpreter):
    def __init__(self, display, presenter, storage: FileStorageRepository):
        super().__init__(display)
        self.presenter, self.storage = presenter, storage
        self.doc = DocumentBuilder("RPG Chronicle").get_document()
        self.history = DocumentHistory()
        self.register_command("add-h", AddHeadingCommand(self))
        self.register_command("add-p", AddParagraphCommand(self))
        self.register_command("add-img", AddImageCommand(self))
        self.register_command("undo", UndoTextCommand(self))
        self.register_command("render", RenderTextCommand(self))
        self.register_command("export-doc", ExportTextCommand(self))
    def show_welcome(self): self.display.show_message("=== TEXT MODE ===")

class AddHeadingCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "add-h <lvl> <text>"
    def execute(self, args):
        self.cli.history.push(self.cli.doc.create_memento())
        self.cli.doc.add_element(Heading(" ".join(args[1:]), int(args[0])))

class AddParagraphCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "add-p <text>"
    def execute(self, args):
        self.cli.history.push(self.cli.doc.create_memento())
        self.cli.doc.add_element(Paragraph(" ".join(args)))

class AddImageCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "add-img <alt> <url>"
    def execute(self, args):
        self.cli.history.push(self.cli.doc.create_memento())
        self.cli.doc.add_element(Image(args[0], args[1]))

class UndoTextCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "undo"
    def execute(self, args): self.cli.doc.restore_memento(self.cli.history.pop())

class RenderTextCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "render [md|plain]"
    def execute(self, args):
        v = PlainTextExportVisitor() if (args and args[0] == "plain") else MarkdownExportVisitor()
        self.cli.presenter.present_whole_document(self.cli.doc, v)

class ExportTextCommand(Command):
    def __init__(self, cli): self.cli = cli
    def get_help(self): return "export-doc <fn>"
    def execute(self, args):
        fn = args[0] if args else "chronicle.md"
        self.cli.storage.save_text_document(self.cli.doc.export(MarkdownExportVisitor()), fn)
