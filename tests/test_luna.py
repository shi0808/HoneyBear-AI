import json
import unittest
from server.luna_service import Answer, COMMAND, MODEL, THREAD, prompt_for


class LunaTest(unittest.TestCase):
    def setUp(self):
        self.request = {"model": "gpt-6-luna", "messages": [{"role":"user", "content":"你好"}]}

    def test_fixed_model(self):
        self.assertEqual(MODEL, "gpt-6-luna")
        self.assertIn(f'model="{MODEL}"', COMMAND)
        self.assertEqual(THREAD["model"], MODEL)
        self.assertFalse(THREAD["allowProviderModelFallback"])
        self.assertTrue(THREAD["ephemeral"])
        self.assertEqual(THREAD["sandbox"], "read-only")
        self.assertEqual(THREAD["approvalPolicy"], "never")
        self.assertEqual(json.loads(prompt_for(self.request).splitlines()[-1]), self.request["messages"])

    def test_refuse_other_model_or_route(self):
        for params in ({"model":"other"}, {"base_url":"http://localhost"}, {"tools":[]}):
            with self.assertRaises(ValueError):
                prompt_for({**self.request, **params})

    def test_invalid_inputs(self):
        for history in ([], [{"role":"tool","content":"bad"}],
                        [{"role":"user","content":"a"*1001}] * 16):
            with self.assertRaises(ValueError):
                prompt_for({**self.request, "messages":history})

    def test_stream_only_final_once(self):
        answer = Answer()
        item = {"type":"agentMessage", "phase":"commentary", "id":"a"}
        answer.consume("item/started", {"item":item})
        self.assertEqual(answer.consume("item/agentMessage/delta", {"itemId":"a","delta":"skip"}), "")
        item.update(id="b", phase="final_answer")
        answer.consume("item/started", {"item":item})
        self.assertEqual(answer.consume("item/agentMessage/delta", {"itemId":"b","delta":"你好"}), "你好")
        item["text"] = "你好呀"
        self.assertEqual(answer.consume("item/completed", {"item":item}), "呀")
        self.assertEqual(answer.text, "你好呀")

    def test_block_reroute_and_tools(self):
        with self.assertRaises(RuntimeError):
            Answer().consume("model/rerouted", {})
        with self.assertRaises(RuntimeError):
            Answer().consume("item/started", {"item":{"type":"commandExecution"}})
