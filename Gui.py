import sys
from pathlib import Path

from PySide6.QtCore import QProcess, Qt
from PySide6.QtGui import QAction, QFont, QTextCursor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QPlainTextEdit, QTextEdit, QFileDialog, QMessageBox,
    QLabel, QToolBar, QSplitter
)

# Parser file, looked up next to this IDE file. Change the name if yours differs.
PARSER_PATH = Path(__file__).resolve().parent / "parser.py"


class QuantumIDE(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Quantum IDE")
        self.resize(1100, 700)

        self.current_file = None
        self.interpreter = PARSER_PATH
        self.process = None

        self.setStyleSheet("""
            QMainWindow, QWidget { background: #202632; color: #d6deeb; }
            QPushButton {
                background: #34445f; color: white; border: none;
                padding: 8px 15px; border-radius: 5px;
            }
            QPushButton:hover { background: #435878; }
            QLabel { color: #aeb9ca; }
            QSplitter::handle { background: #303949; height: 4px; }
        """)

        self.create_ui()
        self.create_toolbar()

    def create_ui(self):
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(10, 10, 10, 10)

        # Code editor (top)
        editor_box = QWidget()
        editor_layout = QVBoxLayout(editor_box)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.addWidget(QLabel("CODE"))

        self.editor = QPlainTextEdit()
        self.editor.setFont(QFont("Consolas", 12))
        self.editor.setPlaceholderText("Write your Quantum code here...")
        self.editor.setStyleSheet("""
            QPlainTextEdit {
                background: #171b24; color: #d6deeb;
                border: 1px solid #303949; border-radius: 6px;
                padding: 10px; selection-background-color: #33415c;
            }
        """)
        editor_layout.addWidget(self.editor)

        # Output (bottom)
        output_box = QWidget()
        output_layout = QVBoxLayout(output_box)
        output_layout.setContentsMargins(0, 0, 0, 0)
        output_layout.addWidget(QLabel("OUTPUT"))

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setFont(QFont("Consolas", 11))
        self.output.setPlaceholderText("Your program output will appear here...")
        self.output.setStyleSheet("""
            QTextEdit {
                background: #11151c; color: #c3e88d;
                border: 1px solid #303949; border-radius: 6px;
                padding: 10px;
            }
        """)
        output_layout.addWidget(self.output)

        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(editor_box)
        splitter.addWidget(output_box)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter)

        self.setCentralWidget(central)

    def create_toolbar(self):
        toolbar = QToolBar()
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        new_action = QAction("New", self)
        new_action.triggered.connect(self.new_file)
        toolbar.addAction(new_action)

        add_action = QAction("Add File", self)
        add_action.triggered.connect(self.add_file)
        toolbar.addAction(add_action)

        save_action = QAction("Save", self)
        save_action.triggered.connect(self.save_file)
        toolbar.addAction(save_action)

        toolbar.addSeparator()

        run_action = QAction("▶ Run", self)
        run_action.triggered.connect(self.run_code)
        toolbar.addAction(run_action)

        clear_action = QAction("Clear Output", self)
        clear_action.triggered.connect(self.output.clear)
        toolbar.addAction(clear_action)

    def new_file(self):
        self.current_file = None
        self.editor.clear()
        self.output.clear()
        self.statusBar().showMessage("New file")

    def add_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Add Quantum file",
            "",
            "Quantum files (*.q *.qa *.txt);;All files (*)"
        )
        if not path:
            return

        try:
            self.editor.setPlainText(Path(path).read_text(encoding="utf-8"))
            self.current_file = path
            self.statusBar().showMessage(f"Loaded: {Path(path).name}", 3000)
        except Exception as error:
            QMessageBox.critical(self, "Could not open file", str(error))

    def save_file(self):
        if not self.current_file:
            path, _ = QFileDialog.getSaveFileName(
                self, "Save Quantum file", "program.q",
                "Quantum files (*.q);;Text files (*.txt);;All files (*)"
            )
            if not path:
                return
            self.current_file = path

        try:
            Path(self.current_file).write_text(
                self.editor.toPlainText(), encoding="utf-8"
            )
            self.statusBar().showMessage(
                f"Saved: {Path(self.current_file).name}", 3000
            )
        except Exception as error:
            QMessageBox.critical(self, "Could not save file", str(error))

    def run_code(self):
        source = self.editor.toPlainText()
        if not source.strip():
            QMessageBox.information(self, "Empty code", "Write or add a file first.")
            return

        if not Path(self.interpreter).exists():
            QMessageBox.critical(
                self, "Parser not found",
                f"Could not find the parser at:\n{self.interpreter}"
            )
            return

        self.output.clear()

        self.process = QProcess(self)
        self.process.setProgram(sys.executable)
        self.process.setArguments([str(self.interpreter)])
        self.process.setWorkingDirectory(str(Path(self.interpreter).parent))
        self.process.readyReadStandardOutput.connect(self.read_stdout)
        self.process.readyReadStandardError.connect(self.read_stderr)
        self.process.finished.connect(self.finished)
        self.process.start()

        if not self.process.waitForStarted(3000):
            self.output.append("Could not start the interpreter.")
            self.process = None
            return

        self.process.write(source.encode("utf-8"))
        self.process.closeWriteChannel()

    def read_stdout(self):
        if self.process:
            text = bytes(self.process.readAllStandardOutput()).decode(
                "utf-8", errors="replace"
            )
            self.output.moveCursor(QTextCursor.End)
            self.output.insertPlainText(text)

    def read_stderr(self):
        if self.process:
            text = bytes(self.process.readAllStandardError()).decode(
                "utf-8", errors="replace"
            )
            self.output.moveCursor(QTextCursor.End)
            self.output.insertPlainText(text)

    def finished(self, exit_code, exit_status):
        self.read_stdout()
        self.read_stderr()
        if exit_code != 0:
            self.output.append(f"\n\nError: process exited with code {exit_code}.")
        self.process = None


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = QuantumIDE()
    window.show()
    sys.exit(app.exec())