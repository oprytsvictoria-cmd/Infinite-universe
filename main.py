from infra.display import StandardConsoleDisplay
from infra.data import FileStorageRepository
from cli.presenter import TextPresenter, GamePresenter
from cli.commands import CatalogInterpreter, GameInterpreter, TextInterpreter
from core.characters import GameEngine

def main():
    display = StandardConsoleDisplay()
    storage = FileStorageRepository("storage")
    tp, gp = TextPresenter(display), GamePresenter(display)
    engine = GameEngine()
    engine.setup_demo()
    while True:
        display.show_message("\n1. Catalog | 2. Combat Game | 3. Lore Editor | 0. Exit")
        c = display.read_input("Select (0-3): ").strip()
        if c == "1": CatalogInterpreter(display, gp, engine, storage).run()
        elif c == "2": GameInterpreter(display, gp, engine, storage).run()
        elif c == "3": TextInterpreter(display, tp, storage).run()
        elif c == "0": break
        else: display.show_error("Invalid option")

if __name__ == "__main__":
    main()
