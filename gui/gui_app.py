import tkinter as tk
from tkinter import ttk
from core.characters import GameEngine
from infra.data import FileStorageRepository
from gui.catalog_tab import CatalogTab
from gui.game_tab import GameTab


class RPGDesktopApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RPG Character Catalog & Text Combat Engine (GUI)")
        self.geometry("760x580")
        self.storage = FileStorageRepository("storage")
        self.engine = GameEngine()
        self.engine.setup_demo()

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=6, pady=6)

        self.game_tab = GameTab(notebook, self.engine, self.storage)
        self.catalog_tab = CatalogTab(
            notebook,
            self.engine,
            self.storage,
            on_update_cb=self.game_tab.refresh_roster
        )
        self.game_tab.on_sync_catalog = self.catalog_tab.refresh_cards

        notebook.add(self.catalog_tab, text="1. Character Catalog (Cards)")
        notebook.add(self.game_tab, text="2. Text Combat Game")


if __name__ == "__main__":
    app = RPGDesktopApp()
    app.mainloop()
