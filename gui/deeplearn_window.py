# ./DeepLearn/gui/deeplearn_window.py
# DeepLearn GUI (LLM + DB gating, full logging)
# Created By: David Kistner(Unconditional Love) at GlyphicMind Solutions LLC.



# system imports
from pathlib import Path
from typing import Optional, Callable
from PyQt5.QtCore import QObject, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTextEdit,
    QPushButton,
    QLabel,
    QFileDialog,
    QLineEdit,
    QMessageBox,
    QInputDialog,
)

# folder imports
from engine.deeplearn import DeepLearn
from engine.llm_engine import LLMEngine



# ======================================
# DEEP LEARN WORKER CLASS
# ======================================
class DeepLearnWorker(QObject):
    progress = pyqtSignal(str)
    finished = pyqtSignal(str)

    # ----------------
    # Initialize
    # ----------------
    def __init__(self, deeplearn: DeepLearn, path: str):
        super().__init__()
        self.deeplearn = deeplearn
        self.path = path
        self._current_path: Optional[str] = None

    # ----------------
    # Run
    # ----------------
    def run(self):
        def safe_log(msg: str):
            self.progress.emit(msg)

        original_log = self.deeplearn.log
        self.deeplearn.log = safe_log

        try:
            self.deeplearn.scan(self.path)
            self.finished.emit("✅ DeepLearn scan complete.")
        except Exception as e:
            self.finished.emit(f"⚠️ DeepLearn failed: {e}")
        finally:
            self.deeplearn.log = original_log



# ============================================
# DEEP LEARN WINDOW CLASS
# ============================================
class DeepLearnWindow(QWidget):
    # ----------------
    # Initialize
    # ----------------
    def __init__(
        self,
        parent=None,
        log: Optional[Callable[[str], None]] = None,
    ):
        super().__init__(parent)

        self._external_log = log or (lambda msg: print(msg))

        #window - UI
        self.setWindowTitle("GlyphicMind Solutions: DeepLearn — AI Database Builder")
        self.resize(900, 650)
        self._build_ui()


        # Load LLMEngine using local manifest.yaml
        self.model_manifest_path = (
            Path(__file__).parent.parent / "models" / "manifest.yaml"
        )

        self.llm_engine = LLMEngine(
            manifest_path=self.model_manifest_path,
            log=self._relay_log,
        )

        # DeepLearn engine receives LLMEngine instance
        self.deeplearn = DeepLearn(
            llm_engine=self.llm_engine,
            log=self._relay_log,
        )

        self._worker_thread: Optional[QThread] = None
        self._worker: Optional[QObject] = None

        self._load_models()


