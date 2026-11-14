"""SQLite persistence. Each operation owns its connection."""
import os
import sqlite3
from pathlib import Path


def connect():
    path = Path(os.environ.get('MENTOR_DB', 'data/mentor.db'))
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA foreign_keys = ON')
    return con


def init_db():
    with connect() as con:
        con.executescript('''
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, idea TEXT NOT NULL,
            level TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY, project_id INTEGER REFERENCES projects(id),
            title TEXT NOT NULL, description TEXT NOT NULL, concepts TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY, project_id INTEGER REFERENCES projects(id),
            role TEXT NOT NULL, content TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY, project_id INTEGER REFERENCES projects(id),
            content TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
        ''')


def projects():
    with connect() as con:
        return con.execute('SELECT * FROM projects ORDER BY id DESC').fetchall()


def create_project(name, idea, level, tasks):
    with connect() as con:
        pid = con.execute('INSERT INTO projects(name,idea,level) VALUES(?,?,?)',
                          (name, idea, level)).lastrowid
        con.executemany('INSERT INTO tasks(project_id,title,description,concepts) VALUES(?,?,?,?)',
                        [(pid, t['title'], t['description'], t['concepts']) for t in tasks])
    return pid


def records(table, pid):
    if table not in {'tasks', 'messages', 'notes'}:
        raise ValueError('Unsupported table')
    with connect() as con:
        return con.execute(f'SELECT * FROM {table} WHERE project_id=? ORDER BY id', (pid,)).fetchall()


def set_done(tid, done):
    with connect() as con:
        con.execute('UPDATE tasks SET done=? WHERE id=?', (int(done), tid))


def save_exchange(pid, question, answer):
    with connect() as con:
        con.executemany('INSERT INTO messages(project_id,role,content) VALUES(?,?,?)',
                        [(pid, 'user', question), (pid, 'assistant', answer)])


def save_note(pid, content):
    with connect() as con:
        con.execute('INSERT INTO notes(project_id,content) VALUES(?,?)', (pid, content))
