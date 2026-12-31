import unittest
import tempfile
from pathlib import Path
from server.memory import BearMemory, spoken


class MemoryTest(unittest.IsolatedAsyncioTestCase):
    async def test_isolation_and_delete(self):
        with tempfile.TemporaryDirectory() as root:
            db = Path(root) / "test.db"
            a, b = BearMemory(db, "A"), BearMemory(db, "B")
            await a.query_memory('{"content":"请记住，我爱看星星。"}')
            self.assertIn("星星", await BearMemory(db, "a").query_memory("我喜欢什么"))
            self.assertFalse(await b.query_memory("星星"))
            await a.query_memory("忘掉所有记忆。")
            await a.query_memory("记住密码是abcd")
            self.assertFalse(await a.query_memory("还记得吗"))

    def test_limit(self):
        with tempfile.TemporaryDirectory() as root:
            a = BearMemory(Path(root) / "test.db", "bear")
            for i in range(32):
                a.lookup("记住喜好" + str(i))
            self.assertEqual(len(a.lookup("喜好").splitlines()), 6)
            self.assertEqual(spoken("记住，星星。"), "记住，星星")
