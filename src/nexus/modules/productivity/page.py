import time
from datetime import date, datetime, timedelta

from PySide6.QtCore import QDateTime, Qt, QTimer
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDateTimeEdit, QHBoxLayout, QHeaderView, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem,
                               QTabWidget, QVBoxLayout, QWidget)

from ...core.fmt import fmt_clock
from ...core.notify import notify
from ...ui.dialogs import confirm
from ...ui.widgets import Card, SmoothBar, label, page_header


def today():
    return date.today().isoformat()


class CountdownBase(QWidget):
    """Contagem regressiva baseada em relógio monotônico (precisa mesmo com a UI ocupada)."""

    def __init__(self):
        super().__init__()
        self.remaining, self.end, self.running = 0.0, 0.0, False
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self._tick)

    def start_cd(self):
        if self.remaining <= 0:
            return
        self.end = time.monotonic() + self.remaining
        self.running = True
        self.timer.start()

    def pause_cd(self):
        if self.running:
            self.remaining = max(0.0, self.end - time.monotonic())
        self.running = False
        self.timer.stop()

    def _tick(self):
        self.remaining = max(0.0, self.end - time.monotonic())
        self.refresh_display()
        if self.remaining <= 0:
            self.running = False
            self.timer.stop()
            self.finished()

    def refresh_display(self):
        pass

    def finished(self):
        pass


class StopwatchTab(QWidget):
    def __init__(self):
        super().__init__()
        self.acc, self.t0, self.running = 0.0, 0.0, False
        v = QVBoxLayout(self)
        self.lbl = label("00:00.0", "Big")
        self.lbl.setAlignment(Qt.AlignCenter)
        v.addStretch(1)
        v.addWidget(self.lbl)
        self.go, self.reset = QPushButton("Iniciar"), QPushButton("Zerar")
        self.go.setObjectName("Primary")
        h = QHBoxLayout()
        h.addStretch(1)
        h.addWidget(self.go)
        h.addWidget(self.reset)
        h.addStretch(1)
        v.addLayout(h)
        v.addStretch(2)
        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.show_time)
        self.go.clicked.connect(self.toggle)
        self.reset.clicked.connect(self.do_reset)

    def elapsed(self):
        return self.acc + (time.monotonic() - self.t0 if self.running else 0)

    def show_time(self):
        e = self.elapsed()
        self.lbl.setText(f"{fmt_clock(e)}.{int(e * 10) % 10}")

    def toggle(self):
        if self.running:
            self.acc = self.elapsed()
            self.running = False
            self.timer.stop()
            self.go.setText("Continuar")
        else:
            self.t0, self.running = time.monotonic(), True
            self.timer.start()
            self.go.setText("Pausar")

    def do_reset(self):
        self.acc, self.running = 0.0, False
        self.timer.stop()
        self.go.setText("Iniciar")
        self.show_time()


class TimerTab(CountdownBase):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        v = QVBoxLayout(self)
        self.lbl = label("05:00", "Big")
        self.lbl.setAlignment(Qt.AlignCenter)
        self.h, self.m, self.s = QSpinBox(), QSpinBox(), QSpinBox()
        for sp, mx, suf, val in ((self.h, 23, " h", 0), (self.m, 59, " min", 5), (self.s, 59, " s", 0)):
            sp.setRange(0, mx)
            sp.setSuffix(suf)
            sp.setValue(val)
            sp.valueChanged.connect(self._set_from_spins)
        row = QHBoxLayout()
        row.addStretch(1)
        for w in (self.h, self.m, self.s):
            row.addWidget(w)
        row.addStretch(1)
        self.go, self.reset = QPushButton("Iniciar"), QPushButton("Zerar")
        self.go.setObjectName("Primary")
        btn = QHBoxLayout()
        btn.addStretch(1)
        btn.addWidget(self.go)
        btn.addWidget(self.reset)
        btn.addStretch(1)
        v.addStretch(1)
        v.addWidget(self.lbl)
        v.addLayout(row)
        v.addLayout(btn)
        v.addStretch(2)
        self.go.clicked.connect(self.toggle)
        self.reset.clicked.connect(self.do_reset)
        self._set_from_spins()

    def _set_from_spins(self):
        if not self.running:
            self.remaining = self.h.value() * 3600 + self.m.value() * 60 + self.s.value()
            self.refresh_display()

    def refresh_display(self):
        self.lbl.setText(fmt_clock(self.remaining + (0.99 if self.running else 0)))

    def toggle(self):
        if self.running:
            self.pause_cd()
            self.go.setText("Continuar")
        else:
            if self.remaining <= 0:
                self.ctx.toast("Defina um tempo maior que zero.", "erro")
                return
            self.start_cd()
            self.go.setText("Pausar")

    def do_reset(self):
        self.pause_cd()
        self.go.setText("Iniciar")
        self._set_from_spins()

    def finished(self):
        self.go.setText("Iniciar")
        QApplication.beep()
        notify("Temporizador", "O tempo acabou!")
        self._set_from_spins()


