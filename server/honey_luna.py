"""Xiaozhi LLM provider. No HTTP listener or model credentials in the container."""
import json
import re
import socket
import time

from core.providers.llm.base import LLMProviderBase

MODEL = "gpt-6-luna"
SOCKET = "/run/honeybear/luna.sock"


def history(dialogue):
    # Avoid forwarding upstream tool descriptions, network metadata and unused examples.
    system = next((m["content"] for m in dialogue if m.get("role") == "system"), "")
    identity = re.search(r"<identity>(.*?)</identity>", system, re.S)
    role = identity.group(1) if identity else system.split("<memory>")[0]
    memories = re.findall(r"<memory>(.*?)</memory>", system, re.S)
    profile = role.split("<memory>")[0][:1500] + "\n" + "\n".join(dict.fromkeys(memories))[:1000]
    turns = [{"role":m["role"], "content":m["content"][:1000]} for m in dialogue
             if m.get("role") in ("user","assistant") and isinstance(m.get("content"), str)]
    return [{"role":"system","content":profile}] + turns[-12:]


class LLMProvider(LLMProviderBase):
    supports_cancel_check = True

    def __init__(self, config):
        if config.get("model_name") != MODEL:
            raise ValueError("Only GPT-6 Luna is enabled")
        self.model_name = MODEL

    def response(self, session_id, dialogue, cancel_check=None, **kwargs):
        payload = {"model":MODEL, "messages":history(dialogue)}
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(2)
            sock.connect(SOCKET)
            sock.sendall(json.dumps(payload, ensure_ascii=False).encode() + b"\n")
            sock.settimeout(0.25)
            deadline = time.monotonic() + 50
            buf = bytearray()
            while time.monotonic() < deadline and len(buf) < 16384:
                if cancel_check and cancel_check():
                    return
                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    continue
                if not chunk:
                    break
                buf.extend(chunk)
                while b"\n" in buf:
                    line, _, buf = buf.partition(b"\n")
                    result = json.loads(line)
                    if result.get("model") != MODEL:
                        raise RuntimeError("Invalid Luna response")
                    if result.get("done") is True:
                        return
                    if not isinstance(result.get("text"), str):
                        raise RuntimeError("Missing Luna fragment")
                    yield result["text"]
            raise RuntimeError("GPT-6 Luna unavailable")
