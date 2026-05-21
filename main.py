# ./DeepLearn/main.py
# DeepLearn Entry Point (GUI Only)
# Created By: David Kistner(Unconditional Love) at GlyphicMind Solutions LLC.



# system imports
import sys
from pathlib import Path
from PyQt5.QtWidgets import QApplication

# folder imports
from gui.deeplearn_window import DeepLearnWindow



# -------------------------------
# MAIN ENTRY POINT
# -------------------------------
def main():
    app = QApplication(sys.argv)
    window = DeepLearnWindow()
    window.show()
    sys.exit(app.exec_())

# --------------------------------------
# RUN
# --------------------------------------
if __name__ == "__main__":
    main()