# ============================================
# Build Section
# ============================================
    # ------------------
    # Build UI
    # ------------------
    def _build_ui(self):
        """
            DeepLearn UI
                -select Database
                -select LLM
                -select pathing
                -control buttons
                -log and status windows
        """
        layout = QVBoxLayout(self)

        #--- LLM selector ---
        llm_row = QHBoxLayout()
        llm_label = QLabel("LLM Model:")
        self.llm_edit = QLineEdit()
        self.llm_edit.setReadOnly(True)
        #select llm button
        self.llm_btn = QPushButton("Select LLM…")
        self.llm_btn.clicked.connect(self._on_select_llm)
        #llm layout
        llm_row.addWidget(llm_label)
        llm_row.addWidget(self.llm_edit)
        llm_row.addWidget(self.llm_btn)
        layout.addLayout(llm_row)

        #--- DB selector ---
        db_row = QHBoxLayout()
        db_label = QLabel("Target Database (.db):")
        self.db_edit = QLineEdit()
        self.db_edit.setPlaceholderText("Select or create a database file...")
        self.db_edit.setReadOnly(True)
        #choose db button
        db_btn = QPushButton("Choose DB...")
        db_btn.clicked.connect(self._on_choose_db)
        #layout
        db_row.addWidget(db_label)
        db_row.addWidget(self.db_edit)
        db_row.addWidget(db_btn)
        layout.addLayout(db_row)

        #--- Path selector ---
        path_row = QHBoxLayout()
        path_label = QLabel("Target Directory:")
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Select a directory to scan...")
        self.path_edit.setReadOnly(True)
        #browse button
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._on_browse_clicked)
        #layout
        path_row.addWidget(path_label)
        path_row.addWidget(self.path_edit)
        path_row.addWidget(browse_btn)
        layout.addLayout(path_row)

        #--- Control buttons ---
        control_row = QHBoxLayout()
        #Start Scan Button
        self.start_btn = QPushButton("Start DeepLearn Scan")
        self.start_btn.clicked.connect(self._on_start_clicked)
        self.start_btn.setEnabled(False)
        #Pause Button
        self.pause_btn = QPushButton("Pause")
        self.pause_btn.clicked.connect(self._on_pause_clicked)
        self.pause_btn.setEnabled(False)
        #Resume Button
        self.resume_btn = QPushButton("Resume")
        self.resume_btn.clicked.connect(self._on_resume_clicked)
        self.resume_btn.setEnabled(False)
        #Stop Button
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.clicked.connect(self._on_stop_clicked)
        self.stop_btn.setEnabled(False)
        #Button Layout
        control_row.addWidget(self.start_btn)
        control_row.addWidget(self.pause_btn)
        control_row.addWidget(self.resume_btn)
        control_row.addWidget(self.stop_btn)
        layout.addLayout(control_row)

        #--- Log output ---
        log_label = QLabel("DeepLearn Output:")
        layout.addWidget(log_label)
        #log
        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        #log style
        self.log_edit.setStyleSheet(
            "background-color: rgba(0,0,0,200); color: cyan; font-family: monospace;"
        )
        layout.addWidget(self.log_edit, stretch=1)

        #--- Status ---
        self.status_label = QLabel("Ready. Select an LLM and a database to begin.")
        layout.addWidget(self.status_label)

    # --------------------------------------
    # LOAD MODELS
    # --------------------------------------
    def _load_models(self):
        """
            Loads Models from manifest.yaml
        """
        try:
            models = self.deeplearn.get_available_models()
            if not models:
                self._append_log("⚠️ No models found in manifest.")
            else:
                self._append_log(f"🧠 {len(models)} models available.")
        except Exception as e:
            self._append_log(f"⚠️ Failed to load models: {e}")


# ==========================================
# Selection Section
# ==========================================
    # -----------------------
    # On Select LLM
    # -----------------------
    def _on_select_llm(self):
        try:
            models = self.deeplearn.get_available_models()
        except Exception as e:
            QMessageBox.critical(self, "DeepLearn", f"Failed to load models: {e}")
            return

        if not models:
            QMessageBox.warning(self, "DeepLearn", "No models available.")
            return

        # Build a list of model keys
        items = [m["key"] for m in models]

        # Show a selection dialog
        key, ok = QInputDialog.getItem(
            self,
            "Select LLM Model",
            "Choose a model:",
            items,
            0,
            False
        )

        if not ok or not key:
            return

        self.deeplearn.set_model(key)
        self.llm_edit.setText(key)
        self._append_log(f"🧠 LLM selected: {key}")
        self._update_ready_state()

    # --------------------------------------
    # On Choose Database
    # --------------------------------------
    def _on_choose_db(self):
        """
            Database Selector
        """
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Select or Create DeepLearn Database",
            "",
            "SQLite DB (*.db);;All Files (*)",
        )
        if path:
            self.db_edit.setText(path)
            try:
                self.deeplearn.set_database(path)
                self._append_log(f"📚 Active DB: {path}")
                self.status_label.setText(f"Active DB: {path}")
                self._update_ready_state()
            except Exception as e:
                QMessageBox.critical(self, "DeepLearn", f"Failed to open DB: {e}")

    # --------------------------------------
    # On Browse Clicked
    # --------------------------------------
    def _on_browse_clicked(self):
        """
            Sets Directory For DeepLearn to Scan/Analyze
        """
        folder = QFileDialog.getExistingDirectory(self, "Select Directory for DeepLearn")
        if folder:
            self.path_edit.setText(folder)

    # --------------------------------------
    # Update Ready State
    # --------------------------------------
    def _update_ready_state(self):
        has_llm = bool(self.llm_edit.text().strip())
        has_db = bool(self.db_edit.text().strip())
        self.start_btn.setEnabled(has_llm and has_db)

        if has_llm and has_db:
            self.status_label.setText("Ready to scan.")
        elif not has_llm and not has_db:
            self.status_label.setText("Select an LLM and a database to begin.")
        elif not has_llm:
            self.status_label.setText("Select an LLM model.")
        else:
            self.status_label.setText("Select a database file.")


