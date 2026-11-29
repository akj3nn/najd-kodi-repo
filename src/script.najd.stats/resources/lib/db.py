# -*- coding: utf-8 -*-
"""Local SQLite log of playback sessions (in the add-on's profile folder)."""
import os
import sqlite3

SCHEMA = '''CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start REAL NOT NULL, "end" REAL NOT NULL, seconds REAL NOT NULL DEFAULT 0,
    mediatype TEXT, dbid INTEGER, title TEXT, showtitle TEXT,
    season INTEGER, episode INTEGER, year INTEGER, runtime INTEGER,
    thumb TEXT, file TEXT, finished INTEGER DEFAULT 0)'''


class Store(object):
    def __init__(self, folder):
        if not os.path.isdir(folder):
            os.makedirs(folder)
        self.path = os.path.join(folder, 'stats.db')
        with self._c() as c:
            c.execute(SCHEMA)
            c.execute('CREATE INDEX IF NOT EXISTS i_start ON sessions(start)')

    def _c(self):
        c = sqlite3.connect(self.path, timeout=10)
        c.row_factory = sqlite3.Row
        return c

    def open_session(self, info, start):
        with self._c() as c:
            cur = c.execute('INSERT INTO sessions (start, "end", seconds, mediatype, dbid, title, showtitle,'
                            ' season, episode, year, runtime, thumb, file, finished)'
                            ' VALUES (?,?,0,?,?,?,?,?,?,?,?,?,?,0)',
                            (start, start, info.get('mediatype'), info.get('dbid'), info.get('title'),
                             info.get('showtitle'), info.get('season'), info.get('episode'), info.get('year'),
                             info.get('runtime'), info.get('thumb'), info.get('file')))
            return cur.lastrowid

    def update_session(self, sid, end, seconds, finished=False):
        with self._c() as c:
            c.execute('UPDATE sessions SET "end"=?, seconds=?, finished=? WHERE id=?',
                      (end, seconds, 1 if finished else 0, sid))

    def drop(self, sid):
        with self._c() as c:
            c.execute('DELETE FROM sessions WHERE id=?', (sid,))

    def sessions(self, min_seconds=0):
        with self._c() as c:
            rows = c.execute('SELECT * FROM sessions WHERE seconds >= ? ORDER BY start', (min_seconds,))
            return [dict(r) for r in rows]

    def clear(self):
        with self._c() as c:
            c.execute('DELETE FROM sessions')
