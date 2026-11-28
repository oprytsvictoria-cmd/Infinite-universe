from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any

class Item:
    def __init__(self, name: str, bonus: int = 0): self.name, self.bonus = name, bonus
class Weapon(Item): pass
class Armor(Item): pass

class CombatMath:
    @staticmethod
    def calculate_damage(atk: int, arm: int) -> int: return max(1, atk - arm)
    @staticmethod
    def calculate_shield_slam(atk: int, arm: int) -> int: return atk + (arm // 2)
    @staticmethod
    def calculate_pyroblast(atk: int): return atk * 2, (atk * 2) // 3

class IAttackStrategy(ABC):
    @abstractmethod
    def execute_attack(self, attacker: 'Character', target: 'Character') -> str: pass

class MeleeAttackStrategy(IAttackStrategy):
    def execute_attack(self, a: 'Character', t: 'Character') -> str:
        dmg = CombatMath.calculate_damage(a.total_attack_power, t.total_armor)
        t.health -= dmg
        return f"[MELEE] {a.name} hits {t.name} for {dmg}!"

class ShieldSlamStrategy(IAttackStrategy):
    def execute_attack(self, a: 'Character', t: 'Character') -> str:
        raw = CombatMath.calculate_shield_slam(a.total_attack_power, a.total_armor)
        dmg = max(1, raw - t.total_armor)
        t.health -= dmg
        return f"[SHIELD] {a.name} slams {t.name} for {dmg}!"

class PyroblastAttackStrategy(IAttackStrategy):
    def execute_attack(self, a: 'Character', t: 'Character') -> str:
        dmg, rec = CombatMath.calculate_pyroblast(a.total_attack_power)
        t.health -= dmg; a.health -= rec
        return f"[MAGIC] {a.name} blasts {t.name} for {dmg} (recoil {rec})!"

class IGameObserver(ABC):
    @abstractmethod
    def on_game_event(self, event_type: str, message: str) -> None: pass

class GameEventManager:
    def __init__(self): self._obs: List[IGameObserver] = []
    def subscribe(self, o: IGameObserver):
        if o not in self._obs: self._obs.append(o)
    def notify(self, et: str, msg: str):
        for o in self._obs: o.on_game_event(et, msg)

class Character(ABC):
    def __init__(self, name: str, health: int, armor: int, attack_power: int, description: str = "", abilities: list = None, image_url: str = "", attack_strategy: IAttackStrategy = None, local_image_path: str = "", current_health: int = None):
        self.name, self.max_health = name, health
        self._health = health if current_health is None else max(0, min(current_health, health))
        self._armor, self._atk = armor, attack_power
        self.description, self.abilities = description, abilities or []
        self.image_url = image_url or f"https://jmp.blue{name.lower().replace(' ', '-')}/icon-big"
        self.local_image_path = local_image_path
        self._weapon = self._armor_gear = None
        self.attack_strategy = attack_strategy or MeleeAttackStrategy()
    @property
    def health(self) -> int: return self._health
    @health.setter
    def health(self, val: int): self._health = max(0, min(val, self.max_health))
    @property
    def total_attack_power(self) -> int: return self._atk + (self._weapon.bonus if self._weapon else 0)
    @property
    def total_armor(self) -> int: return self._armor + (self._armor_gear.bonus if self._armor_gear else 0)
    def set_attack_strategy(self, s: IAttackStrategy): self.attack_strategy = s
    def reset_health(self): self._health = self.max_health
    def attack(self, target: 'Character') -> str: return self.attack_strategy.execute_attack(self, target)
    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "class": self.__class__.__name__, "max_health": self.max_health, "current_health": self._health, "armor": self._armor, "attack_power": self._atk, "description": self.description, "image_url": self.image_url, "local_image_path": self.local_image_path, "strategy": self.attack_strategy.__class__.__name__, "abilities": self.abilities}
    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> 'Character':
        c_cls = Mage if d.get("class") == "Mage" else Warrior
        s_map = {"MeleeAttackStrategy": MeleeAttackStrategy, "ShieldSlamStrategy": ShieldSlamStrategy, "PyroblastAttackStrategy": PyroblastAttackStrategy}
        c = c_cls(d["name"], d["max_health"], d["armor"], d["attack_power"], d.get("description", ""), d.get("abilities", []), d.get("image_url", ""), local_image_path=d.get("local_image_path", ""), current_health=d.get("current_health"))
        if d.get("strategy") in s_map: c.set_attack_strategy(s_map[d["strategy"]]())
        return c

