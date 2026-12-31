"""Explicit device notes. No transcripts, embeddings, or audio are retained here."""
import asyncio
import hashlib
import json
import re
import sqlite3
from contextlib import closing


def spoken(query):
    if query.startswith("{"):
        try:
            data = json.loads(query)
            query = data.get("content", data.get("text", "")) if isinstance(data, dict) else ""
        except ValueError:
            return ""
    return str(query).strip(" ，。！!,.?？")


class BearMemory:
    def __init__(self, path, device):
        self.path = path
        self.key = hashlib.sha256(device.lower().encode()).hexdigest() if device else None

    async def save_memory(self, msgs, session_id=None):
        # Writes are immediate. Replaying history here could undo a deletion.
        return None

    async def query_memory(self, query):
        if not self.key:
            return ""
        return await asyncio.to_thread(self.lookup, spoken(query))

    def lookup(self, text):
        with closing(sqlite3.connect(self.path, timeout=3)) as db, db:
            db.execute("PRAGMA secure_delete=ON")
            db.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, device TEXT,"
                       " note TEXT, UNIQUE(device,note))")
            if re.fullmatch(r"(?:请)?(?:忘掉|清除|忘记)(?:我的)?所有记忆", text):
                db.execute("DELETE FROM notes WHERE device=?", (self.key,))
                return "已清除本设备全部持久记忆。"
            match = re.match(r"^(?:请|帮我|请帮我)?记住[，,：:\s]*(.+)$", text)
            if match:
                note = match[1].strip()
                if len(note) > 100 or re.search(r"密码|地址|身份证|密钥|验证码|\d{7}|[<>\\]", note):
                    return "本次未保存，请只记录简短的非敏感偏好。"
                db.execute("INSERT OR REPLACE INTO notes(device,note) VALUES (?,?)", (self.key, note))
                db.execute("DELETE FROM notes WHERE device=? AND id NOT IN "
                           "(SELECT id FROM notes WHERE device=? ORDER BY id DESC LIMIT 30)",
                           (self.key, self.key))
            rows = db.execute("SELECT note FROM notes WHERE device=? ORDER BY id DESC", (self.key,))
            pairs = {text[i:i+2] for i in range(len(text)-1)}
            ranked = sorted((r[0] for r in rows), key=lambda s: -sum(p in s for p in pairs))
            return "\n".join("偏好记录：" + s for s in ranked[:6])