# ==============================================
# Runtime Section
# ==============================================
    # --------------------------------------
    # On Start Clicked
    # --------------------------------------
    def _on_start_clicked(self):
        db_path = self.db_edit.text().strip()
        if not db_path:
            QMessageBox.warning(self, "DeepLearn", "Please select a database file first.")
            return

        path = self.path_edit.text().strip()
        if not path:
            QMessageBox.warning(self, "DeepLearn", "Please select a directory to scan.")
            return

        self._current_path = path
        self._start_worker(DeepLearnWorker(self.deeplearn, path), f"Scanning: {path}")

        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.resume_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)

    # ------------------
    # Start Worker
    # ------------------
    def _start_worker(self, worker_obj, status_text):
        self.log_edit.clear()
        self.status_label.setText(status_text)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)

        self._worker_thread = QThread()
        self._worker = worker_obj
        self._worker.moveToThread(self._worker_thread)

        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker_thread.started.connect(self._worker.run)

        self._worker_thread.start()

    # ---------------------
    # On Stop Clicked
    # ---------------------
    def _on_stop_clicked(self):
        try:
            self.deeplearn.stop()
            self._append_log("🛑 Stop requested… waiting for DeepLearn to halt.")
            self.status_label.setText("Stop requested…")
            self.stop_btn.setEnabled(False)
            self.pause_btn.setEnabled(False)
            self.resume_btn.setEnabled(False)
        except Exception as e:
            self._append_log(f"⚠️ Failed to stop DeepLearn: {e}")
            self.status_label.setText(f"Failed to stop: {e}")

    # ----------------------
    # On Progress
    # ----------------------
    def _on_progress(self, msg: str):
        self._append_log(msg)

    # ----------------------
    # On Finished
    # ----------------------
    def _on_finished(self, msg: str):
        self._append_log("\n=== DeepLearn Finished ===")
        self._append_log(msg)
        self.status_label.setText(msg)

        if self._worker_thread:
            self._worker_thread.quit()
            self._worker_thread.wait()
            self._worker_thread = None
            self._worker = None

        self.start_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.resume_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)

        QMessageBox.information(self, "DeepLearn", msg)

    # ----------------------
    # On Pause Clicked
    # ----------------------
    def _on_pause_clicked(self):
        try:
            self.deeplearn.pause()
            self._append_log("⏸️ Pause requested… will pause after current file.")
            self.status_label.setText("Pause requested…")
            self.pause_btn.setEnabled(False)
            self.resume_btn.setEnabled(True)
        except Exception as e:
            self._append_log(f"⚠️ Failed to pause DeepLearn: {e}")
            self.status_label.setText(f"Failed to pause: {e}")

    # ----------------------
    # On Resume Clicked
    # ----------------------
    def _on_resume_clicked(self):
        if not self._current_path:
            QMessageBox.warning(self, "DeepLearn", "No active scan to resume.")
            return

        self._append_log("▶️ Resuming DeepLearn scan…")
        self.status_label.setText("Resuming scan…")

        # spin up a new worker; DeepLearn will continue from its saved index
        self._start_worker(DeepLearnWorker(self.deeplearn, self._current_path), f"Resuming: {self._current_path}")

        self.pause_btn.setEnabled(True)
        self.resume_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)


# ======================================
# LOGGING
# ======================================
    # ----------------------
    # Append Log
    # ----------------------
    def _append_log(self, text: str):
        self.log_edit.append(text)
        self.log_edit.verticalScrollBar().setValue(
            self.log_edit.verticalScrollBar().maximum()
        )
        self._external_log(text)

    # ----------------------
    # Relay Log
    # ----------------------
    def _relay_log(self, msg: str):
        self._append_log(msg)
