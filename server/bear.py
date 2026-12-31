"""Install memory per connection while preserving the upstream protocol and audio stack."""
import asyncio
import os

os.umask(0o077)
import app
from core import websocket_server
from bear_memory import BearMemory


class BearConnection(websocket_server.ConnectionHandler):
    def _initialize_memory(self):
        # The standard server passes the same provider object to all sockets.
        # Never store a mutable current device ID on that shared object.
        self.memory = BearMemory("data/honeybear.sqlite3", self.device_id)


websocket_server.ConnectionHandler = BearConnection
if __name__ == "__main__":
    asyncio.run(app.main())
