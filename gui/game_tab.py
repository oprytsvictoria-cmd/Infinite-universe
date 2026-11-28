import os, tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter.scrolledtext import ScrolledText
from core.characters import GameEngine, IGameObserver, MeleeAttackStrategy, ShieldSlamStrategy, PyroblastAttackStrategy
from infra.data import FileStorageRepository

class GameTab(ttk.Frame, IGameObserver):
    def __init__(self, parent, engine: GameEngine, storage: FileStorageRepository, on_sync_catalog=None):
        super().__init__(parent)
        self.engine, self.storage, self.on_sync_catalog = engine, storage, on_sync_catalog
        self.engine.events.subscribe(self)
        self._build_ui()
        self.refresh_roster()

    def _build_ui(self):
        top = ttk.LabelFrame(self, text="Match Setup & Fighters", padding=6)
        top.pack(fill="x", padx=8, pady=4)
        ttk.Label(top, text="Player 1:").pack(side="left", padx=4)
        self.p1_var = tk.StringVar()
        self.p1_cb = ttk.Combobox(top, textvariable=self.p1_var, state="readonly", width=22)
        self.p1_cb.pack(side="left", padx=4)
        ttk.Label(top, text="Player 2:").pack(side="left", padx=4)
        self.p2_var = tk.StringVar()
        self.p2_cb = ttk.Combobox(top, textvariable=self.p2_var, state="readonly", width=22)
        self.p2_cb.pack(side="left", padx=4)
        ttk.Button(top, text="Start Match", command=self.start_match).pack(side="left", padx=8)

        act = ttk.LabelFrame(self, text="Combat Actions & Strategy", padding=6)
        act.pack(fill="x", padx=8, pady=4)
        ttk.Button(act, text="Attack!", command=self.do_attack).pack(side="left", padx=4)
        ttk.Label(act, text="Strategy:").pack(side="left", padx=(12, 4))
        self.strat_var = tk.StringVar(value="melee")
        for s in ["melee", "shield", "pyroblast"]:
            ttk.Radiobutton(act, text=s.capitalize(), variable=self.strat_var, value=s, command=self.change_strategy).pack(side="left", padx=3)

        sav = ttk.LabelFrame(self, text="Game Saves (Save / Load State)", padding=6)
        sav.pack(fill="x", padx=8, pady=4)
        ttk.Button(sav, text="Quick Save (game_save.json)", command=self.quick_save).pack(side="left", padx=4)
        ttk.Button(sav, text="Load Last Save", command=self.quick_load).pack(side="left", padx=4)
        ttk.Button(sav, text="Save As...", command=self.save_as).pack(side="left", padx=4)
        ttk.Button(sav, text="Select & Load Save File...", command=self.load_from_file).pack(side="left", padx=4)

        self.status_lbl = ttk.Label(self, text="Status: Select fighters and click 'Start Match'", font=("Arial", 10, "bold"))
        self.status_lbl.pack(fill="x", padx=10, pady=2)

        self.console = ScrolledText(self, height=16, state="disabled", bg="#1e1e1e", fg="#d4d4d4", font=("Consolas", 10))
        self.console.pack(fill="both", expand=True, padx=8, pady=6)

    def log(self, text: str):
        self.console.configure(state="normal")
        self.console.insert("end", text + "\n")
        self.console.see("end")
        self.console.configure(state="disabled")

    def on_game_event(self, event_type: str, message: str) -> None:
        self.log(f"[{event_type}] {message}")

    def refresh_roster(self):
        names = [f"{i}: {c.name}" for i, c in enumerate(self.engine.characters)]
        self.p1_cb["values"] = names
        self.p2_cb["values"] = names
        if len(names) >= 2:
            if not self.p1_var.get(): self.p1_cb.current(0)
            if not self.p2_var.get(): self.p2_cb.current(1)

    def update_status(self):
        e = self.engine
        if not e.player1 or not e.player2: return
        turn_name = e.player1.name if e.active_turn == 1 else e.player2.name
        state = f"Winner: {e.winner}" if e.winner else f"Turn: {turn_name}"
        self.status_lbl.config(text=f"P1: {e.player1.name} ({e.player1.health}/{e.player1.max_health} HP)  vs  P2: {e.player2.name} ({e.player2.health}/{e.player2.max_health} HP)  |  {state}")

    def start_match(self):
        try:
            i1 = int(self.p1_var.get().split(":")[0])
            i2 = int(self.p2_var.get().split(":")[0])
            self.engine.select_fighters(i1, i2)
            self.engine.start_game()
            self.log(f"=== MATCH STARTED: {self.engine.player1.name} vs {self.engine.player2.name} ===")
            self.update_status()
        except Exception as e: messagebox.showerror("Match Error", str(e))

    def do_attack(self):
        try:
            self.engine.execute_turn_attack()
            self.update_status()
            if self.engine.winner:
                self.storage.save_match_result(self.engine.get_match_summary())
                messagebox.showinfo("Game Over", f"Winner: {self.engine.winner}!")
        except Exception as e: messagebox.showwarning("Combat", str(e))

    def change_strategy(self):
        if not self.engine.game_started: return
        fighter = self.engine.player1 if self.engine.active_turn == 1 else self.engine.player2
        m = {"melee": MeleeAttackStrategy(), "shield": ShieldSlamStrategy(), "pyroblast": PyroblastAttackStrategy()}
        fighter.set_attack_strategy(m[self.strat_var.get()])
        self.log(f"[STRATEGY] {fighter.name} switched to {self.strat_var.get().upper()}")

    def quick_save(self):
        try:
            p = self.storage.save_game_state(self.engine.export_game_state())
            self.log(f"[SAVE] Game state saved to {p}")
        except Exception as e: messagebox.showerror("Save Error", str(e))

    def quick_load(self):
        try:
            st = self.storage.load_game_state()
            self._apply_loaded_state(st, "storage/game_save.json")
        except Exception as e: messagebox.showerror("Load Error", str(e))

    def save_as(self):
        try:
            st = self.engine.export_game_state()
            fp = filedialog.asksaveasfilename(initialdir="storage", defaultextension=".json", filetypes=[("JSON Save", "*.json")])
            if fp:
                self.storage.save_game_state(st, os.path.basename(fp))
                self.log(f"[SAVE] Game saved to {os.path.basename(fp)}")
        except Exception as e: messagebox.showerror("Save Error", str(e))

    def load_from_file(self):
        fp = filedialog.askopenfilename(initialdir="storage", filetypes=[("JSON Save", "*.json")])
        if not fp: return
        try:
            st = self.storage.load_game_state(os.path.basename(fp))
            self._apply_loaded_state(st, os.path.basename(fp))
        except Exception as e: messagebox.showerror("Load Error", str(e))

    def _apply_loaded_state(self, st: dict, label: str):
        self.engine.import_game_state(st)
        self.refresh_roster()
        if self.on_sync_catalog: self.on_sync_catalog()
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        for line in self.engine.battle_log: self.console.insert("end", line + "\n")
        self.console.configure(state="disabled")
        self.update_status()
        self.log(f"[LOAD] Restored game from {label}")
