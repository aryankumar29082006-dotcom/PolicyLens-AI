import os
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class AppTests(unittest.TestCase):
    @patch.dict(os.environ, {"POLICYLENS_OLLAMA_MODEL": ""})
    def test_chat_citation_abstention_and_reset(self):
        app = AppTest.from_file("app.py").run()
        self.assertFalse(app.exception)
        app.chat_input[0].set_value("What must source code redistributions retain?").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.chat_message), 2)
        self.assertIn("PDF page 1", app.expander[0].label)
        app.chat_input[0].set_value("What is the annual licensing fee in dollars?").run()
        self.assertEqual(app.session_state.messages[-1][1].text, "Not found in document")
        app.selectbox[0].set_value("Charset Normalizer · MIT").run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.chat_message), 0)


if __name__ == "__main__":
    unittest.main()
