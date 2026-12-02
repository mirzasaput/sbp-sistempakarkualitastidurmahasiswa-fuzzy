"""Integration checks using Streamlit's own app runner."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class AppTests(unittest.TestCase):
    def test_assessment_and_navigation(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=30).run()
        self.assertEqual(len(app.exception), 0)
        app.button[0].click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertIn("result", app.session_state)
        self.assertTrue(0 <= app.session_state["result"]["score"] <= 100)
        app.number_input[0].set_value(8.0)
        app.number_input[1].set_value(10.0)
        app.number_input[2].set_value(0.0)
        app.slider[0].set_value(0)
        app.button[0].click().run()
        self.assertEqual(app.session_state["result"]["score"], 100)
        app.radio[0].set_value("Metode & aturan").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.dataframe[1].value), 81)
        app.radio[0].set_value("Tentang penelitian").run()
        self.assertEqual(len(app.exception), 0)
        app.radio[0].set_value("Penilaian tidur").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.session_state["result"]["score"], 100)


if __name__ == "__main__":
    unittest.main()
