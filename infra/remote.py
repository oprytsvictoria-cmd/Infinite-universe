import os, zlib, struct, urllib.request, json, random
from typing import Dict, Any, List

def make_colored_png(seed_text: str, size: int = 64) -> bytes:
    h = sum(ord(c) for c in seed_text)
    r, g, b = (h * 53) % 200 + 40, (h * 97) % 200 + 40, (h * 151) % 200 + 40
    raw = b"".join(b"\x00" + bytes([r, g, b, 255]) * size for _ in range(size))
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")

class GenshinHttpClient:
    BASE_URL = "https://jmp.blue"
    def _fetch_json(self, ep: str) -> Any:
        try:
            req = urllib.request.Request(f"{self.BASE_URL}/{ep}", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=3) as r: return json.loads(r.read().decode("utf-8"))
        except Exception: return self._fallback(ep)
    def fetch_character_list(self) -> List[str]: return self._fetch_json("characters")
    def fetch_character_details(self, cid: str) -> Dict[str, Any]: return self._fetch_json(f"characters/{cid.lower()}")
    def download_and_cache_image(self, name: str, url: str, cache_dir: str = "storage/images") -> str:
        os.makedirs(cache_dir, exist_ok=True)
        path = os.path.join(cache_dir, f"{name.lower().replace(' ', '_')}.png")
        if os.path.exists(path) and os.path.getsize(path) > 100: return path
        try:
            if url and url.startswith("http") and "example.com" not in url:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=3) as r, open(path, "wb") as f: f.write(r.read())
                return path
        except Exception: pass
        with open(path, "wb") as f: f.write(make_colored_png(name, 64))
        return path
    @staticmethod
    def generate_stats_by_rarity(rarity: int) -> Dict[str, int]:
        return {"hp": random.randint(110, 160), "armor": random.randint(12, 20), "attack": random.randint(18, 26)} if rarity == 5 else {"hp": random.randint(80, 110), "armor": random.randint(6, 12), "attack": random.randint(10, 17)}
    def _fallback(self, ep: str) -> Any:
        if ep == "characters": return ["albedo", "diluc", "kaeya"]
        n = ep.split("/")[-1].capitalize()
        return {"name": n, "rarity": 5 if n in ["Albedo", "Diluc"] else 4, "weapon": "Sword", "description": f"Hero {n} from Teyvat.", "skillTalents": [{"name": "Strike", "description": "Attack"}]}
