from PySide6.QtWidgets import QMessageBox


def confirm(parent, title, text, detail=None, danger=False) -> bool:
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Warning if danger else QMessageBox.Question)
    box.setWindowTitle(title)
    box.setText(text)
    if detail:
        box.setInformativeText(detail)
    yes = box.addButton("Confirmar", QMessageBox.AcceptRole)
    no = box.addButton("Cancelar", QMessageBox.RejectRole)
    box.setDefaultButton(no)
    box.exec()
    return box.clickedButton() is yes


def info(parent, title, text):
    box = QMessageBox(QMessageBox.Information, title, text, QMessageBox.NoButton, parent)
    box.addButton("OK", QMessageBox.AcceptRole)
    box.exec()


def error(parent, title, text):
    box = QMessageBox(QMessageBox.Critical, title, text, QMessageBox.NoButton, parent)
    box.addButton("OK", QMessageBox.AcceptRole)
    box.exec()
