import tkinter as tk
from tkinter import ttk, messagebox
import random
from database import Database

# Проект: Ларионов Т.П., Фогель М.А.
SUBJECT_NAMES = {
    "math": "Математика",
    "russian": "Русский язык",
    "informatics": "Информатика"
}

class TutorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Персональный репетитор ОГЭ | Ларионов, Фогель")
        self.root.geometry("750x600")
        self.db = Database()
        self.user_id = None
        self.current_questions = []
        self.current_index = 0
        self.score = 0
        self.subject = None

        self._build_login()

    def _clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    def _get_subject_display(self, key):
        return SUBJECT_NAMES.get(key, key)

    # ---------- Экран входа ----------
    def _build_login(self):
        self._clear()
        frame = ttk.Frame(self.root, padding=30)
        frame.pack(expand=True)

        ttk.Label(frame, text="Вход в систему (ОГЭ)", font=("Arial", 18, "bold")).grid(
            row=0, column=0, columnspan=2, pady=15)

        ttk.Label(frame, text="Логин:").grid(row=1, column=0, sticky="e", pady=5)
        self.login_entry = ttk.Entry(frame, width=25)
        self.login_entry.grid(row=1, column=1, pady=5)

        ttk.Label(frame, text="Пароль:").grid(row=2, column=0, sticky="e", pady=5)
        self.pass_entry = ttk.Entry(frame, width=25, show="*")
        self.pass_entry.grid(row=2, column=1, pady=5)

        ttk.Button(frame, text="Войти", command=self._do_login).grid(
            row=3, column=0, columnspan=2, pady=10, sticky="ew")
        ttk.Button(frame, text="Зарегистрироваться", command=self._do_register).grid(
            row=4, column=0, columnspan=2, sticky="ew")

    def _do_login(self):
        uid = self.db.login(self.login_entry.get().strip(), self.pass_entry.get())
        if uid:
            self.user_id = uid
            self._build_dashboard()
        else:
            messagebox.showerror("Ошибка", "Неверный логин или пароль")

    def _do_register(self):
        ok = self.db.register(self.login_entry.get().strip(), self.pass_entry.get())
        if ok:
            messagebox.showinfo("Успех", "Аккаунт создан. Теперь войдите.")
        else:
            messagebox.showerror("Ошибка", "Такой логин уже существует")

    # ---------- Главный экран ----------
    def _build_dashboard(self):
        self._clear()
        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Личный кабинет", font=("Arial", 18, "bold")).pack(pady=10)

        select = ttk.LabelFrame(frame, text="Начать тренировку по ОГЭ", padding=10)
        select.pack(fill="x", pady=10)

        ttk.Label(select, text="Предмет:").pack(side="left", padx=5)
        
        subjects = self.db.get_subjects()
        self.subject_var = tk.StringVar()
        display_subjects = [self._get_subject_display(s) for s in subjects]
        
        self.subject_combobox = ttk.Combobox(select, values=display_subjects, state="readonly", width=20)
        self.subject_combobox.pack(side="left", padx=5)
        if display_subjects:
            self.subject_combobox.current(0)

        ttk.Button(select, text="Начать", command=self._start_training).pack(side="left", padx=10)

        rec = ttk.LabelFrame(frame, text="Рекомендации репетитора", padding=10)
        rec.pack(fill="x", pady=10)
        
        weak = self.db.get_weak_topics(self.user_id)
        if weak:
            text = "\n".join(
                f"• {self._get_subject_display(s)} / {t}: {c}/{tot} — стоит повторить" 
                for s, t, c, tot in weak
            )
        else:
            text = "Пока нет данных о слабых местах. Пройдите тренировку!"
        ttk.Label(rec, text=text, justify="left").pack(anchor="w")

        prog = ttk.LabelFrame(frame, text="Мой прогресс", padding=10)
        prog.pack(fill="both", expand=True, pady=10)
        
        cols = ("subject", "topic", "correct", "total", "percent")
        tree = ttk.Treeview(prog, columns=cols, show="headings", height=6)
        for c, t in zip(cols, ["Предмет", "Тема", "Верно", "Всего", "%"]):
            tree.heading(c, text=t)
            tree.column(c, width=110, anchor="center")
            
        for s, t, c, tot in self.db.get_progress(self.user_id):
            pct = f"{int(c / tot * 100)}%" if tot else "0%"
            tree.insert("", "end", values=(self._get_subject_display(s), t, c, tot, pct))
        tree.pack(fill="both", expand=True)

    # ---------- Тренировка ----------
    def _start_training(self):
        selected_display = self.subject_combobox.get()
        self.subject = next((k for k, v in SUBJECT_NAMES.items() if v == selected_display), selected_display)
        
        qs = self.db.get_questions(self.subject)
        if not qs:
            messagebox.showinfo("Пусто", "Для этого предмета пока нет вопросов.")
            return
            
        weak_topics = [t for s, t, _, _ in self.db.get_weak_topics(self.user_id) if s == self.subject]
        weak_qs = [q for q in qs if q["topic"] in weak_topics]
        
        random.shuffle(weak_qs)
        random.shuffle(qs)
        
        self.current_questions = (weak_qs + [q for q in qs if q not in weak_qs])[:10]
        
        self.current_index = 0
        self.score = 0
        self._show_question()

    def _show_question(self):
        self._clear()
        if self.current_index >= len(self.current_questions):
            self._show_result()
            return
            
        q = self.current_questions[self.current_index]

        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=f"Вопрос {self.current_index + 1}/{len(self.current_questions)}",
                  font=("Arial", 12)).pack(anchor="w")
        ttk.Label(frame, text=f"Тема: {q['topic']}", foreground="gray").pack(anchor="w")
        
        ttk.Label(frame, text=q["question"], font=("Arial", 14, "bold"),
                  wraplength=650, justify="left").pack(pady=20, anchor="w")

        self.answer_var = tk.StringVar()
        for opt in q["options"]:
            ttk.Radiobutton(frame, text=opt, value=opt,
                            variable=self.answer_var).pack(anchor="w", pady=3)

        ttk.Button(frame, text="Ответить", command=lambda: self._check_answer(q)).pack(pady=20)

    def _check_answer(self, q):
        chosen = self.answer_var.get()
        if not chosen:
            messagebox.showwarning("Внимание", "Выберите вариант ответа")
            return
            
        correct = (chosen == q["answer"])
        self.db.save_result(self.user_id, self.subject, q["id"], correct, q["topic"])
        
        if correct:
            self.score += 1
            msg = f"✅ Верно!\n\n{q['explanation']}"
        else:
            msg = f"❌ Неверно.\nПравильный ответ: {q['answer']}\n\n{q['explanation']}"
            
        messagebox.showinfo("Результат", msg)
        self.current_index += 1
        self._show_question()

    def _show_result(self):
        self._clear()
        frame = ttk.Frame(self.root, padding=30)
        frame.pack(expand=True)
        
        total = len(self.current_questions)
        pct = int(self.score / total * 100) if total else 0
        
        ttk.Label(frame, text="Тренировка завершена!",
                  font=("Arial", 18, "bold")).pack(pady=10)
        ttk.Label(frame, text=f"Ваш результат: {self.score} из {total} ({pct}%)",
                  font=("Arial", 14)).pack(pady=10)

        if pct >= 80:
            advice = "Отличный результат! Вы хорошо готовы к ОГЭ по этому предмету."
        elif pct >= 50:
            advice = "Неплохо, но есть над чем поработать. Обратите внимание на слабые темы в кабинете."
        else:
            advice = "Стоит вернуться к теории и разобрать базовые задания с учебником."
            
        ttk.Label(frame, text=f"💡 {advice}", wraplength=500).pack(pady=15)

        ttk.Button(frame, text="Вернуться в личный кабинет",
                   command=self._build_dashboard).pack(pady=10)


if __name__ == "__main__":
    root = tk.Tk()
    app = TutorApp(root)
    root.mainloop()