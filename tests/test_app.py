from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
import storage as db
from test_mentor import TASKS


class AppTests(unittest.TestCase):
    def test_create_complete_and_reopen_project(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'MENTOR_DB': tmp + '/ui.db'}), \
                patch('mentor.Ollama.models', return_value=['test-model']), \
                patch('mentor.Ollama.plan', return_value=TASKS):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run()
            self.assertEqual(len(app.exception), 0)
            app.text_input[0].set_value('Expense tracker')
            app.text_area[0].set_value('Track monthly spending')
            next(b for b in app.button if b.label == 'Generate learning roadmap').click().run()
            self.assertEqual(len(app.exception), 0)
            self.assertEqual(len(db.projects()), 1)
            app.checkbox[0].check().run()
            self.assertEqual(db.records('tasks', db.projects()[0]['id'])[0]['done'], 1)
            reopened = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run()
            self.assertEqual(len(reopened.exception), 0)
            self.assertTrue(reopened.checkbox[0].value)

    def test_offline_app_still_opens(self):
        from mentor import MentorError
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {'MENTOR_DB': tmp + '/ui.db'}), \
                patch('mentor.Ollama.models', side_effect=MentorError('Cannot reach Ollama')):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run()
            self.assertEqual(len(app.exception), 0)
            self.assertTrue(app.warning)
