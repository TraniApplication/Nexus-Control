from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget, QHBoxLayout

from ...core.paths import IS_WIN
from ...core.winutil import is_admin, open_console, open_target, run_as_admin
from ...ui.dialogs import confirm
from ...ui.widgets import Card, FlowGrid, label, page_header, scroll

# (título, descrição, comando, tipo, observação)
TOOLS = [
    ("Gerenciador de Tarefas", "Processos, desempenho e inicialização.", "taskmgr.exe", "open", ""),
    ("Gerenciador de Dispositivos", "Drivers e dispositivos de hardware.", "devmgmt.msc", "open", ""),
    ("Configurações do Windows", "Aplicativo Configurações.", "ms-settings:", "open", ""),
    ("Painel de Controle", "Painel de Controle clássico.", "control.exe", "open", ""),
    ("Gerenciamento de Disco", "Partições e volumes.", "diskmgmt.msc", "open", "Alterações em discos exigem administrador."),
    ("Limpeza de Disco", "Remove arquivos temporários.", "cleanmgr.exe", "open", ""),
    ("Monitor de Recursos", "Uso detalhado de CPU, memória, disco e rede.", "resmon.exe", "open", ""),
    ("Informações do Sistema", "Resumo de hardware e software.", "msinfo32.exe", "open", ""),
    ("Prompt de Comando", "Terminal cmd.", "cmd.exe", "console", "admin"),
    ("PowerShell", "Terminal PowerShell.", "powershell.exe", "console", "admin"),
]


class ToolsPage(QWidget):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 24, 28, 20)
        v.setSpacing(14)
        v.addWidget(page_header("Ferramentas do sistema", "Abre as ferramentas reais do Windows."))
        grid = FlowGrid(320)
        cards = []
        for title, desc, cmd, kind, note in TOOLS:
            c = Card(title)
            c.setParent(grid)
            c.body.addWidget(label(desc, "Muted", True))
            if note and note != "admin":
                c.body.addWidget(label(note, "Muted", True))
            row = QHBoxLayout()
            b = QPushButton("Abrir")
            b.setObjectName("Primary")
            b.clicked.connect(lambda _=False, t=title, c_=cmd, k=kind: self.launch(t, c_, k))
            row.addWidget(b)
            if note == "admin":
                ba = QPushButton("Abrir como administrador")
                ba.clicked.connect(lambda _=False, t=title, c_=cmd: self.launch_admin(t, c_))
                row.addWidget(ba)
            row.addStretch(1)
            c.body.addLayout(row)
            cards.append(c)
        grid.set_items(cards)
        v.addWidget(scroll(grid), 1)

    def launch(self, title, cmd, kind):
        if not IS_WIN:
            self.ctx.toast("Estas ferramentas existem apenas no Windows.", "info")
            return
        try:
            (open_console if kind == "console" else open_target)(cmd)
            self.ctx.toast(f"{title} aberto.", "ok")
        except Exception as e:  # noqa: BLE001
            self.ctx.toast(f"Não foi possível abrir {title}: {e}", "erro")

    def launch_admin(self, title, cmd):
        if not IS_WIN:
            return
        if not confirm(self, "Executar como administrador", f"Abrir {title} com privilégios de administrador?",
                       "O Windows pedirá a sua confirmação (UAC).", danger=True):
            return
        ok = run_as_admin(cmd)
        self.ctx.toast(f"{title} aberto como administrador." if ok else "Operação cancelada ou negada.", "ok" if ok else "info")
