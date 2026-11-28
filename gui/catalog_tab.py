import os, tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from core.characters import GameEngine, Warrior, Mage
from infra.remote import GenshinHttpClient
from infra.data import FileStorageRepository

class CharacterCard(tk.Frame):
    def __init__(self, parent, char, img_ref):
        super().__init__(parent, bd=1, relief="solid", padx=10, pady=8, bg="#f8f9fa")
        self.img_ref = img_ref
        lbl_img = tk.Label(self, image=self.img_ref, bg="#f8f9fa")
        lbl_img.pack(side="left", padx=(0, 12))
        info = tk.Frame(self, bg="#f8f9fa")
        info.pack(side="left", fill="both", expand=True)
        title = f"{char.name}  [{char.__class__.__name__}]"
        tk.Label(info, text=title, font=("Arial", 11, "bold"), bg="#f8f9fa", fg="#1a1a1a").pack(anchor="w")
        stats = f"HP: {char.health}/{char.max_health}   |   ATK: {char.total_attack_power}   |   ARM: {char.total_armor}   |   Strategy: {char.attack_strategy.__class__.__name__}"
        tk.Label(info, text=stats, font=("Arial", 9, "bold"), bg="#f8f9fa", fg="#2b579a").pack(anchor="w", pady=(2, 2))
        tk.Label(info, text=char.description or "No description", font=("Arial", 9), bg="#f8f9fa", fg="#444444", wraplength=480, justify="left").pack(anchor="w")

class CatalogTab(ttk.Frame):
    def __init__(self, parent, engine: GameEngine, storage: FileStorageRepository, on_update_cb=None):
        super().__init__(parent)
        self.engine, self.storage, self.on_update = engine, storage, on_update_cb
        self.http = GenshinHttpClient()
        self._images = []
        self._build_ui()
        self.refresh_cards()

    def _build_ui(self):
        bar = ttk.Frame(self, padding=6)
        bar.pack(fill="x")
        ttk.Button(bar, text="Sync API", command=self.sync_api).pack(side="left", padx=3)
        ttk.Button(bar, text="Create Hero", command=self.create_hero).pack(side="left", padx=3)
        ttk.Button(bar, text="Save Catalog", command=self.save_catalog).pack(side="left", padx=3)
        ttk.Button(bar, text="Load Catalog", command=self.load_catalog).pack(side="left", padx=3)

        container = ttk.Frame(self)
        container.pack(fill="both", expand=True, padx=6, pady=6)
        self.canvas = tk.Canvas(container, bg="#ffffff", highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient="vertical", command=self.canvas.yview)
        self.cards_frame = tk.Frame(self.canvas, bg="#ffffff")
        self.cards_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.cards_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def refresh_cards(self):
        for w in self.cards_frame.winfo_children(): w.destroy()
        self._images.clear()
        for char in self.engine.characters:
            if not char.local_image_path or not os.path.exists(char.local_image_path):
                char.local_image_path = self.http.download_and_cache_image(char.name, char.image_url, self.storage.images_dir)
            try:
                img = tk.PhotoImage(file=char.local_image_path)
                if img.width() > 96: img = img.subsample(max(1, img.width() // 64))
            except Exception:
                img = tk.PhotoImage(width=64, height=64)
            self._images.append(img)
            card = CharacterCard(self.cards_frame, char, img)
            card.pack(fill="x", padx=6, pady=4)
        if self.on_update: self.on_update()

    def sync_api(self):
        ids = self.http.fetch_character_list()[:4]
        existing = {c.name for c in self.engine.characters}
        added = 0
        for cid in ids:
            data = self.http.fetch_character_details(cid)
            name = data.get("name", cid.capitalize())
            if name in existing: continue
            st = self.http.generate_stats_by_rarity(data.get("rarity", 4))
            url = f"https://jmp.blue{cid.lower()}/icon-big"
            cached = self.http.download_and_cache_image(name, url, self.storage.images_dir)
            cls = Warrior if data.get("weapon") in ["Sword", "Claymore", "Polearm"] else Mage
            self.engine.add_character(cls(name, st["hp"], st["armor"], st["attack"], data.get("description", ""), image_url=url, local_image_path=cached))
            added += 1
        self.refresh_cards()
        messagebox.showinfo("Sync Complete", f"Added {added} new characters!")

    def create_hero(self):
        name = simpledialog.askstring("New Hero", "Enter character name:")
        if not name: return
        role = simpledialog.askstring("Class", "Enter class (Warrior or Mage):", initialvalue="Warrior")
        hp = simpledialog.askinteger("HP", "Enter Max HP:", initialvalue=110) or 110
        arm = simpledialog.askinteger("Armor", "Enter Armor:", initialvalue=12) or 12
        atk = simpledialog.askinteger("Attack", "Enter Attack Power:", initialvalue=18) or 18
        desc = simpledialog.askstring("Bio", "Short description:", initialvalue="Custom GUI Hero") or "Custom GUI Hero"
        cached = self.http.download_and_cache_image(name, "", self.storage.images_dir)
        cls = Mage if (role and role.lower().startswith("m")) else Warrior
        self.engine.add_character(cls(name, hp, arm, atk, desc, local_image_path=cached))
        self.refresh_cards()

    def save_catalog(self):
        p = self.storage.save_characters(self.engine.characters)
        messagebox.showinfo("Saved", f"Catalog saved to {p}")

    def load_catalog(self):
        try:
            self.engine.characters = self.storage.load_characters()
            self.refresh_cards()
            messagebox.showinfo("Loaded", "Catalog loaded from storage!")
        except Exception as e: messagebox.showerror("Error", str(e))