class Warrior(Character):
    def __init__(self, name, health, armor, attack_power, description="", abilities=None, image_url="", local_image_path="", current_health=None):
        super().__init__(name, health, armor, attack_power, description, abilities, image_url, MeleeAttackStrategy(), local_image_path, current_health)

class Mage(Character):
    def __init__(self, name, health, armor, attack_power, description="", abilities=None, image_url="", local_image_path="", current_health=None):
        super().__init__(name, health, armor, attack_power, description, abilities, image_url, PyroblastAttackStrategy(), local_image_path, current_health)

class GameEngine:
    def __init__(self):
        self.characters: List[Character] = []
        self.events = GameEventManager()
        self.player1 = self.player2 = self.winner = None
        self.active_turn, self.game_started, self.battle_log = 1, False, []
    def add_character(self, c: Character) -> int:
        self.characters.append(c)
        self.events.notify("CATALOG", f"Added [{len(self.characters)-1}] {c.name}")
        return len(self.characters) - 1
    def select_fighters(self, i1: int, i2: int):
        if i1 == i2: raise ValueError("Select different fighters")
        self.player1, self.player2 = self.characters[i1], self.characters[i2]
        self.game_started, self.winner = False, None
    def start_game(self):
        if not self.player1 or not self.player2: raise ValueError("Select fighters first")
        self.player1.reset_health(); self.player2.reset_health()
        self.active_turn, self.game_started, self.winner = 1, True, None
        self.battle_log = [f"Start: {self.player1.name} vs {self.player2.name}"]
    def execute_turn_attack(self) -> str:
        if not self.game_started or self.winner: raise RuntimeError("No active match")
        att = self.player1 if self.active_turn == 1 else self.player2
        dfn = self.player2 if self.active_turn == 1 else self.player1
        log = att.attack(dfn); self.battle_log.append(log); self.events.notify("COMBAT", log)
        if dfn.health <= 0: self.winner, self.game_started = att.name, False
        elif att.health <= 0: self.winner, self.game_started = dfn.name, False
        else: self.active_turn = 2 if self.active_turn == 1 else 1
        return log
    def get_match_summary(self) -> Dict[str, Any]:
        return {"player1": self.player1.name if self.player1 else None, "player2": self.player2.name if self.player2 else None, "winner": self.winner, "battle_log": self.battle_log}
    def export_game_state(self) -> Dict[str, Any]:
        if not self.player1 or not self.player2: raise ValueError("No fighters selected")
        return {"player1": self.player1.to_dict(), "player2": self.player2.to_dict(), "active_turn": self.active_turn, "game_started": self.game_started, "winner": self.winner, "battle_log": list(self.battle_log), "catalog": [c.to_dict() for c in self.characters]}
    def import_game_state(self, st: Dict[str, Any]):
        if st.get("catalog"): self.characters = [Character.from_dict(c) for c in st["catalog"]]
        p1, p2 = st["player1"], st["player2"]
        self.player1 = next((c for c in self.characters if c.name == p1["name"]), Character.from_dict(p1))
        self.player2 = next((c for c in self.characters if c.name == p2["name"]), Character.from_dict(p2))
        self.player1.health, self.player2.health = p1["current_health"], p2["current_health"]
        s_map = {"MeleeAttackStrategy": MeleeAttackStrategy(), "ShieldSlamStrategy": ShieldSlamStrategy(), "PyroblastAttackStrategy": PyroblastAttackStrategy()}
        if p1.get("strategy") in s_map: self.player1.set_attack_strategy(s_map[p1["strategy"]])
        if p2.get("strategy") in s_map: self.player2.set_attack_strategy(s_map[p2["strategy"]])
        self.active_turn, self.game_started, self.winner = st.get("active_turn", 1), st.get("game_started", False), st.get("winner")
        self.battle_log = list(st.get("battle_log", []))
    def setup_demo(self):
        if not self.characters:
            self.characters.extend([Warrior("Thorin Ironshield", 120, 15, 18, "Defender", image_url="https://example.com"), Mage("Jaina Spellweaver", 90, 6, 22, "Pyromancer", image_url="https://example.com")])
