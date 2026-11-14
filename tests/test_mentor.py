import json
import os
import tempfile
import unittest
from unittest.mock import patch, Mock
import requests
import storage as db
from mentor import Ollama, MentorError, parse_plan

TASKS = [{'title': 'Setup', 'description': 'Create a file and check it exists.', 'concepts': 'Files'} for _ in range(4)]


class MentorTests(unittest.TestCase):
    def test_plan_validation(self):
        self.assertEqual(parse_plan(json.dumps({'tasks': TASKS})), TASKS)
        for bad in ['no json', '{}', '{"tasks": []}', '{"tasks": [null,null,null,null]}']:
            with self.assertRaises(MentorError):
                parse_plan(bad)

    @patch('mentor.requests.post')
    def test_chat_payload(self, post):
        post.return_value = Mock(json=lambda: {'message': {'content': 'A hint'}})
        result = Ollama().chat('local-model', [{'role': 'user', 'content': 'Help'}], True)
        self.assertEqual(result, 'A hint')
        payload = post.call_args.kwargs['json']
        self.assertFalse(payload['stream'])
        self.assertEqual(payload['format'], 'json')
        self.assertEqual(payload['messages'][0]['role'], 'system')

    @patch('mentor.requests.get', side_effect=requests.ConnectionError)
    def test_offline_error(self, get):
        with self.assertRaisesRegex(MentorError, 'Cannot reach'):
            Ollama().models()

    @patch('mentor.requests.post')
    def test_empty_answer(self, post):
        post.return_value = Mock(json=lambda: {'message': {'content': ''}})
        with self.assertRaises(MentorError):
            Ollama().chat('model', [])


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {'MENTOR_DB': self.temp.name + '/test.db'})
        self.env.start()
        db.init_db()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def test_project_isolation_and_persistence(self):
        first = db.create_project("Tabz's project", 'Idea', 'Beginner', TASKS)
        second = db.create_project('Other', 'Idea', 'Beginner', TASKS)
        task = db.records('tasks', first)[0]
        db.set_done(task['id'], True)
        db.save_exchange(first, 'Question?', 'Hint')
        db.save_note(first, 'Learned SQL')
        db.init_db()
        self.assertEqual(len(db.projects()), 2)
        self.assertEqual(db.records('tasks', first)[0]['done'], 1)
        self.assertEqual(db.records('tasks', second)[0]['done'], 0)
        self.assertEqual(len(db.records('messages', first)), 2)
        self.assertEqual(len(db.records('messages', second)), 0)
        self.assertEqual(db.records('notes', first)[0]['content'], 'Learned SQL')

    def test_transaction_rolls_back_bad_project(self):
        with self.assertRaises(KeyError):
            db.create_project('Broken', 'Idea', 'Beginner', [{}])
        self.assertEqual(len(db.projects()), 0)
