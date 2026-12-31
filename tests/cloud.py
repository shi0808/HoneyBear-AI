"""End-to-end test from the voice container, with no Windows bridge."""
import asyncio
import json
import time
import aiohttp
import websockets


async def main():
    headers = {"device-id": "02:00:00:be:a0:02", "client-id":"bear-cloud-test"}
    async with aiohttp.ClientSession() as http:
        async with http.post("http://127.0.0.1:18003/xiaozhi/ota/", headers=headers, json={}) as r:
            r.raise_for_status()
            config = (await r.json(content_type=None))["websocket"]
    assert config["url"] == "ws://127.0.0.1:18000/xiaozhi/v1/"
    assert config["token"]
    headers["Authorization"] = "Bearer " + config["token"]
    async with websockets.connect(config["url"], additional_headers=headers) as ws:
        await ws.send(json.dumps({"type":"hello", "transport":"websocket", "version":1,
            "audio_params":{"format":"opus","sample_rate":16000,"channels":1,"frame_duration":60}}))
        audio, answer = 0, ""
        async for frame in ws:
            if isinstance(frame, bytes):
                if frame and not audio:
                    print("First audio (s):", round(time.monotonic()-start, 2))
                audio += len(frame)
                continue
            data = json.loads(frame)
            if data["type"] == "hello":
                assert data["audio_params"]["format"] == "opus"
                start = time.monotonic()
                await ws.send(json.dumps({"type":"listen","state":"detect",
                    "text":"说说你叫什么名字，最后加上小星星三个字，只说一句话。"}))
            if data.get("state") == "sentence_start":
                answer += data["text"]
            if data.get("state") == "stop":
                break
        print("Cloud only:", answer, "Opus bytes:", audio)
        assert audio and "奶糖熊" in answer and "小星星" in answer


asyncio.run(asyncio.wait_for(main(), timeout=65))