class PomodoroTab(CountdownBase):
    def __init__(self, ctx):
        super().__init__()
        self.ctx, self.phase, self.cycles = ctx, "foco", 0
        v = QVBoxLayout(self)
        self.state = label("Foco", "CardTitle")
        self.state.setAlignment(Qt.AlignCenter)
        self.lbl = label("25:00", "Big")
        self.lbl.setAlignment(Qt.AlignCenter)
        self.count = label("Pomodoros concluídos hoje: 0", "Muted")
        self.count.setAlignment(Qt.AlignCenter)
        cfg = QHBoxLayout()
        cfg.addStretch(1)
        self.sp = {}
        for key, txt, val in (("foco", "Foco", 25), ("curta", "Pausa curta", 5), ("longa", "Pausa longa", 15)):
            cfg.addWidget(label(txt, "Muted"))
            s = QSpinBox()
            s.setRange(1, 180)
            s.setValue(val)
            s.setSuffix(" min")
            s.valueChanged.connect(self._cfg_changed)
            self.sp[key] = s
            cfg.addWidget(s)
        cfg.addStretch(1)
        self.go, self.skip, self.reset = QPushButton("Iniciar"), QPushButton("Pular fase"), QPushButton("Reiniciar")
        self.go.setObjectName("Primary")
        btn = QHBoxLayout()
        btn.addStretch(1)
        for b in (self.go, self.skip, self.reset):
            btn.addWidget(b)
        btn.addStretch(1)
        for w in (self.state, self.lbl, self.count):
            v.addWidget(w)
        v.addLayout(cfg)
        v.addLayout(btn)
        v.addStretch(1)
        self.go.clicked.connect(self.toggle)
        self.skip.clicked.connect(self.next_phase)
        self.reset.clicked.connect(self.do_reset)
        self.load_phase()
        self.update_count()

    def _dur(self):
        return self.sp[self.phase].value() * 60

    def _cfg_changed(self):
        if not self.running:
            self.load_phase()

    def load_phase(self):
        self.remaining = self._dur()
        self.state.setText({"foco": "FOCO", "curta": "PAUSA CURTA", "longa": "PAUSA LONGA"}[self.phase])
        self.refresh_display()

    def refresh_display(self):
        self.lbl.setText(fmt_clock(self.remaining + (0.99 if self.running else 0)))

    def update_count(self):
        r = self.ctx.db.q("SELECT COUNT(*) n FROM sessions WHERE kind='pomodoro' AND day=?", (today(),))
        self.count.setText(f"Pomodoros concluídos hoje: {r[0]['n']}")

    def toggle(self):
        if self.running:
            self.pause_cd()
            self.go.setText("Continuar")
        else:
            self.start_cd()
            self.go.setText("Pausar")

    def do_reset(self):
        self.pause_cd()
        self.phase, self.cycles = "foco", 0
        self.go.setText("Iniciar")
        self.load_phase()

    def next_phase(self):
        self.pause_cd()
        if self.phase == "foco":
            self.cycles += 1
            self.phase = "longa" if self.cycles % 4 == 0 else "curta"
        else:
            self.phase = "foco"
        self.go.setText("Iniciar")
        self.load_phase()

    def finished(self):
        QApplication.beep()
        if self.phase == "foco":
            self.ctx.db.x("INSERT INTO sessions(kind,day,seconds,ts) VALUES('pomodoro',?,?,?)",
                          (today(), self.sp["foco"].value() * 60, time.time()))
            self.update_count()
            notify("Pomodoro concluído", "Hora de uma pausa!")
        else:
            notify("Pausa encerrada", "Vamos voltar ao foco.")
        self.next_phase()


