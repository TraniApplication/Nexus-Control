"""Banco SQLite local (tarefas, atalhos, sessões, histórico de arquivos...)."""
import sqlite3

from .paths import data_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS shortcuts(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL,
  args TEXT DEFAULT '', hotkey TEXT DEFAULT '', favorite INTEGER DEFAULT 0, launches INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS tasks(
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, done INTEGER DEFAULT 0,
  created REAL, done_at REAL);
CREATE TABLE IF NOT EXISTS goals(day TEXT PRIMARY KEY, focus_minutes INTEGER DEFAULT 0, tasks INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, kind TEXT, day TEXT, seconds INTEGER, ts REAL);
CREATE TABLE IF NOT EXISTS app_usage(day TEXT PRIMARY KEY, seconds REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS reminders(id INTEGER PRIMARY KEY, title TEXT NOT NULL, due REAL, fired INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS file_ops(id INTEGER PRIMARY KEY, batch INTEGER, src TEXT, dst TEXT, ts REAL, undone INTEGER DEFAULT 0);
"""


class Database:
    def __init__(self, path=None):
        self.conn = sqlite3.connect(str(path or data_dir() / "nexus.db"))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def q(self, sql, args=()):
        return self.conn.execute(sql, args).fetchall()

    def x(self, sql, args=()):
        cur = self.conn.execute(sql, args)
        self.conn.commit()
        return cur.lastrowid
