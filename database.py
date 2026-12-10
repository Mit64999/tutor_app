import sqlite3
import json
import hashlib
from datetime import datetime
import pathlib


class Database:
    def __init__(self, db_path="oge_users.db", questions_path="questions.json"):
        # Определяем папку, где лежит этот файл (database.py)
        self.base_dir = pathlib.Path(__file__).parent
        
        # Создаем полный путь к базе данных и файлу вопросов
        full_db_path = self.base_dir / db_path
        self.questions_path = self.base_dir / questions_path

        self.conn = sqlite3.connect(full_db_path)
        self.cursor = self.conn.cursor()
        self._create_tables()
        self.questions = self._load_questions()

    def _create_tables(self):
        self.cursor.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                subject TEXT,
                question_id INTEGER,
                correct INTEGER,
                timestamp TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
            CREATE TABLE IF NOT EXISTS progress (
                user_id INTEGER,
                subject TEXT,
                topic TEXT,
                correct INTEGER,
                total INTEGER,
                PRIMARY KEY(user_id, subject, topic)
            );
        """)
        self.conn.commit()

    def _load_questions(self):
        # Используем полный путь, который вычислили в __init__
        with open(self.questions_path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _hash(password):
        return hashlib.sha256(password.encode()).hexdigest()

    def register(self, username, password):
        try:
            self.cursor.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, self._hash(password))
            )
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def login(self, username, password):
        self.cursor.execute(
            "SELECT id FROM users WHERE username=? AND password=?",
            (username, self._hash(password))
        )
        row = self.cursor.fetchone()
        return row[0] if row else None

    def get_subjects(self):
        return list(self.questions.keys())

    def get_questions(self, subject):
        return self.questions.get(subject, [])

    def save_result(self, user_id, subject, question_id, correct, topic):
        self.cursor.execute(
            "INSERT INTO history (user_id, subject, question_id, correct, timestamp) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, subject, question_id, int(correct), datetime.now().isoformat())
        )
        self.cursor.execute(
            "SELECT correct, total FROM progress WHERE user_id=? AND subject=? AND topic=?",
            (user_id, subject, topic)
        )
        row = self.cursor.fetchone()
        if row:
            self.cursor.execute(
                "UPDATE progress SET correct=?, total=? WHERE user_id=? AND subject=? AND topic=?",
                (row[0] + int(correct), row[1] + 1, user_id, subject, topic)
            )
        else:
            self.cursor.execute(
                "INSERT INTO progress (user_id, subject, topic, correct, total) VALUES (?, ?, ?, ?, 1)",
                (user_id, subject, topic, int(correct))
            )
        self.conn.commit()

    def get_progress(self, user_id):
        self.cursor.execute(
            "SELECT subject, topic, correct, total FROM progress WHERE user_id=?",
            (user_id,)
        )
        return self.cursor.fetchall()

    def get_weak_topics(self, user_id, threshold=0.6):
        result = []
        for subject, topic, correct, total in self.get_progress(user_id):
            if total > 0 and (correct / total) < threshold:
                result.append((subject, topic, correct, total))
        return result