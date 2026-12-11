import json
import unittest
from unittest.mock import MagicMock, patch

from evaluate import evaluate
from rag import Index, NOT_FOUND, PROMPT, chunk_pages, ollama_selector


class CoreTests(unittest.TestCase):
    def test_overlap_and_physical_page_numbers(self):
        chunks = list(chunk_pages([" ".join(f"w{i}" for i in range(505)), "", "next page"]))
        self.assertEqual([c.page for c in chunks], [1, 1, 3])
        self.assertEqual(chunks[0].text.split()[-80:], chunks[1].text.split()[:80])

    def test_unknown_and_invalid_generator_response(self):
        index = Index(["Employees receive 20 vacation days."])
        self.assertEqual(index.ask("How many vacation days do employees receive?").evidence.page, 1)
        for result in (0, -1, 999, True, "1"):
            answer = index.ask("How many vacation days do employees receive?", lambda *_: result)
            self.assertEqual(answer.text, NOT_FOUND)
        self.assertEqual(index.ask("  ").text, NOT_FOUND)
        self.assertEqual(index.ask("z" * 601).text, NOT_FOUND)
        self.assertEqual(index.ask("What is the CEO salary?").text, NOT_FOUND)

    def test_prompt_and_evidence_boundary(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"response":"1"}'
        with patch("rag.build_opener") as build_opener:
            build_opener.return_value.open.return_value = response
            index = Index(["Employees receive 20 vacation days."])
            answer = index.ask("How many vacation days do employees receive?", ollama_selector("test-model"))
            request = build_opener.return_value.open.call_args.args[0]
            payload = json.loads(request.data)
        self.assertEqual(payload["system"], PROMPT)
        self.assertIn("only from the supplied context", PROMPT)
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/generate")
        self.assertEqual(answer.text, "Employees receive 20 vacation days.")

    def test_text_benchmark(self):
        summary = evaluate(use_text=True)["summary"]
        self.assertEqual(summary["supported"], 10)
        self.assertEqual(summary["correct_abstentions"], 5)
        self.assertEqual(summary["unsupported"], 0)


if __name__ == "__main__":
    unittest.main()