class TasksTab(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        v = QVBoxLayout(self)
        h = QHBoxLayout()
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Nova tarefa…")
        add = QPushButton("Adicionar")
        add.setObjectName("Primary")
        self.rm = QPushButton("Excluir selecionada")
        self.rm.setObjectName("Danger")
        h.addWidget(self.edit, 1)
        h.addWidget(add)
        h.addWidget(self.rm)
        v.addLayout(h)
        self.list = QListWidget()
        v.addWidget(self.list, 1)
        add.clicked.connect(self.add)
        self.edit.returnPressed.connect(self.add)
        self.rm.clicked.connect(self.remove)
        self.list.itemChanged.connect(self.changed)
        self.reload()

    def reload(self):
        self.list.blockSignals(True)
        self.list.clear()
        for r in self.ctx.db.q("SELECT * FROM tasks ORDER BY done, created DESC"):
            it = QListWidgetItem(r["title"])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if r["done"] else Qt.Unchecked)
            it.setData(Qt.UserRole, r["id"])
            self.list.addItem(it)
        self.list.blockSignals(False)

    def add(self):
        t = self.edit.text().strip()
        if t:
            self.ctx.db.x("INSERT INTO tasks(title,created) VALUES(?,?)", (t, time.time()))
            self.edit.clear()
            self.reload()

    def changed(self, it):
        done = it.checkState() == Qt.Checked
        self.ctx.db.x("UPDATE tasks SET done=?, done_at=? WHERE id=?", (int(done), time.time() if done else None, it.data(Qt.UserRole)))

    def remove(self):
        it = self.list.currentItem()
        if it and confirm(self, "Excluir tarefa", f"Excluir “{it.text()}”?", danger=True):
            self.ctx.db.x("DELETE FROM tasks WHERE id=?", (it.data(Qt.UserRole),))
            self.reload()


