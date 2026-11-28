import os, tempfile, unittest
from infra.display import IConsoleDisplay
from infra.data import FileStorageRepository
from core.characters import GameEngine
from cli.presenter import GamePresenter, TextPresenter
from cli.commands import CatalogInterpreter, GameInterpreter, TextInterpreter

class MockDisplay(IConsoleDisplay):
    def __init__(self, inputs: list):
        self.inputs, self.messages, self.errors = list(inputs), [], []
    def show_message(self, m: str): self.messages.append(m)
    def show_error(self, e: str): self.errors.append(e)
    def read_input(self, p: str) -> str:
        if not self.inputs: raise EOFError()
        return self.inputs.pop(0)

class TestFullCLISystem(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.storage = FileStorageRepository(self.temp_dir.name)
        self.engine = GameEngine()
        self.engine.setup_demo()

    def tearDown(self): self.temp_dir.cleanup()

    def test_topic1_catalog_image_cache_and_persistence(self):
        inputs = ["create", "Arthur Pendragon", "1", "150", "20", "25", "King", "https://example.com", "info 2", "save", "exit"]
        d = MockDisplay(inputs)
        CatalogInterpreter(d, GamePresenter(d), self.engine, self.storage).run()
        expected_img = os.path.join(self.temp_dir.name, "images", "arthur_pendragon.png")
        self.assertTrue(os.path.exists(expected_img))
        loaded = self.storage.load_characters()
        self.assertEqual(loaded[2].local_image_path, expected_img)

    def test_topic2_combat_save_and_resume(self):
        d1 = MockDisplay(["select 0 1", "start", "attack", "save-game", "exit"])
        GameInterpreter(d1, GamePresenter(d1), self.engine, self.storage).run()
        self.assertLess(self.engine.player2.health, 90)
        fresh = GameEngine()
        d2 = MockDisplay(["load-game", "strategy pyroblast", "attack", "attack", "attack", "attack", "attack", "save-result", "exit"])
        GameInterpreter(d2, GamePresenter(d2), fresh, self.storage).run()
        self.assertIsNotNone(fresh.winner)
        self.assertTrue(os.path.exists(os.path.join(self.temp_dir.name, "game_save.json")))

    def test_topic3_text_editor(self):
        d = MockDisplay(["add-h 1 Chronicle", "add-p Mistake", "undo", "add-p Victory", "export-doc rep.md", "exit"])
        TextInterpreter(d, TextPresenter(d), self.storage).run()
        with open(os.path.join(self.temp_dir.name, "rep.md"), "r", encoding="utf-8") as f: txt = f.read()
        self.assertIn("# CHRONICLE", txt)
        self.assertNotIn("Mistake", txt)

if __name__ == "__main__":
    unittest.main()
