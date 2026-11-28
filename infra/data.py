import os, json
from abc import ABC, abstractmethod
from typing import Dict, Any, List
from core.characters import Character

class ISerializer(ABC):
    @abstractmethod
    def serialize(self, data: Any) -> str: pass
    @abstractmethod
    def deserialize(self, raw_data: str) -> Any: pass

class JSONDataMapper(ISerializer):
    def serialize(self, data: Any) -> str: return json.dumps(data, indent=4, ensure_ascii=False)
    def deserialize(self, raw_data: str) -> Any: return json.loads(raw_data)

class FileStorageRepository:
    def __init__(self, storage_dir: str = "storage", serializer: ISerializer = None):
        self._storage_dir = storage_dir
        self._serializer = serializer or JSONDataMapper()
        os.makedirs(self._storage_dir, exist_ok=True)
    @property
    def images_dir(self) -> str:
        p = os.path.join(self._storage_dir, "images")
        os.makedirs(p, exist_ok=True)
        return p
    def save_characters(self, chars: List[Character], fn: str = "characters.json") -> str:
        p = os.path.join(self._storage_dir, fn)
        with open(p, "w", encoding="utf-8") as f: f.write(self._serializer.serialize([c.to_dict() for c in chars]))
        return p
    def load_characters(self, fn: str = "characters.json") -> List[Character]:
        p = os.path.join(self._storage_dir, fn)
        with open(p, "r", encoding="utf-8") as f: return [Character.from_dict(i) for i in self._serializer.deserialize(f.read())]
    def save_game_state(self, state: Dict[str, Any], fn: str = "game_save.json") -> str:
        p = os.path.join(self._storage_dir, fn)
        with open(p, "w", encoding="utf-8") as f: f.write(self._serializer.serialize(state))
        return p
    def load_game_state(self, fn: str = "game_save.json") -> Dict[str, Any]:
        p = os.path.join(self._storage_dir, fn)
        with open(p, "r", encoding="utf-8") as f: return self._serializer.deserialize(f.read())
    def save_match_result(self, summary: Dict[str, Any], fn: str = "game_results.json") -> str:
        p = os.path.join(self._storage_dir, fn)
        h = self._serializer.deserialize(open(p, "r", encoding="utf-8").read()) if os.path.exists(p) else []
        h.append(summary)
        with open(p, "w", encoding="utf-8") as f: f.write(self._serializer.serialize(h))
        return p
    def save_text_document(self, content: str, fn: str) -> str:
        p = os.path.join(self._storage_dir, fn)
        with open(p, "w", encoding="utf-8") as f: f.write(content)
        return p