class GoalsTab(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        v = QVBoxLayout(self)
        card = Card("Metas de hoje")
        self.focus, self.tasks = QSpinBox(), QSpinBox()
        self.focus.setRange(0, 1440)
        self.focus.setSuffix(" min de foco")
        self.tasks.setRange(0, 200)
        self.tasks.setSuffix(" tarefas")
        row = QHBoxLayout()
        row.addWidget(label("Meta:", "Muted"))
        row.addWidget(self.focus)
        row.addWidget(self.tasks)
        save = QPushButton("Salvar metas")
        save.setObjectName("Primary")
        row.addWidget(save)
        row.addStretch(1)
        card.body.addLayout(row)
        self.l1, self.b1 = label(""), SmoothBar()
        self.l2, self.b2 = label(""), SmoothBar()
        for w in (self.l1, self.b1, self.l2, self.b2):
            card.body.addWidget(w)
        v.addWidget(card)
        v.addStretch(1)
        save.clicked.connect(self.save)
        r = ctx.db.q("SELECT * FROM goals WHERE day=?", (today(),))
        if r:
            self.focus.setValue(r[0]["focus_minutes"])
            self.tasks.setValue(r[0]["tasks"])

    def save(self):
        self.ctx.db.x("INSERT INTO goals(day,focus_minutes,tasks) VALUES(?,?,?) ON CONFLICT(day) DO UPDATE SET "
                      "focus_minutes=excluded.focus_minutes, tasks=excluded.tasks",
                      (today(), self.focus.value(), self.tasks.value()))
        self.refresh()
        self.ctx.toast("Metas salvas.", "ok")

    def refresh(self):
        db = self.ctx.db
        mins = (db.q("SELECT COALESCE(SUM(seconds),0) s FROM sessions WHERE kind='pomodoro' AND day=?", (today(),))[0]["s"]) // 60
        done = db.q("SELECT COUNT(*) n FROM tasks WHERE done=1 AND date(done_at,'unixepoch','localtime')=?", (today(),))[0]["n"]
        for lab, bar, cur, goal, unit in ((self.l1, self.b1, mins, self.focus.value(), "min de foco"),
                                          (self.l2, self.b2, done, self.tasks.value(), "tarefas concluídas")):
            lab.setText(f"{cur} / {goal} {unit}" if goal else f"{cur} {unit} (defina uma meta)")
            bar.set_percent(min(100, cur / goal * 100) if goal else 0)

    def showEvent(self, e):
        super().showEvent(e)
        self.refresh()


class HistoryTab(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        v = QVBoxLayout(self)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Dia", "Foco (Pomodoro)", "Tarefas concluídas", "Tempo com o NEXUS aberto"])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        v.addWidget(self.table)

    def showEvent(self, e):
        super().showEvent(e)
        db = self.ctx.db
        foco = {r["day"]: r["s"] for r in db.q("SELECT day, SUM(seconds) s FROM sessions WHERE kind='pomodoro' GROUP BY day")}
        tar = {r["d"]: r["n"] for r in db.q("SELECT date(done_at,'unixepoch','localtime') d, COUNT(*) n FROM tasks WHERE done=1 AND done_at IS NOT NULL GROUP BY d")}
        uso = {r["day"]: r["seconds"] for r in db.q("SELECT * FROM app_usage")}
        days = [(date.today() - timedelta(days=i)).isoformat() for i in range(14)]
        self.table.setRowCount(len(days))
        for r, d in enumerate(days):
            f = foco.get(d, 0)
            u = uso.get(d, 0)
            vals = [datetime.fromisoformat(d).strftime("%d/%m/%Y"), f"{f // 60} min", str(tar.get(d, 0)),
                    f"{int(u // 3600)}h {int(u % 3600 // 60):02d}min"]
            for c, t in enumerate(vals):
                self.table.setItem(r, c, QTableWidgetItem(t))


class RemindersTab(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        v = QVBoxLayout(self)
        h = QHBoxLayout()
        self.title = QLineEdit()
        self.title.setPlaceholderText("Lembrar de…")
        self.when = QDateTimeEdit(QDateTime.currentDateTime().addSecs(1800))
        self.when.setCalendarPopup(True)
        self.when.setDisplayFormat("dd/MM/yyyy HH:mm")
        add = QPushButton("Adicionar lembrete")
        add.setObjectName("Primary")
        rm = QPushButton("Excluir selecionado")
        rm.setObjectName("Danger")
        for w in (self.title, self.when, add, rm):
            h.addWidget(w, 1 if w is self.title else 0)
        v.addLayout(h)
        self.list = QListWidget()
        v.addWidget(self.list, 1)
        add.clicked.connect(self.add)
        rm.clicked.connect(self.remove)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(15000)
        self.reload()

    def reload(self):
        self.list.clear()
        for r in self.ctx.db.q("SELECT * FROM reminders ORDER BY due"):
            when = datetime.fromtimestamp(r["due"]).strftime("%d/%m/%Y %H:%M")
            it = QListWidgetItem(f"{'✔' if r['fired'] else '⏰'}  {when}  —  {r['title']}")
            it.setData(Qt.UserRole, r["id"])
            self.list.addItem(it)

    def add(self):
        t = self.title.text().strip()
        if not t:
            self.ctx.toast("Digite o texto do lembrete.", "erro")
            return
        due = self.when.dateTime().toSecsSinceEpoch()
        if due <= time.time():
            self.ctx.toast("Escolha um horário no futuro.", "erro")
            return
        self.ctx.db.x("INSERT INTO reminders(title,due) VALUES(?,?)", (t, due))
        self.title.clear()
        self.reload()
        self.ctx.toast("Lembrete criado.", "ok")

    def remove(self):
        it = self.list.currentItem()
        if it:
            self.ctx.db.x("DELETE FROM reminders WHERE id=?", (it.data(Qt.UserRole),))
            self.reload()

    def check(self):
        due = self.ctx.db.q("SELECT * FROM reminders WHERE fired=0 AND due<=?", (time.time(),))
        for r in due:
            self.ctx.db.x("UPDATE reminders SET fired=1 WHERE id=?", (r["id"],))
            notify("Lembrete", r["title"])
        if due:
            QApplication.beep()
            self.reload()


class ProductivityPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 20)
        v.setSpacing(14)
        v.addWidget(page_header("Produtividade", "Cronômetro, Pomodoro, tarefas, metas e histórico. Tudo salvo localmente."))
        tabs = QTabWidget()
        for w, name in ((StopwatchTab(), "Cronômetro"), (TimerTab(ctx), "Temporizador"), (PomodoroTab(ctx), "Pomodoro"),
                        (TasksTab(ctx), "Tarefas"), (GoalsTab(ctx), "Metas diárias"), (HistoryTab(ctx), "Histórico"),
                        (RemindersTab(ctx), "Lembretes")):
            tabs.addTab(w, name)
        v.addWidget(tabs, 1)
