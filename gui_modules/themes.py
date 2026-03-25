# Цвета выделения строки для каждой темы
SELECTION_COLORS = {
    'dark': "#2d2d30",
    'light': "#e8e8e8",
    'blue': "#d0e4ff",
    'green': "#e0f0e0",
    'high_contrast': "#443d00",
    'absolute_white': "#f0f0f0",
    'absolute_black': "#1a1a1a",
    'github_light': "#d4eaff",
    'github_dark': "#22466b",
    'sepia': "#eee8d5",
    'nordic': "#434c5e",
    'pink': "#fce4ec",
    'toxic': "#2d0059",  # Темно-фиолетовый, выделяющийся на фоне
    'chaos': "#ff0055",  # Вырвиглазный розово-красный
    'cosmic': "#1a0033",  # Глубокий космический фиолетовый
    'chaos_ultra': "#ff0000"  # Стартовый цвет, будет меняться динамически
}

# Основные QSS стили
THEMES = {
    'dark': """
        QMainWindow, QWidget { background-color: #1e1e1e; color: #d4d4d4; }
        QPlainTextEdit { background-color: #1e1e1e; color: #d4d4d4; border: none; font-family: Consolas; selection-background-color: #264f78; }
        QTreeWidget, QListWidget { background-color: #252526; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #569cd6; }
        QListWidget::item:hover { background: #3e3e42; }
        QSplitter::handle { background-color: #333; }
        QTabWidget::pane { border: none; }
        QTabBar::tab { background-color: #2d2d2d; color: #969696; padding: 7px 15px; margin: 0; font-size: 11px; border: none; }
        QTabBar::tab:hover { background-color: #3e3e42; }
        QTabBar::tab:selected { background-color: #1e1e1e; color: #e0e0e0; border-bottom: 2px solid #007acc; }
        QToolBar { background: #333; border-bottom: 1px solid #000; }
        QStatusBar { background: #2d2d2d; color: #d4d4d4; border-top: 1px solid #333; }

        QScrollBar:vertical { background: #1a1a1a; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #424242; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #555555; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #1a1a1a; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #424242; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #555555; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QTabWidget::pane { border: 1px solid #333333; }
        QTreeWidget::item:selected { background: transparent; color: #569cd6; }
        QTreeWidget::item:hover { background: #3e3e42; }
        QLineEdit { background-color: #3c3c3c; color: #d4d4d4; border: 1px solid #555555; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #007acc; }
        QComboBox { background-color: #3c3c3c; color: #d4d4d4; border: 1px solid #555555; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #3c3c3c; color: #d4d4d4; border: 1px solid #555555; border-radius: 3px; padding: 2px 5px; }
    """,
    'light': """
        QMainWindow, QWidget { background-color: #f0f0f0; color: #000; }
        QPlainTextEdit { background-color: #fff; color: #000; border: none; font-family: Consolas; selection-background-color: #add6ff; }
        QTreeWidget, QListWidget { background-color: #fff; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #007acc; }
        QListWidget::item:hover { background: #e5e5e5; }
        QTabBar::tab { background: #e0e0e0; padding: 8px 12px; }
        QTabBar::tab:selected { background: #fff; }
        QStatusBar { background: #f3f3f3; color: #616161; border-top: 1px solid #ddd; }

        QScrollBar:vertical { background: #ececec; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #c1c1c1; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #a8a8a8; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #ececec; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #c1c1c1; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #a8a8a8; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #d0d0d0; }
        QTabWidget::pane { border: 1px solid #d0d0d0; }
        QTreeWidget::item:selected { background: transparent; color: #007acc; }
        QTreeWidget::item:hover { background: #e5e5e5; }
        QLineEdit { background-color: #ffffff; color: #000000; border: 1px solid #d0d0d0; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #0078d4; }
        QComboBox { background-color: #ffffff; color: #000000; border: 1px solid #d0d0d0; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #ffffff; color: #000000; border: 1px solid #d0d0d0; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #e8e8e8; color: #333333; border: 1px solid #d0d0d0; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #d8d8d8; border-color: #0078d4; }
    """,
    'blue': """
        QMainWindow, QWidget { background-color: #e6f3ff; color: #000; }
        QPlainTextEdit { background-color: #fff; color: #000; border: none; font-family: Consolas; selection-background-color: #add6ff; }
        QTreeWidget, QListWidget { background-color: #f0f8ff; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #0056b3; }
        QListWidget::item:hover { background: #cce5ff; }
        QTabBar::tab { background: #add6ff; padding: 8px 12px; }
        QTabBar::tab:selected { background: #fff; border-top: 2px solid #007acc; }
        QStatusBar { background: #3399ff; color: white; }

        QScrollBar:vertical { background: #cce5ff; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #7ab8e8; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #5a9cd0; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #cce5ff; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #7ab8e8; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #5a9cd0; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #add6ff; }
        QTabWidget::pane { border: 1px solid #add6ff; }
        QTreeWidget::item:selected { background: transparent; color: #0056b3; }
        QTreeWidget::item:hover { background: #cce5ff; }
        QLineEdit { background-color: #ffffff; color: #000000; border: 1px solid #add6ff; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #0056b3; }
        QComboBox { background-color: #ffffff; color: #000000; border: 1px solid #add6ff; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #ffffff; color: #000000; border: 1px solid #add6ff; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #e6f3ff; color: #0056b3; border: 1px solid #add6ff; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #cce5ff; border-color: #0056b3; }
    """,
    'green': """
        QMainWindow, QWidget { background-color: #f0fff0; color: #000; }
        QPlainTextEdit { background-color: #fff; color: #000; border: none; font-family: Consolas; selection-background-color: #90ee90; }
        QTreeWidget, QListWidget { background-color: #f5fff5; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #228b22; }
        QListWidget::item:hover { background: #d0f0d0; }
        QTabBar::tab { background: #90ee90; padding: 8px 12px; }
        QTabBar::tab:selected { background: #fff; border-top: 2px solid #228b22; }
        QStatusBar { background: #228b22; color: white; }

        QScrollBar:vertical { background: #d0f0d0; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #80c080; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #5aab5a; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #d0f0d0; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #80c080; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #5aab5a; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #90ee90; }
        QTabWidget::pane { border: 1px solid #90ee90; }
        QTreeWidget::item:selected { background: transparent; color: #228b22; }
        QTreeWidget::item:hover { background: #d0f0d0; }
        QLineEdit { background-color: #ffffff; color: #000000; border: 1px solid #90ee90; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #228b22; }
        QComboBox { background-color: #ffffff; color: #000000; border: 1px solid #90ee90; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #ffffff; color: #000000; border: 1px solid #90ee90; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #f0fff0; color: #228b22; border: 1px solid #90ee90; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #d0f0d0; border-color: #228b22; }
    """,
    'high_contrast': """
        QMainWindow, QWidget { background-color: #000; color: #fff; }
        QPlainTextEdit { background-color: #000; color: #fff; border: 1px solid #f2cc60; font-family: Consolas; selection-background-color: #f2cc60; selection-color: #000; }
        QTreeWidget, QListWidget { background-color: #000; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #f2cc60; }
        QListWidget::item:hover { background: #333; }
        QTabBar::tab { background: #333; color: #fff; padding: 8px 12px; border: 1px solid #f2cc60; }
        QTabBar::tab:selected { background: #000; color: #f2cc60; border-top: 3px solid #f2cc60; }
        QToolBar { background: #000; border-bottom: 2px solid #f2cc60; }
        QStatusBar { background: #000; color: #f2cc60; border-top: 2px solid #f2cc60; font-weight: bold; }

        QScrollBar:vertical { background: #000000; width: 10px; border-radius: 0; border: 1px solid #f2cc60; }
        QScrollBar::handle:vertical { background: #f2cc60; border-radius: 0; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #ffdd80; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #000000; height: 10px; border-radius: 0; border: 1px solid #f2cc60; }
        QScrollBar::handle:horizontal { background: #f2cc60; border-radius: 0; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #ffdd80; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #f2cc60; }
        QTabWidget::pane { border: 2px solid #f2cc60; }
        QTreeWidget::item:selected { background: transparent; color: #f2cc60; }
        QTreeWidget::item:hover { background: #333333; }
        QLineEdit { background-color: #000000; color: #ffffff; border: 1px solid #f2cc60; border-radius: 0; padding: 2px 5px; }
        QLineEdit:focus { border-color: #ffdd80; border-width: 2px; }
        QComboBox { background-color: #000000; color: #ffffff; border: 1px solid #f2cc60; border-radius: 0; padding: 2px 5px; }
        QSpinBox { background-color: #000000; color: #ffffff; border: 1px solid #f2cc60; border-radius: 0; padding: 2px 5px; }
        QPushButton { background-color: #000000; color: #ffffff; border: 1px solid #f2cc60; border-radius: 0; padding: 4px 8px; }
        QPushButton:hover { background-color: #333333; color: #f2cc60; }
    """,
    'absolute_white': """
        QMainWindow, QWidget { background-color: #ffffff; color: #000000; }
        QPlainTextEdit { background-color: #ffffff; color: #000000; border: 1px solid #eeeeee; font-family: Consolas; selection-background-color: #e0e0e0; }
        QTreeWidget, QListWidget { background-color: #ffffff; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #000000; text-decoration: underline; }
        QListWidget::item:hover { background: #f0f0f0; }
        QTabBar::tab { background: #fdfdfd; color: #000; padding: 8px 12px; border: 1px solid #eeeeee; }
        QTabBar::tab:selected { background: #ffffff; border-bottom: 2px solid #000000; }
        QToolBar { background: #ffffff; border-bottom: 1px solid #eeeeee; }
        QStatusBar { background: #ffffff; color: #000000; border-top: 1px solid #eeeeee; }

        QScrollBar:vertical { background: #f5f5f5; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #c0c0c0; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #999999; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #f5f5f5; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #c0c0c0; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #999999; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #e0e0e0; }
        QTabWidget::pane { border: 1px solid #eeeeee; }
        QTreeWidget::item:selected { background: transparent; color: #000000; text-decoration: underline; }
        QTreeWidget::item:hover { background: #f0f0f0; }
        QLineEdit { background-color: #ffffff; color: #000000; border: 1px solid #cccccc; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #000000; border-width: 2px; }
        QComboBox { background-color: #ffffff; color: #000000; border: 1px solid #cccccc; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #ffffff; color: #000000; border: 1px solid #cccccc; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #f5f5f5; color: #000000; border: 1px solid #cccccc; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #e8e8e8; border-color: #000000; }
    """,
    'absolute_black': """
        QMainWindow, QWidget { background-color: #000000; color: #ffffff; }
        QPlainTextEdit { background-color: #000000; color: #ffffff; border: 1px solid #333333; font-family: Consolas; selection-background-color: #444444; }
        QTreeWidget, QListWidget { background-color: #000000; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #ffffff; font-weight: bold; }
        QListWidget::item:hover { background: #222222; }
        QTabBar::tab { background: #111111; color: #888888; padding: 8px 12px; }
        QTabBar::tab:selected { background: #000000; color: #ffffff; border-bottom: 2px solid #ffffff; }
        QToolBar { background: #000000; border-bottom: 1px solid #333333; }
        QStatusBar { background: #000000; color: #ffffff; border-top: 1px solid #333333; }

        QScrollBar:vertical { background: #0a0a0a; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #333333; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #555555; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #0a0a0a; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #333333; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #555555; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #222222; }
        QTabWidget::pane { border: 1px solid #333333; }
        QTreeWidget::item:selected { background: transparent; color: #ffffff; font-weight: bold; }
        QTreeWidget::item:hover { background: #1a1a1a; }
        QLineEdit { background-color: #000000; color: #ffffff; border: 1px solid #333333; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #ffffff; }
        QComboBox { background-color: #000000; color: #ffffff; border: 1px solid #333333; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #000000; color: #ffffff; border: 1px solid #333333; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #111111; color: #ffffff; border: 1px solid #333333; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #222222; border-color: #ffffff; }
    """,
    'github_light': """
        QMainWindow, QWidget { background-color: #ffffff; color: #1f2328; }
        QPlainTextEdit { background-color: #ffffff; color: #1f2328; border: 1px solid #d0d7de; font-family: 'Segoe UI', sans-serif; selection-background-color: #add6ff; }
        QTreeWidget, QListWidget { background-color: transparent; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #0969da; }
        QListWidget::item:hover { background: #f3f4f6; }
        QTabBar::tab { background: #f6f8fa; color: #1f2328; border: 1px solid #d0d7de; padding: 8px 12px; }
        QTabBar::tab:selected { background: #ffffff; border-bottom: 2px solid #fd8c73; font-weight: 600; }
        QToolBar { background: #f6f8fa; border-bottom: 1px solid #d0d7de; spacing: 5px; }
        QPushButton { background-color: #f6f8fa; border: 1px solid #d0d7de; border-radius: 6px; padding: 5px; color: #24292f; }
        QPushButton:hover { background-color: #f3f4f6; }
        QStatusBar { background: #f6f8fa; color: #57606a; border-top: 1px solid #d0d7de; }

        QScrollBar:vertical { background: #f6f8fa; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #c8c8c8; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #aaaaaa; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #f6f8fa; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #c8c8c8; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #aaaaaa; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #d0d7de; }
        QTabWidget::pane { border: 1px solid #d0d7de; }
        QTreeWidget::item:selected { background: transparent; color: #0969da; }
        QTreeWidget::item:hover { background: #f3f4f6; }
        QLineEdit { background-color: #ffffff; color: #24292f; border: 1px solid #d0d7de; border-radius: 6px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #0969da; }
        QComboBox { background-color: #ffffff; color: #24292f; border: 1px solid #d0d7de; border-radius: 6px; padding: 2px 5px; }
        QSpinBox { background-color: #ffffff; color: #24292f; border: 1px solid #d0d7de; border-radius: 6px; padding: 2px 5px; }
    """,
    'github_dark': """
        QMainWindow, QWidget { background-color: #0d1117; color: #c9d1d9; }
        QPlainTextEdit { background-color: #0d1117; color: #c9d1d9; border: 1px solid #30363d; font-family: 'Consolas'; selection-background-color: #264f78; }
        QTreeWidget, QListWidget { background-color: transparent; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #58a6ff; }
        QListWidget::item:hover { background: #21262d; }
        QTabBar::tab { background: #161b22; color: #8b949e; border: 1px solid #30363d; padding: 8px 12px; }
        QTabBar::tab:selected { background: #0d1117; color: #f0f6fc; border-bottom: 2px solid #f78166; }
        QToolBar { background: #161b22; border-bottom: 1px solid #30363d; }
        QPushButton { background-color: #21262d; border: 1px solid #30363d; border-radius: 6px; color: #c9d1d9; }
        QPushButton:hover { background-color: #30363d; }
        QStatusBar { background: #161b22; color: #8b949e; border-top: 1px solid #30363d; }

        QScrollBar:vertical { background: #0d1117; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #30363d; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #484f58; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #0d1117; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #30363d; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #484f58; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #21262d; }
        QTabWidget::pane { border: 1px solid #30363d; }
        QTreeWidget::item:selected { background: transparent; color: #58a6ff; }
        QTreeWidget::item:hover { background: #21262d; }
        QLineEdit { background-color: #0d1117; color: #c9d1d9; border: 1px solid #30363d; border-radius: 6px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #58a6ff; }
        QComboBox { background-color: #0d1117; color: #c9d1d9; border: 1px solid #30363d; border-radius: 6px; padding: 2px 5px; }
        QSpinBox { background-color: #0d1117; color: #c9d1d9; border: 1px solid #30363d; border-radius: 6px; padding: 2px 5px; }
    """,
    'sepia': """
        QMainWindow, QWidget { background-color: #fdf6e3; color: #433422; }
        QPlainTextEdit { 
            background-color: #fdf6e3; 
            color: #433422; 
            border: none; 
            font-family: Consolas; 
            selection-background-color: #eee8d5; 
        }
        QTreeWidget, QListWidget { background-color: transparent; border: none; outline: 0; }
        QListWidget::item:selected { background: transparent; color: #b58900; }
        QListWidget::item:hover { background: #e9e0c9; }
        QTabBar::tab { background: #e9e0c9; padding: 8px 12px; color: #5c4b37; }
        QTabBar::tab:selected { background: #fdf6e3; border-bottom: 2px solid #b58900; }
        QStatusBar { background: #e9e0c9; color: #5c4b37; border-top: 1px solid #d3c6aa; }
        QLineEdit { background-color: #fdf6e3; border: 1px solid #d3c6aa; color: #433422; padding: 2px; }
        QPushButton { background-color: #e9e0c9; border: 1px solid #d3c6aa; padding: 4px; }
        QPushButton:hover { background-color: #dfd5bb; }

        QScrollBar:vertical { background: #ede4cd; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #c5b99a; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #b0a080; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #ede4cd; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #c5b99a; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #b0a080; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #d3c6aa; }
        QTabWidget::pane { border: 1px solid #d3c6aa; }
        QTreeWidget::item:selected { background: transparent; color: #b58900; }
        QTreeWidget::item:hover { background: #e9e0c9; }
    """,
    'nordic': """
        QMainWindow, QWidget { background-color: #2e3440; color: #d8dee9; }
        QPlainTextEdit { 
            background-color: #3b4252; 
            color: #eceff4; 
            border: none; 
            font-family: 'Consolas', 'Cascadia Code', monospace; 
            selection-background-color: #4c566a; 
        }
        QTreeWidget, QListWidget { background-color: #3b4252; border: none; outline: 0; color: #d8dee9; }
        QListWidget::item:selected { background: transparent; color: #88c0d0; font-weight: bold; }
        QListWidget::item:hover { background: #434c5e; }
        QTabBar::tab { background: #2e3440; color: #d8dee9; padding: 8px 12px; border: 1px solid #3b4252; }
        QTabBar::tab:selected { background: #3b4252; border-bottom: 2px solid #88c0d0; }
        QStatusBar { background: #2e3440; color: #9299ad; border-top: 1px solid #3b4252; }

        QScrollBar:vertical { background: #252c3a; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #4c566a; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #606c80; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #252c3a; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #4c566a; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #606c80; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #3b4252; }
        QTabWidget::pane { border: 1px solid #3b4252; }
        QTreeWidget::item:selected { background: transparent; color: #88c0d0; font-weight: bold; }
        QTreeWidget::item:hover { background: #434c5e; }
        QLineEdit { background-color: #3b4252; color: #eceff4; border: 1px solid #4c566a; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #88c0d0; }
        QComboBox { background-color: #3b4252; color: #eceff4; border: 1px solid #4c566a; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #3b4252; color: #eceff4; border: 1px solid #4c566a; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #3b4252; color: #eceff4; border: 1px solid #4c566a; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #434c5e; border-color: #88c0d0; }
    """,
    
    'pink': """
        QMainWindow, QWidget { background-color: #fff0f5; color: #4a4a4a; }
        QPlainTextEdit { 
            background-color: #ffffff; 
            color: #5d5d5d; 
            border: 1px solid #f8bbd0; 
            font-family: 'Consolas', 'Cascadia Code', monospace; 
            selection-background-color: #fce4ec; 
        }
        QTreeWidget, QListWidget { background-color: #ffffff; border: none; outline: 0; color: #4a4a4a; }
        QListWidget::item:selected { background: transparent; color: #ec407a; font-weight: bold; }
        QListWidget::item:hover { background: #fce4ec; }
        QTabBar::tab { background: #f8bbd0; color: #880e4f; padding: 8px 12px; border: 1px solid #f48fb1; }
        QTabBar::tab:selected { background: #ffffff; border-bottom: 2px solid #ec407a; }
        QStatusBar { background: #f8bbd0; color: #880e4f; border-top: 1px solid #f48fb1; }

        QScrollBar:vertical { background: #fce4ec; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #f4a0c0; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #e07090; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #fce4ec; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #f4a0c0; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #e07090; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #f8bbd0; }
        QTabWidget::pane { border: 1px solid #f48fb1; }
        QTreeWidget::item:selected { background: transparent; color: #ec407a; font-weight: bold; }
        QTreeWidget::item:hover { background: #fce4ec; }
        QLineEdit { background-color: #ffffff; color: #5d5d5d; border: 1px solid #f8bbd0; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #ec407a; }
        QComboBox { background-color: #ffffff; color: #5d5d5d; border: 1px solid #f8bbd0; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #ffffff; color: #5d5d5d; border: 1px solid #f8bbd0; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #fff0f5; color: #880e4f; border: 1px solid #f48fb1; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #fce4ec; border-color: #ec407a; }
    """,
    
    'toxic': """
            QMainWindow, QWidget { background-color: #0d001a; color: #22ff00; }
            QPlainTextEdit { 
                background-color: #1a0033; 
                color: #22ff00; 
                border: 1px solid #9d00ff; 
                font-family: 'Consolas', 'Cascadia Code', monospace; 
                selection-background-color: #3d007a; 
            }
            QTreeWidget, QListWidget { background-color: #1a0033; border: none; outline: 0; color: #22ff00; }
            QListWidget::item:selected { background: transparent; color: #9d00ff; font-weight: bold; }
            QListWidget::item:hover { background: #2d0059; }
            QTabBar::tab { background: #0d001a; color: #9d00ff; padding: 8px 12px; border: 1px solid #2d0059; }
            QTabBar::tab:selected { background: #1a0033; border-bottom: 2px solid #22ff00; }
            QStatusBar { background: #0d001a; color: #9d00ff; border-top: 1px solid #2d0059; }

        QScrollBar:vertical { background: #0d001a; width: 8px; border-radius: 4px; border: 1px solid #3d007a; }
        QScrollBar::handle:vertical { background: #3d007a; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #5a00b0; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #0d001a; height: 8px; border-radius: 4px; border: 1px solid #3d007a; }
        QScrollBar::handle:horizontal { background: #3d007a; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #5a00b0; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #2d0059; }
        QTabWidget::pane { border: 1px solid #9d00ff; }
        QTreeWidget::item:selected { background: transparent; color: #9d00ff; font-weight: bold; }
        QTreeWidget::item:hover { background: #2d0059; }
        QLineEdit { background-color: #1a0033; color: #22ff00; border: 1px solid #9d00ff; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #22ff00; }
        QComboBox { background-color: #1a0033; color: #22ff00; border: 1px solid #9d00ff; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #1a0033; color: #22ff00; border: 1px solid #9d00ff; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #1a0033; color: #22ff00; border: 1px solid #9d00ff; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #2d0059; border-color: #22ff00; }
    """,
        
    'chaos': """
        QMainWindow, QWidget { background-color: #3d0016; color: #00ff00; }
        QPlainTextEdit { 
            background-color: #00004d; 
            color: #ffff00; 
            border: 3px double #ff00ff; 
            font-family: 'Comic Sans MS', cursive; 
            font-size: 13px; 
            selection-background-color: #ffffff; 
            selection-color: #ff0000;
        }
        QTreeWidget, QListWidget { background-color: #1a3300; border: 2px solid #00ffff; color: #ff9900; }
        QListWidget::item:selected { background: #ff00ff; color: #000000; font-weight: bold; }
        QListWidget::item:hover { background: #4d4d00; color: #ffffff; }
        QTabBar::tab { background: #330033; color: #00ff99; padding: 10px; border: 1px dashed #ffcc00; }
        QTabBar::tab:selected { background: #ff5500; border-bottom: 4px solid #ffffff; }
        QStatusBar { background: #004d4d; color: #ff007f; border-top: 2px solid #7fff00; }

        QScrollBar:vertical { background: #00004d; width: 10px; border: 1px solid #ff00ff; }
        QScrollBar::handle:vertical { background: #ff00ff; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #cc00cc; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #00004d; height: 10px; border: 1px solid #ff00ff; }
        QScrollBar::handle:horizontal { background: #ff00ff; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #cc00cc; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #ff00ff; }
        QTabWidget::pane { border: 3px double #ff00ff; }
        QTreeWidget::item:selected { background: #ff00ff; color: #000000; font-weight: bold; }
        QTreeWidget::item:hover { background: #4d4d00; color: #ffffff; }
        QLineEdit { background-color: #00004d; color: #ffff00; border: 2px dashed #ff00ff; padding: 2px 5px; }
        QLineEdit:focus { border-color: #00ff00; }
        QComboBox { background-color: #00004d; color: #ffff00; border: 2px solid #ff00ff; padding: 2px 5px; }
        QSpinBox { background-color: #00004d; color: #ffff00; border: 2px solid #ff00ff; padding: 2px 5px; }
    """,
    
    'chaos_ultra': """
        QMainWindow, QWidget { background-color: #000000; color: #ffffff; }
        QPlainTextEdit { background-color: #000000; color: #ffffff; border: 1px solid #ffffff; font-family: Consolas; }
        QTreeWidget, QListWidget { background-color: #000000; border: none; color: #ffffff; }
        QTabBar::tab { background: #111111; color: #ffffff; padding: 8px 12px; }
        QTabBar::tab:selected { background: #222222; color: #ffffff; }
        QStatusBar { background: #000000; color: #ffffff; }
    """,

    'cosmic': """
        QMainWindow, QWidget { background-color: #0a0015; color: #b0e0ff; }
        QPlainTextEdit { 
            background-color: #0f001a; 
            color: #00d4ff; 
            border: none; 
            font-family: 'Courier New', monospace; 
            selection-background-color: #2a0052; 
        }
        QTreeWidget, QListWidget { background-color: #0f001a; border: none; outline: 0; color: #00d4ff; }
        QListWidget::item:selected { background: transparent; color: #ff6ec7; font-weight: bold; }
        QListWidget::item:hover { background: #1a003d; }
        QTabBar::tab { background: #1a003d; color: #6ec7ff; padding: 8px 12px; border: 1px solid #3d0066; }
        QTabBar::tab:selected { background: #0f001a; color: #00d4ff; border-bottom: 2px solid #ff6ec7; }
        QToolBar { background: #0f001a; border-bottom: 1px solid #3d0066; }
        QStatusBar { background: #1a003d; color: #6ec7ff; border-top: 1px solid #3d0066; }

        QScrollBar:vertical { background: #0a0015; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #3d0066; border-radius: 4px; min-height: 20px; }
        QScrollBar::handle:vertical:hover { background: #6a00b0; }
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
        QScrollBar:horizontal { background: #0a0015; height: 8px; border-radius: 4px; }
        QScrollBar::handle:horizontal { background: #3d0066; border-radius: 4px; min-width: 20px; }
        QScrollBar::handle:horizontal:hover { background: #6a00b0; }
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
        QSplitter::handle { background-color: #1a003d; }
        QTabWidget::pane { border: 1px solid #3d0066; }
        QTreeWidget::item:selected { background: transparent; color: #ff6ec7; font-weight: bold; }
        QTreeWidget::item:hover { background: #1a003d; }
        QLineEdit { background-color: #0f001a; color: #00d4ff; border: 1px solid #3d0066; border-radius: 3px; padding: 2px 5px; }
        QLineEdit:focus { border-color: #ff6ec7; }
        QComboBox { background-color: #0f001a; color: #00d4ff; border: 1px solid #3d0066; border-radius: 3px; padding: 2px 5px; }
        QSpinBox { background-color: #0f001a; color: #00d4ff; border: 1px solid #3d0066; border-radius: 3px; padding: 2px 5px; }
        QPushButton { background-color: #0f001a; color: #00d4ff; border: 1px solid #3d0066; border-radius: 3px; padding: 4px 8px; }
        QPushButton:hover { background-color: #1a003d; border-color: #ff6ec7; }
    """
}

# ═════════════════════════════════════════════════════════════════
# ChaosUltra — генератор рандомных стилей / ChaosUltra — random styles generator
# ═════════════════════════════════════════════════════════════════

import random as _random

def _rnd_color():
    """Возвращает абсолютно случайный hex-цвет #rrggbb"""
    return "#{:06x}".format(_random.randint(0x000000, 0xFFFFFF))

def generate_chaos_ultra_qss():
    """
    Генерирует полностью рандомный QSS для темы ChaosUltra.
    Каждый вызов = уникальная цветовая катастрофа.
    """
    # Обновляем SELECTION_COLORS на лету
    SELECTION_COLORS['chaos_ultra'] = _rnd_color()

    return f"""
        QMainWindow, QWidget {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
        }}
        QPlainTextEdit {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
            border: {_random.randint(1,5)}px {_random.choice(['solid','dashed','dotted','double'])} {_rnd_color()};
            font-family: {_random.choice(["'Consolas'", "'Comic Sans MS'", "'Courier New'", "'Arial'", "'Impact'"])};
            font-size: {_random.randint(10, 16)}px;
            selection-background-color: {_rnd_color()};
            selection-color: {_rnd_color()};
        }}
        QTreeWidget, QListWidget {{
            background-color: {_rnd_color()};
            border: {_random.randint(1,3)}px solid {_rnd_color()};
            outline: 0;
            color: {_rnd_color()};
        }}
        QListWidget::item:selected {{
            background: {_rnd_color()};
            color: {_rnd_color()};
            font-weight: bold;
        }}
        QListWidget::item:hover {{
            background: {_rnd_color()};
            color: {_rnd_color()};
        }}
        QTabWidget::pane {{
            border: {_random.randint(1,4)}px {_random.choice(['solid','dashed','dotted'])} {_rnd_color()};
        }}
        QTabBar::tab {{
            background: {_rnd_color()};
            color: {_rnd_color()};
            padding: {_random.randint(5,14)}px {_random.randint(8,20)}px;
            border: 1px {_random.choice(['solid','dashed'])} {_rnd_color()};
        }}
        QTabBar::tab:selected {{
            background: {_rnd_color()};
            color: {_rnd_color()};
            border-bottom: {_random.randint(2,5)}px solid {_rnd_color()};
        }}
        QToolBar {{
            background: {_rnd_color()};
            border-bottom: {_random.randint(1,4)}px solid {_rnd_color()};
            spacing: {_random.randint(2,10)}px;
        }}
        QStatusBar {{
            background: {_rnd_color()};
            color: {_rnd_color()};
            border-top: {_random.randint(1,4)}px solid {_rnd_color()};
        }}
        QSplitter::handle {{
            background-color: {_rnd_color()};
        }}
        QPushButton {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
            border: {_random.randint(1,3)}px {_random.choice(['solid','dashed','dotted'])} {_rnd_color()};
            border-radius: {_random.randint(0,10)}px;
            padding: {_random.randint(3,8)}px;
        }}
        QPushButton:hover {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
        }}
        QScrollBar:vertical {{
            background: {_rnd_color()};
            width: {_random.randint(8,20)}px;
        }}
        QScrollBar::handle:vertical {{
            background: {_rnd_color()};
            min-height: 20px;
            border-radius: {_random.randint(0,6)}px;
        }}
        QScrollBar:horizontal {{
            background: {_rnd_color()};
            height: {_random.randint(8,20)}px;
        }}
        QScrollBar::handle:horizontal {{
            background: {_rnd_color()};
            min-width: 20px;
        }}
        QMenuBar {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
        }}
        QMenuBar::item:selected {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
        }}
        QMenu {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
            border: 1px solid {_rnd_color()};
        }}
        QMenu::item:selected {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
        }}
        QLineEdit {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
            border: {_random.randint(1,3)}px solid {_rnd_color()};
            border-radius: {_random.randint(0,6)}px;
        }}
        QComboBox {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
            border: 1px solid {_rnd_color()};
        }}
        QSpinBox {{
            background-color: {_rnd_color()};
            color: {_rnd_color()};
            border: 1px solid {_rnd_color()};
        }}
        QCheckBox {{
            color: {_rnd_color()};
        }}
        QGroupBox {{
            color: {_rnd_color()};
            border: {_random.randint(1,3)}px {_random.choice(['solid','dashed'])} {_rnd_color()};
            border-radius: {_random.randint(0,8)}px;
            margin-top: 8px;
        }}
        QGroupBox::title {{
            color: {_rnd_color()};
            background-color: {_rnd_color()};
        }}
    """

# ═════════════════════════════════════════════════════════════════
# HTML шаблон / HTML template
# ═════════════════════════════════════════════════════════════════

HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
    <script src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/marked@4/marked.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/atom-one-dark.min.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
    <script src="qrc:///qtwebchannel/qwebchannel.js"></script>

    <style>
        body { 
            font-family: 'Segoe UI', -apple-system, sans-serif; 
            padding: 30px; 
            line-height: 1.6; 
            color: #333; 
            max-width: 900px;
            margin: 0 auto;
            transition: background 0.2s ease, color 0.2s ease;
        }
        
        /* ═══════════════════════════════════════════════════
           YAML FRONT MATTER — базовые стили виджета
           CSS-переменные задаются в каждой теме ниже
           ═══════════════════════════════════════════════════ */

        /* Контейнер .yaml-metadata */
        .yaml-metadata {
            --yaml-key-color:   #007acc;   /* переопределяется в каждой теме */
            --yaml-bool-true:   #4ec94e;
            --yaml-bool-false:  #e06c75;
            --yaml-num:         #b5cea8;
            --yaml-null:        rgba(128,128,128,0.65);
            --yaml-tag-bg:      rgba(128,128,128,0.13);
            --yaml-border-left: rgba(128,128,128,0.25);
            --yaml-section-cnt: rgba(128,128,128,0.55);

            padding: 12px 16px 14px;
            border-radius: 7px;
            margin-bottom: 18px;
            font-size: 0.88em;
            font-family: 'Consolas', 'Cascadia Code', 'Fira Code', 'Courier New', monospace;
            border-left: 4px solid var(--yaml-key-color);
            overflow-x: auto;
            font-weight: 400;
            line-height: 1.55;
        }

        /* Плоская строка: key: value */
        .yr {
            display: flex;
            align-items: baseline;
            gap: 6px;
            padding: 2px 0;
            flex-wrap: wrap;
        }
        .yk {
            color: var(--yaml-key-color);
            font-weight: 600;
            white-space: nowrap;
            flex-shrink: 0;
            min-width: 0;
        }

        /* Секция (вложенная группа) */
        .ys          { margin: 4px 0; }
        .ys-hdr      {
            display: flex;
            align-items: center;
            gap: 6px;
            cursor: pointer;
            padding: 3px 0;
            user-select: none;
        }
        .ys-hdr:hover .ys-key { opacity: 0.72; }
        .ys-arrow {
            font-size: 8px;
            transition: transform 0.15s;
            display: inline-block;
            color: var(--yaml-key-color);
            width: 10px;
            text-align: center;
        }
        .ys-arrow.open  { transform: rotate(90deg); }
        .ys-key {
            color: var(--yaml-key-color);
            font-weight: 700;
            font-size: 1em;
        }
        .ys-cnt {
            font-size: 10px;
            color: var(--yaml-section-cnt);
            background: rgba(128,128,128,0.1);
            border-radius: 8px;
            padding: 0 5px;
            line-height: 1.7;
        }
        .ys-body {
            padding-left: 14px;
            border-left: 2px solid var(--yaml-border-left);
            margin-left: 5px;
            overflow: hidden;
        }
        .ys-body.collapsed { display: none; }

        /* Типизированные значения */
        .yv-bool-true  { color: var(--yaml-bool-true);  font-weight: 600; }
        .yv-bool-false { color: var(--yaml-bool-false); font-weight: 600; }
        .yv-num        { color: var(--yaml-num); }
        .yv-null       { color: var(--yaml-null); font-style: italic; }
        .yv-str        { color: inherit; }
        .yv-array      { display: inline-flex; flex-wrap: wrap; gap: 3px; }
        .yv-tag {
            background: var(--yaml-tag-bg);
            border-radius: 4px;
            padding: 0 6px;
            font-size: 0.9em;
            white-space: nowrap;
        }
        
        /* ТЕМЫ */
        
        /* LIGHT (Modern Slate) */
        body.light { 
            background: #ffffff; /* Едва заметный холодный оттенок */
            color: #1a1f26;      /* Мягкий черный с синевой */
        }
        body.light .yaml-metadata { 
            --yaml-key-color:  #6366f1;
            --yaml-bool-true:  #16a34a;
            --yaml-bool-false: #dc2626;
            --yaml-num:        #2563eb;
            --yaml-null:       #94a3b8;
            --yaml-tag-bg:     rgba(99,102,241,0.1);
            --yaml-border-left: rgba(99,102,241,0.25);
            background: #f1f3f9; 
            color: #475569;
        }
        body.light code { 
            background: #f0f2f5; 
            color: #c026d3;      /* Маджента для кода — свежее, чем красный */
        }
        body.light pre { 
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            box-shadow: 0 1px 3px rgba(0,0,0,0.05); /* Легкий объем */
        }
        body.light a { 
            color: #4f46e5;
            border-bottom: 2px solid #e0e7ff; /* Светлая подложка под ссылкой */
            transition: all 0.2s ease;
        }
        body.light a:hover {
            background: #e0e7ff;
            border-bottom-color: #4f46e5;
            color: #3730a3;
        }
        
        /* DARK (Charcoal Emerald) */
        body.dark { 
            background: #1e1e1e; /* Глубокий угольный */
            color: #e2e4e9;      /* Чуть сероватый текст, чтобы не «резал» глаз */
        }
        body.dark .yaml-metadata { 
            --yaml-key-color:  #10b981;
            --yaml-bool-true:  #34d399;
            --yaml-bool-false: #f87171;
            --yaml-num:        #60a5fa;
            --yaml-null:       #6b7280;
            --yaml-tag-bg:     rgba(16,185,129,0.12);
            --yaml-border-left: rgba(16,185,129,0.3);
            background: #1c1f26; 
            color: #a1a1aa;
        }
        body.dark code { 
            background: rgba(16, 185, 129, 0.15); 
            color: #34d399;      /* Мятный код */
        }
        body.dark pre { 
            background-color: #181a1f;
            border: 1px solid #2d3139;
        }
        body.dark a { 
            color: #fbbf24;      /* Янтарные ссылки — очень контрастно на темном */
            border-bottom: 1px solid rgba(251, 191, 36, 0.3);
        }
        body.dark a:hover {
            color: #fcd34d;
            border-bottom: 2px solid #fbbf24;
            text-shadow: 0 0 12px rgba(251, 191, 36, 0.4);
        }
        body.dark h1, body.dark h2 {
            color: #ffffff;
            letter-spacing: -0.02em;
        }
        
        /* BLUE */
        body.blue { 
            background: #e6f3ff; 
            color: #003366;
        }
        body.blue .yaml-metadata { 
            --yaml-key-color:  #0056b3;
            --yaml-bool-true:  #1a7f37;
            --yaml-bool-false: #cf222e;
            --yaml-num:        #0550ae;
            --yaml-null:       #6e7781;
            --yaml-tag-bg:     rgba(0,86,179,0.1);
            --yaml-border-left: rgba(0,86,179,0.25);
            background: #dcedfc; 
            color: #004080;
        }
        body.blue code { 
            background: rgba(0,102,204,.1); 
            color: #0066cc;
        }
        body.blue a { 
            color: #0066cc;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #0066cc;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.blue a:hover {
            border-bottom-width: 3px;
            opacity: 0.7;
        }
        
        /* GREEN */
        body.green { 
            background: #f0fff0; 
            color: #006400;
        }
        body.green .yaml-metadata { 
            --yaml-key-color:  #226622;
            --yaml-bool-true:  #15803d;
            --yaml-bool-false: #b91c1c;
            --yaml-num:        #0369a1;
            --yaml-null:       #6b8f6b;
            --yaml-tag-bg:     rgba(34,102,34,0.1);
            --yaml-border-left: rgba(34,102,34,0.25);
            background: #e6ffe6; 
            color: #006600;
        }
        body.green code { 
            background: rgba(0,153,0,.1); 
            color: #009900;
        }
        body.green a { 
            color: #009900;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #009900;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.green a:hover {
            border-bottom-width: 3px;
            opacity: 0.7;
        }
        
        /* HIGH CONTRAST */
        body.high_contrast { 
            background: #000000; 
            color: #ffff00;
            font-weight: 500;
        }
        body.high_contrast .yaml-metadata { 
            --yaml-key-color:  #ffff00;
            --yaml-bool-true:  #00ff00;
            --yaml-bool-false: #ff4444;
            --yaml-num:        #00ffff;
            --yaml-null:       rgba(200,200,200,0.7);
            --yaml-tag-bg:     rgba(255,255,0,0.18);
            --yaml-border-left: rgba(255,255,0,0.5);
            background: #111111; 
            color: #ffff00;
            font-weight: 500;
            border-left-width: 6px;
        }
        body.high_contrast code { 
            background: #222200; 
            color: #ffff00;
            border: 1px solid #ffff00;
        }
        body.high_contrast pre { 
            background: #111100; 
            border: 2px solid #ffff00;
        }
        body.high_contrast a { 
            color: #00ffff;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #00ffff;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.high_contrast a:hover {
            border-bottom-width: 3px;
            text-shadow: 0 0 8px #00ffff;
        }
        body.high_contrast h1, body.high_contrast h2 { 
            color: #ffff00; 
            border-bottom: 3px solid #ffff00;
        }
        body.high_contrast input[type="checkbox"] {
            filter: invert(1) hue-rotate(180deg);
        }
        
        /* ABSOLUTE WHITE */
        body.absolute_white { 
            background: #ffffff; 
            color: #000000;
            font-weight: 400;
        }
        body.absolute_white .yaml-metadata { 
            --yaml-key-color:  #cc0000;
            --yaml-bool-true:  #166534;
            --yaml-bool-false: #991b1b;
            --yaml-num:        #1e40af;
            --yaml-null:       #9ca3af;
            --yaml-tag-bg:     rgba(204,0,0,0.08);
            --yaml-border-left: rgba(0,0,0,0.2);
            background: #f5f5f5; 
            color: #333333;
            font-weight: normal;
            border-left-width: 5px;
        }
        body.absolute_white code { 
            background: #f0f0f0; 
            color: #d12;
        }
        body.absolute_white pre { 
            background: #fcfcfc; 
            border: 2px solid #000;
        }
        body.absolute_white h1, body.absolute_white h2 { 
            border-bottom: 3px solid #000;
            font-weight: 800;
        }
        body.absolute_white blockquote { 
            border-left-color: #000; 
            color: #444;
            font-weight: 500;
        }
        body.absolute_white a { 
            color: #0000cc;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #0000cc;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.absolute_white a:hover {
            border-bottom-width: 3px;
            opacity: 0.7;
        }
        
        /* ABSOLUTE BLACK */
        body.absolute_black { 
            background: #000000; 
            color: #ffffff;
        }
        body.absolute_black .yaml-metadata { 
            --yaml-key-color:  #ff8a65;
            --yaml-bool-true:  #50d050;
            --yaml-bool-false: #ff5555;
            --yaml-num:        #81d4fa;
            --yaml-null:       rgba(170,170,170,0.6);
            --yaml-tag-bg:     rgba(255,138,101,0.12);
            --yaml-border-left: rgba(255,255,255,0.2);
            background: #111111; 
            color: #cccccc;
            border-left-width: 5px;
        }
        body.absolute_black code { 
            background: #1a1a1a; 
            color: #f2cc60;
        }
        body.absolute_black pre { 
            background: #0a0a0a; 
            border: 1px solid #333333;
        }
        body.absolute_black a { 
            color: #58a6ff;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #58a6ff;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.absolute_black a:hover {
            border-bottom-width: 3px;
            opacity: 0.85;
        }
        body.absolute_black h1, body.absolute_black h2 { 
            border-bottom: 1px solid #333333; 
            color: #ffffff;
        }
        body.absolute_black blockquote { 
            border-left-color: #ffffff; 
            color: #888888;
        }
        
        /* GITHUB LIGHT */
        body.github_light { 
            background: #ffffff; 
            color: #1f2328; 
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; 
            line-height: 1.5;
        }
        body.github_light .yaml-metadata { 
            --yaml-key-color:  #cf222e;
            --yaml-bool-true:  #1a7f37;
            --yaml-bool-false: #cf222e;
            --yaml-num:        #0550ae;
            --yaml-null:       #6e7781;
            --yaml-tag-bg:     rgba(207,34,46,0.08);
            --yaml-border-left: rgba(207,34,46,0.2);
            background: #f6f8fa; 
            color: #24292e;
            font-family: ui-monospace, SFMono-Regular, SF Mono, Menlo, Consolas, Liberation Mono, monospace;
        }
        body.github_light code { 
            background: rgba(175,184,193,0.2); 
            color: #24292e;
        }
        body.github_light pre { 
            background: #f6f8fa; 
            border: 1px solid #d0d7de;
        }
        body.github_light a { 
            color: #0969da;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #0969da;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.github_light a:hover {
            border-bottom-width: 3px;
            opacity: 0.7;
        }
        
        /* GITHUB DARK */
        body.github_dark { 
            background: #0d1117; 
            color: #c9d1d9; 
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; 
            line-height: 1.5;
        }
        body.github_dark .yaml-metadata { 
            --yaml-key-color:  #ff7b72;
            --yaml-bool-true:  #3fb950;
            --yaml-bool-false: #ff7b72;
            --yaml-num:        #79c0ff;
            --yaml-null:       #8b949e;
            --yaml-tag-bg:     rgba(255,123,114,0.12);
            --yaml-border-left: rgba(255,123,114,0.3);
            background: #161b22; 
            color: #c9d1d9;
            font-family: ui-monospace, SFMono-Regular, SF Mono, Menlo, Consolas, Liberation Mono, monospace;
        }
        body.github_dark code { 
            background: rgba(110,118,129,0.4); 
            color: #e6edf3;
        }
        body.github_dark pre { 
            background: #161b22; 
            border: 1px solid #30363d;
        }
        body.github_dark a { 
            color: #58a6ff;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #58a6ff;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.github_dark a:hover {
            border-bottom-width: 3px;
            opacity: 0.8;
        }
        
        /* SEPIA THEME */
        body.sepia { 
            background: #fdf6e3; 
            color: #433422; 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        body.sepia .yaml-metadata { 
            --yaml-key-color:  #cb4b16;
            --yaml-bool-true:  #859900;
            --yaml-bool-false: #dc322f;
            --yaml-num:        #268bd2;
            --yaml-null:       #93a1a1;
            --yaml-tag-bg:     rgba(203,75,22,0.1);
            --yaml-border-left: rgba(203,75,22,0.25);
            background: #f4ecd8; 
            color: #856404;
        }
        body.sepia code { 
            background: rgba(181, 137, 0, 0.1); 
            color: #b58900;
            padding: 2px 4px;
            border-radius: 3px;
        }
        body.sepia pre { 
            background-color: #f4ecd8;
            border: 1px solid #d3c6aa;
            padding: 10px;
        }
        body.sepia a { 
            color: #268bd2;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #268bd2;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.sepia a:hover { 
            border-bottom-width: 3px;
            opacity: 0.75;
        }
        body.sepia blockquote {
            border-left: 4px solid #93a1a1;
            color: #657b83;
            padding-left: 15px;
        }
        
        /* NORDIC THEME */
        body.nordic { 
            background: #2e3440; 
            color: #d8dee9; 
            font-family: 'Segoe UI', sans-serif;
        }
        body.nordic .yaml-metadata { 
            --yaml-key-color:  #81a1c1;
            --yaml-bool-true:  #a3be8c;
            --yaml-bool-false: #bf616a;
            --yaml-num:        #ebcb8b;
            --yaml-null:       rgba(147,153,173,0.7);
            --yaml-tag-bg:     rgba(129,161,193,0.15);
            --yaml-border-left: rgba(136,192,208,0.35);
            background: #3b4252; 
            color: #a3be8c;
            font-family: 'Consolas', monospace;
        }
        body.nordic code { 
            background: #434c5e; 
            color: #ebcb8b;
            padding: 2px 4px;
            border-radius: 3px;
        }
        body.nordic pre { 
            background-color: #3b4252; 
            border: 1px solid #4c566a;
            color: #eceff4;
        }
        body.nordic a { 
            color: #88c0d0;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #88c0d0;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.nordic a:hover {
            border-bottom-width: 3px;
            opacity: 0.8;
        }
        body.nordic h1, body.nordic h2, body.nordic h3 { color: #8fbcbb; }
        body.nordic blockquote {
            border-left: 4px solid #4c566a;
            color: #9299ad;
            padding-left: 15px;
        }
        
        /* PINK THEME */
        body.pink { 
            background: #fff0f5; 
            color: #4a4a4a; 
            font-family: 'Segoe UI', sans-serif;
            line-height: 1.6;
        }
        body.pink .yaml-metadata { 
            --yaml-key-color:  #c2185b;
            --yaml-bool-true:  #2e7d32;
            --yaml-bool-false: #c62828;
            --yaml-num:        #0277bd;
            --yaml-null:       #bdbdbd;
            --yaml-tag-bg:     rgba(194,24,91,0.1);
            --yaml-border-left: rgba(244,143,177,0.4);
            background: #fff8fb; 
            color: #ad1457;
            font-family: 'Consolas', monospace;
        }
        body.pink code { 
            background: #fce4ec; 
            color: #d81b60;
            padding: 2px 4px;
            border-radius: 3px;
        }
        body.pink pre { 
            background-color: #ffffff; 
            border: 1px solid #f8bbd0;
            color: #5d5d5d;
            padding: 10px;
            border-radius: 5px;
        }
        body.pink a { 
            color: #0277bd;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #0277bd;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.pink a:hover {
            border-bottom-width: 3px;
            opacity: 0.75;
        }
        body.pink h1, body.pink h2, body.pink h3 { color: #ad1457; border-bottom: 1px solid #f8bbd0; padding-bottom: 5px; }
        body.pink blockquote {
            border-left: 4px solid #f48fb1;
            color: #880e4f;
            background: #fdf2f5;
            padding: 10px 15px;
            font-style: italic;
        }
        
        /* TOXIC THEME (Updated Green) */
        body.toxic { 
            background: #0d001a; 
            color: #22ff00; 
            font-family: 'Segoe UI', sans-serif;
        }
        body.toxic .yaml-metadata { 
            --yaml-key-color:  #22ff00;
            --yaml-bool-true:  #00ff95;
            --yaml-bool-false: #ff0099;
            --yaml-num:        #00ffff;
            --yaml-null:       rgba(100,255,100,0.45);
            --yaml-tag-bg:     rgba(34,255,0,0.12);
            --yaml-border-left: rgba(157,0,255,0.5);
            background: #1a0033; 
            color: #22ff00;
            font-family: 'Consolas', monospace;
        }
        body.toxic code { 
            background: #2d0059; 
            color: #ff00ff;
            padding: 2px 4px;
            border-radius: 3px;
            border: 1px solid #9d00ff;
        }
        body.toxic pre { 
            background-color: #1a0033; 
            border: 1px solid #9d00ff;
            color: #22ff00;
            padding: 10px;
        }
        body.toxic a { 
            color: #00ffff;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 2px solid #00ffff;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        body.toxic a:hover {
            border-bottom-width: 3px;
            text-shadow: 0 0 10px #00ffff;
        }
        body.toxic h1, body.toxic h2, body.toxic h3 { 
            color: #22ff00; 
            text-shadow: 2px 2px #4b0082;
        }
        body.toxic blockquote {
            border-left: 4px solid #ff00ff;
            background: rgba(45, 0, 89, 0.4);
            color: #00ff95;
            padding: 10px 15px;
        }
        
        /* CHAOS PREVIEW */
        body.chaos { 
            background: #00ff00; /* Ярко-зеленый фон всего документа */
            color: #ff00ff;      /* Фиолетово-розовый текст */
            font-family: 'Papyrus', 'Impact', serif;
        }
        body.chaos .yaml-metadata { 
            --yaml-key-color:  #00ffff;
            --yaml-bool-true:  #00ff00;
            --yaml-bool-false: #ff0000;
            --yaml-num:        #ffff00;
            --yaml-null:       rgba(255,255,255,0.5);
            --yaml-tag-bg:     rgba(0,255,255,0.15);
            --yaml-border-left: rgba(255,255,0,0.6);
            background: #000000; 
            color: #00ffff;
            font-size: 1.1em;
            border-left-width: 8px;
        }
        body.chaos code { 
            background: #ff0000; 
            color: #ffffff;
            border: 2px solid #0000ff;
        }
        body.chaos pre { 
            background-color: #ffff00; 
            border: 5px ridge #ff00ff;
            color: #000000;
        }
        body.chaos a { 
            color: #ffffff;
            background: #000000;
            text-decoration: none;
            position: relative;
            padding: 2px 4px;
            border-bottom: 3px dashed #ffff00;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            font-weight: 900;
        }
        body.chaos a:hover {
            border-bottom-width: 4px;
            text-shadow: 0 0 8px #ffff00;
        }
        body.chaos h1 { background: #0000ff; color: #ffff00; text-align: center; }
        body.chaos blockquote {
            border-left: 10px double #ff0000;
            background: #000044;
            color: #ffffff;
        }
        
        /* COSMIC Theme */
        body.cosmic { 
            background: #0a0015; 
            color: #b0e0ff; /* Ледяной голубой */
        }
        
        body.cosmic .yaml-metadata { 
            --yaml-key-color:  #00d4ff;
            --yaml-bool-true:  #00ff9f;
            --yaml-bool-false: #ff6ec7;
            --yaml-num:        #b0e0ff;
            --yaml-null:       rgba(110,199,255,0.4);
            --yaml-tag-bg:     rgba(0,212,255,0.12);
            --yaml-border-left: rgba(0,212,255,0.3);
            background: #0f001a; 
            color: #00d4ff;
        }
        
        body.cosmic code { 
            background: rgba(110, 199, 255, 0.1); 
            color: #b0e0ff;
            padding: 2px 4px;
            border-radius: 3px;
        }
        
        body.cosmic pre { 
            background-color: #0f001a;
            border: 1px solid #3d0066;
            color: #b0e0ff;
        }
        
        body.cosmic a { 
            color: #00d4ff;
            text-decoration: none;
            position: relative;
            padding-bottom: 2px;
            border-bottom: 1px solid #00d4ff;
            transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        }
        
        body.cosmic a:hover {
            color: #ff6ec7;
            border-bottom-color: #ff6ec7;
            text-shadow: 0 0 8px rgba(255, 110, 199, 0.6);
        }
        
        body.cosmic .tag {
            border: 1px solid #ff6ec7;
            color: #ff6ec7;
            padding: 1px 6px;
            border-radius: 10px;
            background: rgba(255, 110, 199, 0.05);
        }
        
        body.cosmic .wiki-link {
            border-bottom: 1px dashed #00d4ff;
            color: #00d4ff;
        }

        body.cosmic blockquote {
            border-left: 3px solid #6ec7ff;
            color: #6ec7ff;
            background: rgba(110, 199, 255, 0.05);
            padding: 10px;
        }

        body.cosmic h1, body.cosmic h2, body.cosmic h3 {
            color: #ff6ec7;
            text-shadow: 2px 2px 4px rgba(0, 0, 0, 0.5);
        }

        body.cosmic strong {
            color: #ff6ec7;
        }

        body.cosmic em {
            color: #6ec7ff;
        }
        

        /* CHAOS ULTRA — базовые значения, JS перекрашивает динамически */
        body.chaos_ultra .yaml-metadata {
            --yaml-key-color:  #ff6600;
            --yaml-bool-true:  #00ff00;
            --yaml-bool-false: #ff0066;
            --yaml-num:        #ffff00;
            --yaml-null:       rgba(200,200,200,0.5);
            --yaml-tag-bg:     rgba(255,102,0,0.15);
            --yaml-border-left: rgba(255,255,255,0.25);
            background: #0d0d0d;
            color: #ffffff;
            border-left-width: 5px;
        }

        /* ── Per-theme ::selection ── */
        body.dark ::selection { background-color: rgba(0, 122, 204, 0.5); color: #ffffff; }
        body.light ::selection { background-color: rgba(79, 70, 229, 0.25); }
        body.blue ::selection { background-color: rgba(0, 86, 179, 0.3); }
        body.green ::selection { background-color: rgba(34, 139, 34, 0.3); }
        body.high_contrast ::selection { background-color: #f2cc60; color: #000000; }
        body.absolute_white ::selection { background-color: #d0d0d0; color: #000000; }
        body.absolute_black ::selection { background-color: #444444; color: #ffffff; }
        body.github_light ::selection { background-color: rgba(9, 105, 218, 0.2); }
        body.github_dark ::selection { background-color: rgba(88, 166, 255, 0.3); }
        body.sepia ::selection { background-color: rgba(181, 137, 0, 0.3); }
        body.nordic ::selection { background-color: #434c5e; color: #eceff4; }
        body.pink ::selection { background-color: rgba(236, 64, 122, 0.25); }
        body.toxic ::selection { background-color: #3d007a; color: #22ff00; }
        body.cosmic ::selection { background-color: rgba(255, 110, 199, 0.3); }
        body.chaos ::selection { background-color: #ffff00; color: #000000; }
        
        /* ── Per-theme table headers ── */
        body.dark th { background-color: #1c1f26; border-color: #2d3139; }
        body.dark td { border-color: #2d3139; }
        body.dark hr { border-top-color: #2d3139; }
        body.blue th { background-color: #dbeeff; border-color: #add6ff; }
        body.blue td { border-color: #add6ff; }
        body.green th { background-color: #d0f0d0; border-color: #90ee90; }
        body.green td { border-color: #90ee90; }
        body.high_contrast th { background-color: #111100; color: #ffff00; border-color: #ffff00; }
        body.high_contrast td { border-color: #ffff00; }
        body.sepia th { background-color: #ede4cd; border-color: #d3c6aa; }
        body.sepia td { border-color: #d3c6aa; }
        body.nordic th { background-color: #3b4252; color: #88c0d0; border-color: #4c566a; }
        body.nordic td { border-color: #4c566a; }
        body.pink th { background-color: #fce4ec; border-color: #f8bbd0; color: #880e4f; }
        body.pink td { border-color: #f8bbd0; }
        body.toxic th { background-color: #1a0033; color: #22ff00; border-color: #9d00ff; }
        body.toxic td { border-color: #9d00ff; }
        body.cosmic th { background-color: #0f001a; color: #ff6ec7; border-color: #3d0066; }
        body.cosmic td { border-color: #3d0066; }
        body.github_dark th { background-color: #161b22; color: #c9d1d9; border-color: #30363d; }
        body.github_dark td { border-color: #30363d; }
        body.absolute_black th { background-color: #111111; border-color: #333333; }
        body.absolute_black td { border-color: #333333; }
        
        /* ── Per-theme callouts ── */
        body.github_light .callout-note { border-color: #0969da; background: rgba(9,105,218,0.07); }
        body.github_light .callout-tip { border-color: #1a7f37; background: rgba(26,127,55,0.07); }
        body.github_light .callout-warning { border-color: #9a6700; background: rgba(154,103,0,0.07); }
        body.github_light .callout-important { border-color: #d1242f; background: rgba(209,36,47,0.07); }
        body.github_light .callout-caution { border-color: #d1242f; background: rgba(209,36,47,0.07); }
        body.github_light .callout-info { border-color: #7c3aed; background: rgba(124,58,237,0.07); }
        
        body.github_dark .callout-note { border-color: #58a6ff; background: rgba(88,166,255,0.1); }
        body.github_dark .callout-tip { border-color: #3fb950; background: rgba(63,185,80,0.1); }
        body.github_dark .callout-warning { border-color: #d29922; background: rgba(210,153,34,0.1); }
        body.github_dark .callout-important { border-color: #f85149; background: rgba(248,81,73,0.1); }
        body.github_dark .callout-caution { border-color: #f85149; background: rgba(248,81,73,0.1); }
        body.github_dark .callout-info { border-color: #a371f7; background: rgba(163,113,247,0.1); }

        body.sepia .callout { background: rgba(181,137,0,0.06); }
        body.sepia .callout-note { border-color: #268bd2; background: rgba(38,139,210,0.08); }
        body.sepia .callout-tip { border-color: #859900; background: rgba(133,153,0,0.08); }
        body.sepia .callout-warning { border-color: #cb4b16; background: rgba(203,75,22,0.08); }
        body.sepia .callout-important { border-color: #dc322f; background: rgba(220,50,47,0.08); }
        body.sepia .callout-caution { border-color: #dc322f; background: rgba(220,50,47,0.08); }
        body.sepia .callout-info { border-color: #6c71c4; background: rgba(108,113,196,0.08); }

        body.nordic .callout { background: rgba(136,192,208,0.07); }
        body.nordic .callout-note { border-color: #88c0d0; background: rgba(136,192,208,0.1); }
        body.nordic .callout-tip { border-color: #a3be8c; background: rgba(163,190,140,0.1); }
        body.nordic .callout-warning { border-color: #ebcb8b; background: rgba(235,203,139,0.1); }
        body.nordic .callout-important { border-color: #bf616a; background: rgba(191,97,106,0.1); }
        body.nordic .callout-caution { border-color: #bf616a; background: rgba(191,97,106,0.1); }
        body.nordic .callout-info { border-color: #b48ead; background: rgba(180,142,173,0.1); }

        body.pink .callout { background: rgba(236,64,122,0.05); }
        body.pink .callout-note { border-color: #0277bd; background: rgba(2,119,189,0.06); }
        body.pink .callout-tip { border-color: #2e7d32; background: rgba(46,125,50,0.06); }
        body.pink .callout-warning { border-color: #f57c00; background: rgba(245,124,0,0.06); }
        body.pink .callout-important { border-color: #d32f2f; background: rgba(211,47,47,0.06); }
        body.pink .callout-caution { border-color: #d32f2f; background: rgba(211,47,47,0.06); }
        body.pink .callout-info { border-color: #7b1fa2; background: rgba(123,31,162,0.06); }

        body.toxic .callout { background: rgba(157,0,255,0.08); }
        body.toxic .callout-note { border-color: #00ffff; background: rgba(0,255,255,0.05); }
        body.toxic .callout-tip { border-color: #22ff00; background: rgba(34,255,0,0.05); }
        body.toxic .callout-warning { border-color: #ff9900; background: rgba(255,153,0,0.08); }
        body.toxic .callout-important { border-color: #ff0055; background: rgba(255,0,85,0.08); }
        body.toxic .callout-caution { border-color: #ff0055; background: rgba(255,0,85,0.08); }
        body.toxic .callout-info { border-color: #ff00ff; background: rgba(255,0,255,0.08); }

        body.cosmic .callout { background: rgba(110,199,255,0.06); }
        body.cosmic .callout-note { border-color: #00d4ff; background: rgba(0,212,255,0.07); }
        body.cosmic .callout-tip { border-color: #7fff00; background: rgba(127,255,0,0.07); }
        body.cosmic .callout-warning { border-color: #ffa500; background: rgba(255,165,0,0.07); }
        body.cosmic .callout-important { border-color: #ff6ec7; background: rgba(255,110,199,0.07); }
        body.cosmic .callout-caution { border-color: #ff6ec7; background: rgba(255,110,199,0.07); }
        body.cosmic .callout-info { border-color: #b48ead; background: rgba(180,142,173,0.1); }

        body.absolute_black .callout { background: rgba(255,255,255,0.04); }
        body.absolute_black .callout-note { border-color: #58a6ff; background: rgba(88,166,255,0.08); }
        body.absolute_black .callout-tip { border-color: #3fb950; background: rgba(63,185,80,0.08); }
        body.absolute_black .callout-warning { border-color: #d29922; background: rgba(210,153,34,0.08); }
        body.absolute_black .callout-important { border-color: #ff4757; background: rgba(255,71,87,0.08); }
        body.absolute_black .callout-caution { border-color: #ff4757; background: rgba(255,71,87,0.08); }
        body.absolute_black .callout-info { border-color: #a371f7; background: rgba(163,113,247,0.08); }

        body.high_contrast .callout { background: #111100; border-left-width: 6px; }
        body.high_contrast .callout-note { border-color: #00ffff; }
        body.high_contrast .callout-tip { border-color: #00ff00; }
        body.high_contrast .callout-warning { border-color: #ffff00; }
        body.high_contrast .callout-important { border-color: #ff0000; }
        body.high_contrast .callout-caution { border-color: #ff0000; }
        body.high_contrast .callout-info { border-color: #ff00ff; }
        
        /* ── Missing mermaid backgrounds ── */
        body.sepia .mermaid { background: #f4ecd8; border: 1px solid #d3c6aa; }
        body.nordic .mermaid { background: #3b4252; border: 1px solid #4c566a; }
        body.pink .mermaid { background: #fff8fb; border: 1px solid #f8bbd0; }
        body.toxic .mermaid { background: #1a0033; border: 1px solid #9d00ff; }
        body.cosmic .mermaid { background: #0f001a; border: 1px solid #3d0066; }
        body.absolute_white .mermaid { background: #f8f8f8; border: 1px solid #e0e0e0; }
        body.absolute_black .mermaid { background: #0a0a0a; border: 1px solid #333333; }
        body.github_light .mermaid { background: #f6f8fa; border: 1px solid #d0d7de; }
        body.github_dark .mermaid { background: #161b22; border: 1px solid #30363d; }
        body.sepia .mermaid, body.nordic .mermaid, body.pink .mermaid,
        body.toxic .mermaid, body.cosmic .mermaid, body.github_dark .mermaid,
        body.absolute_black .mermaid { color-scheme: dark; }

        /* ОБЩИЕ СТИЛИ ДЛЯ ВСЕХ ЭЛЕМЕНТОВ */
        
        /* Стили для чекбоксов */
        input.task-checkbox[type="checkbox"] { 
            margin-right: 8px; 
            cursor: pointer;
            pointer-events: auto;
            position: relative;
            z-index: 1000;
            width: 16px;
            height: 16px;
            vertical-align: middle;
            transform: translateY(-1px);
            }
        
        /* ══════════════════════════════════════════
           КАСТОМНЫЕ ЧЕКБОКСЫ ЗАДАЧ
        ══════════════════════════════════════════ */
        .task-item {
            display: flex;
            align-items: flex-start;
            margin: 5px 0;
            padding: 2px 0;
        }
        .task-label {
            display: flex;
            align-items: flex-start;
            gap: 10px;
            cursor: pointer;
            user-select: none;
            line-height: 1.55;
            width: 100%;
        }
        /* Прячем нативный чекбокс */
        .task-cb {
            position: absolute !important;
            opacity: 0 !important;
            width: 1px !important;
            height: 1px !important;
            margin: 0 !important;
            pointer-events: none !important;
        }
        /* Кастомная «рамка» чекбокса */
        .task-checkmark {
            flex-shrink: 0;
            width: 18px;
            height: 18px;
            margin-top: 2px;
            border-radius: 5px;
            border: 2px solid #aaa;
            background: transparent;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            transition: background 0.15s, border-color 0.15s, box-shadow 0.15s;
            box-sizing: border-box;
        }
        /* Галочка внутри */
        .task-checkmark::after {
            content: '';
            display: block;
            width: 5px;
            height: 9px;
            border: 2px solid transparent;
            border-top: none;
            border-left: none;
            transform: rotate(45deg) translate(-1px, -1px);
            opacity: 0;
            transition: opacity 0.12s;
        }
        /* Hover */
        .task-label:hover .task-checkmark {
            border-color: #6366f1;
            box-shadow: 0 0 0 3px rgba(99,102,241,0.15);
        }
        /* Checked state */
        .task-item.task-done .task-checkmark {
            background: #6366f1;
            border-color: #6366f1;
        }
        .task-item.task-done .task-checkmark::after {
            opacity: 1;
            border-color: #fff;
        }
        .task-item.task-done .task-text {
            text-decoration: line-through;
            opacity: 0.5;
        }
        .task-text {
            transition: opacity 0.18s, text-decoration 0.18s;
            flex: 1;
        }
        /* Тёмная тема */
        body.dark .task-checkmark        { border-color: #555; }
        body.dark .task-label:hover .task-checkmark {
            border-color: #10b981;
            box-shadow: 0 0 0 3px rgba(16,185,129,0.18);
        }
        body.dark .task-item.task-done .task-checkmark {
            background: #10b981;
            border-color: #10b981;
        }

        /* ══════════════════════════════════════════
           КАРТИНКИ — зум по клику
        ══════════════════════════════════════════ */
        .md-figure {
            margin: 18px 0;
            display: block;
            text-align: center;
        }
        .md-image {
            max-width: 100%;
            height: auto;
            border-radius: 10px;
            display: block;
            margin: 0 auto;
            box-shadow: 0 3px 14px rgba(0,0,0,0.18);
            cursor: zoom-in;
            transition: box-shadow 0.2s, transform 0.2s;
        }
        .md-image:hover {
            box-shadow: 0 6px 28px rgba(0,0,0,0.28);
            transform: translateY(-1px);
        }
        /* Оверлей при зуме */
        .md-figure-zoomed {
            position: fixed;
            inset: 0;
            z-index: 9000;
            display: flex;
            align-items: center;
            justify-content: center;
            background: rgba(0,0,0,0.82);
            backdrop-filter: blur(5px);
            -webkit-backdrop-filter: blur(5px);
            margin: 0;
            cursor: zoom-out;
        }
        .md-figure-zoomed .md-image {
            max-width: 90vw;
            max-height: 88vh;
            width: auto;
            height: auto;
            border-radius: 6px;
            box-shadow: 0 20px 70px rgba(0,0,0,0.6);
            cursor: zoom-out;
            transform: none;
            /* Переопределяем hover */
        }
        .md-figure-zoomed .md-figcaption {
            display: none;
        }
        .md-figcaption {
            font-size: 0.82em;
            color: #888;
            margin-top: 6px;
            font-style: italic;
        }
        .md-img-fallback {
            display: inline-block;
            padding: 10px 18px;
            border: 2px dashed #ccc;
            border-radius: 8px;
            color: #999;
            font-size: 0.88em;
        }
        body.dark .md-image     { box-shadow: 0 3px 14px rgba(0,0,0,0.5); }
        body.dark .md-figcaption { color: #666; }
        
        /* Улучшенная подсветка синтаксиса в редакторе */
        .editor-markdown-highlight {
            transition: all 0.3s ease;
            }
    
        /* Убедимся, что цвета подсветки всегда видны */
        .highlighted-element {
            font-weight: 500;
            }
    
        /* Дополнительные гарантии контраста для сложных тем */
        body.high_contrast .highlight {
            text-shadow: 0 0 1px currentColor;
            }
    
        /* Улучшенная видимость выделенного текста */
        ::selection {
            background-color: rgba(0, 100, 255, 0.3);
            }
        
        li {
            margin: 6px 0;
            line-height: 1.6;
        }
        ul, ol { padding-left: 1.5em; }
        /* task-list-item / task-item стили — см. блок "КАСТОМНЫЕ ЧЕКБОКСЫ ЗАДАЧ" выше */
        
        h1, h2, h3, h4, h5, h6 { 
            margin-top: 24px; 
            margin-bottom: 16px; 
            font-weight: 600; 
            line-height: 1.25;
        }
        h1 { 
            font-size: 2em; 
            border-bottom: 1px solid; 
            padding-bottom: .3em;
        }
        h2 { 
            font-size: 1.5em; 
            border-bottom: 1px solid; 
            padding-bottom: .3em;
        }
        
        pre { 
            padding: 16px; 
            overflow: auto; 
            border-radius: 6px;
        }
        pre code { 
            background: transparent; 
            padding: 0; 
            font-size: 100%; 
            color: inherit;
        }
        
        blockquote { 
            padding: 0 1em; 
            border-left: .25em solid; 
            margin: 0;
        }
        
        table { 
            border-collapse: collapse; 
            width: 100%; 
            margin: 20px 0; 
        }
        th, td { 
            border: 1px solid; 
            padding: 8px 13px; 
            text-align: left;
        }
        th { 
            font-weight: 600;
        }
        
        img { 
            max-width: 100%; 
            height: auto; 
            border-radius: 4px;
        }
        
        hr {
            border: none;
            border-top: 1px solid;
            margin: 24px 0;
        }
        
        /* Стили для callouts */
        blockquote.callout {
            background: #f6f8fa;
            border-left: 4px solid #0366d6;
            padding: 12px 16px;
            margin: 16px 0;
        }
        blockquote.callout.warning {
            border-left-color: #d73a49;
            background: #ffebeb;
        }
        blockquote.callout.info {
            border-left-color: #0366d6;
            background: #e6f3ff;
        }
        blockquote.callout.tip {
            border-left-color: #28a745;
            background: #e6ffe6;
        }
    </style>
</head>
<body class="light">
    <style>
        /* CSS стили */
        
        /* ========================================= */
        /* TIMELINE CSS — COMPACT SCIENTIFIC STYLE  */
        /* ========================================= */

        .timeline-wrapper {
            padding: 20px 0 28px 0;
            margin: 16px 0;
        }

        .timeline-main-title {
            text-align: center;
            margin-bottom: 28px;
            font-weight: 500;
            font-size: 1.05em;
            font-family: monospace;
            letter-spacing: 1px;
            text-transform: uppercase;
            opacity: 0.85;
        }

        .timeline-container {
            position: relative;
            width: 97%;
            max-width: 1200px;
            margin: 0 auto;
        }

        /* Центральная линия */
        .timeline-line {
            position: absolute;
            width: 1px;
            background: currentColor;
            opacity: 0.2;
            top: 0;
            bottom: 0;
            left: 50%;
            z-index: 0;
        }

        /* Общий элемент */
        .timeline-item {
            padding: 10px 46px;
            position: relative;
            width: 50%;
            box-sizing: border-box;
            opacity: 0;
            animation: fadeIn 0.25s ease forwards;
        }

        .item-left  { left: 0;   text-align: right; }
        .item-right { left: 50%; text-align: left;  }

        /* Центральный блок */
        .item-center {
            width: 100%;
            left: 0;
            padding: 14px 0;
            text-align: center;
            display: flex;
            flex-direction: column;
            align-items: center;
        }

        /* Маркер — маленький квадрат */
        .timeline-marker {
            position: absolute;
            width: 16px;
            height: 16px;
            border: 1px solid currentColor;
            border-radius: 0;
            z-index: 10;
            display: flex;
            align-items: center;
            justify-content: center;
        }

        .item-left   .timeline-marker { right: -8px; top: 16px; }
        .item-right  .timeline-marker { left: -8px;  top: 16px; }
        .item-center .timeline-marker { position: relative; margin-bottom: 10px; }

        .marker-icon { font-size: 9px; line-height: 1; }

        /* Карточка */
        .timeline-content {
            padding: 10px 14px;
            background: transparent;
            border: 1px solid currentColor;
            border-radius: 0;
            position: relative;
            opacity: 1;
        }

        .item-center .timeline-content {
            width: 70%;
            max-width: 560px;
            margin: 0 auto;
            text-align: center;
        }

        /* Затемнённая карточка */
        .tl-muted .timeline-content { opacity: 0.42; }
        .tl-muted .timeline-marker  { opacity: 0.4; }

        /* Фон центра по теме */
        body.light         .item-center .timeline-content { background: #ffffff; }
        body.dark          .item-center .timeline-content { background: #1e1e1e; }
        body.blue          .item-center .timeline-content { background: #f0f8ff; }
        body.green         .item-center .timeline-content { background: #f0fff0; }
        body.high_contrast .item-center .timeline-content { background: #000000; }
        body.absolute_white .item-center .timeline-content { background: #ffffff; }
        body.absolute_black .item-center .timeline-content { background: #000000; }
        body.github_light  .item-center .timeline-content { background: #ffffff; }
        body.github_dark   .item-center .timeline-content { background: #0d1117; }
        body.sepia         .item-center .timeline-content { background: #fdf6e3; }
        body.nordic        .item-center .timeline-content { background: #3b4252; }
        body.pink          .item-center .timeline-content { background: #ffffff; }
        body.toxic         .item-center .timeline-content { background: #1a0033; }
        body.chaos         .item-center .timeline-content { background: #00004d; }
        body.cosmic        .item-center .timeline-content { background: #0f001a; }

        /* Стрелки — убраны */
        .timeline-arrow { display: none; }

        /* Шапка карточки */
        .timeline-header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 6px;
            gap: 8px;
        }
        .item-left   .timeline-header { flex-direction: row-reverse; }
        .item-center .timeline-header { justify-content: center; }

        /* Дата */
        .timeline-date {
            font-size: 0.7em;
            font-family: monospace;
            letter-spacing: 0.6px;
            opacity: 0.9;
        }

        /* Бейдж — цвет и фон задаются инлайн из JS */
        .timeline-badge {
            position: absolute;
            top: -1px;
            right: -1px;
            font-size: 0.6em;
            font-family: monospace;
            letter-spacing: 0.5px;
            padding: 2px 7px;
            text-transform: uppercase;
            font-weight: 600;
            border-bottom-left-radius: 0;
            line-height: 1.6;
            white-space: nowrap;
        }
        .item-left .timeline-badge { right: auto; left: -1px; }

        /* Метка группы над карточкой */
        .timeline-group-label {
            font-size: 0.65em;
            font-family: monospace;
            letter-spacing: 1px;
            text-transform: uppercase;
            opacity: 0.5;
            margin-bottom: 4px;
        }
        .item-left .timeline-group-label { text-align: right; }

        /* Заголовок события */
        .timeline-title {
            margin: 0 0 5px 0;
            font-size: 0.9em;
            font-weight: 600;
            font-family: monospace;
            letter-spacing: 0.2px;
        }

        /* Описание */
        .timeline-desc {
            margin: 0;
            font-size: 0.8em;
            line-height: 1.55;
            opacity: 0.8;
        }

        /* Изображение */
        .timeline-image-container img {
            width: 100%;
            max-height: 140px;
            object-fit: cover;
            border: 1px solid currentColor;
            opacity: 0.9;
            margin-bottom: 8px;
        }

        /* Прогресс-бар */
        .timeline-progress-wrap {
            height: 3px;
            background: currentColor;
            opacity: 0.15;
            margin-top: 8px;
            position: relative;
        }
        .timeline-progress-bar {
            position: absolute;
            left: 0; top: 0; bottom: 0;
            opacity: 1;
        }
        .timeline-progress-label {
            font-size: 0.65em;
            font-family: monospace;
            opacity: 0.6;
            display: block;
            margin-top: 3px;
        }

        /* Теги */
        .timeline-footer {
            margin-top: 8px;
            display: flex;
            flex-wrap: wrap;
            gap: 5px;
        }
        .item-left   .timeline-footer { justify-content: flex-end; }
        .item-center .timeline-footer { justify-content: center; }

        .timeline-tag {
            font-size: 0.62em;
            padding: 1px 6px;
            border: 1px solid currentColor;
            font-family: monospace;
            letter-spacing: 0.3px;
            opacity: 0.65;
        }

        /* Ссылка */
        .timeline-link {
            display: inline-block;
            margin-top: 6px;
            font-size: 0.7em;
            font-family: monospace;
            opacity: 0.7;
            text-decoration: none;
        }
        .timeline-link:hover { opacity: 1; text-decoration: underline; }

        /* Divider — горизонтальный разделитель секции */
        .timeline-divider {
            width: 100%;
            display: flex;
            align-items: center;
            padding: 6px 0;
            margin: 4px 0;
            position: relative;
            z-index: 5;
        }
        .timeline-divider::before,
        .timeline-divider::after {
            content: '';
            flex: 1;
            height: 1px;
            background: currentColor;
            opacity: 0.2;
        }
        .timeline-divider-label {
            padding: 0 14px;
            font-size: 0.65em;
            font-family: monospace;
            letter-spacing: 1.2px;
            text-transform: uppercase;
            opacity: 0.45;
            white-space: nowrap;
        }

        /* Note — встроенная заметка */
        .timeline-note {
            width: 60%;
            margin: 4px auto;
            padding: 5px 12px;
            font-size: 0.72em;
            font-family: monospace;
            opacity: 0.5;
            text-align: center;
            border-left: 2px solid currentColor;
            border-right: 2px solid currentColor;
            position: relative;
            z-index: 5;
        }

        /* Анимация */
        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(4px); }
            to   { opacity: 1; transform: translateY(0); }
        }

        /* ── Dark mode overrides ─────────────────────── */
        body.dark .timeline-line   { opacity: 0.3; }
        body.dark .timeline-content { opacity: 1; }
        body.dark .timeline-marker  { opacity: 1; }

        /* ── Responsive ──────────────────────────────── */
        @media screen and (max-width: 768px) {
            .timeline-line { left: 18px; }

            .timeline-item,
            .item-left,
            .item-right,
            .item-center {
                width: 100%; left: 0;
                padding-left: 46px; padding-right: 12px;
                text-align: left; display: block;
            }

            .timeline-marker { left: 10px; right: auto; top: 16px; }
            .item-center .timeline-marker { top: 16px; }

            .timeline-content,
            .item-center .timeline-content { width: 100%; max-width: none; text-align: left; }

            .timeline-header,
            .item-left .timeline-header,
            .item-center .timeline-header,
            .timeline-footer,
            .item-left .timeline-footer,
            .item-center .timeline-footer {
                flex-direction: row; justify-content: flex-start;
            }

            .timeline-note { width: 90%; }
        }

        /* Промежутки */
        .timeline-space { width: 100%; position: relative; }

        /* Multi-блоки */
        .timeline-multi-row {
            display: flex;
            justify-content: center;
            gap: 20px;
            width: 100%;
            padding: 10px 0;
            position: relative;
        }

        .timeline-multi-row .timeline-item.item-multi {
            width: auto;
            flex: 1;
            padding: 0;
            position: relative;
        }

        .timeline-multi-row .timeline-marker {
            position: relative;
            margin: 0 auto 10px auto;
            left: auto; right: auto;
        }

        .item-multi .timeline-content { margin: 0 auto; text-align: left; }

        @media screen and (max-width: 768px) {
            .timeline-multi-row {
                flex-direction: column;
                align-items: flex-start;
                padding-left: 46px;
            }
            .timeline-multi-row .timeline-item.item-multi { width: 100%; }
        }
        
        /* .yaml-metadata — стили определены выше в разделе базовых стилей YAML */
        
        /* Стили для Mermaid */
        .mermaid {
                text-align: center;
                margin: 20px 0;
                padding: 15px 10px;
                border-radius: 8px;
                overflow: visible;
                display: flex;
                justify-content: center;
                align-items: center;
                width: 100%;
                background: transparent;
        }
        .mermaid svg {
                max-width: 100%;
                height: auto;
                display: block;
                margin: 0 auto;
        }
        
        /* Стили для Callout */
        .callout {
                margin: 20px 0;
                padding: 15px;
                border-left: 4px solid;
                border-radius: 6px;
                background: rgba(0, 122, 204, 0.05);
        }
        
        .callout-note {
                border-color: #007acc;
                background: rgba(0, 122, 204, 0.05);
        }
        
        .callout-warning {
                border-color: #ffa500;
                background: rgba(255, 165, 0, 0.05);
        }
        
        .callout-important {
                border-color: #ff4500;
                background: rgba(255, 69, 0, 0.05);
        }
        
        .callout-tip {
                border-color: #32cd32;
                background: rgba(50, 205, 50, 0.05);
        }
        
        .callout-caution {
                border-color: #dc143c;
                background: rgba(220, 20, 60, 0.05);
        }
        
        .callout-info {
                border-color: #9333ea;
                background: rgba(147, 51, 234, 0.05);
        }
        
        .callout-title {
                font-weight: bold;
                margin-bottom: 8px;
        }
        
        /* ========================================= */
        /* BACKLINKS STYLES                          */
        /* ========================================= */

        .backlinks-section {
            margin-top: 60px;
            padding-top: 40px;
        }

        .backlinks-separator {
            border: none;
            border-top: 2px solid;
            opacity: 0.2;
            margin: 40px 0;
        }

        .backlinks-title {
            font-size: 1.5em;
            font-weight: 600;
            margin-bottom: 30px;
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .backlinks-icon {
            font-size: 1.2em;
        }

        .backlinks-group {
            margin-bottom: 40px;
        }

        .backlinks-group-title {
            font-size: 1.2em;
            font-weight: 600;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 10px;
            opacity: 0.85;
        }

        .backlinks-arrow {
            font-size: 0.9em;
        }

        .backlinks-hint {
            font-size: 0.85em;
            opacity: 0.6;
            margin-bottom: 16px;
            font-style: italic;
        }

        .backlinks-list {
            list-style: none;
            padding: 0;
            margin: 0;
        }

        .backlink-item {
            padding: 16px;
            margin-bottom: 12px;
            border: 1px solid;
            border-radius: 8px;
            opacity: 0.9;
            transition: all 0.2s ease;
            background: rgba(0, 0, 0, 0.02);
        }

        .backlink-item:hover {
            opacity: 1;
            transform: translateX(4px);
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        }

        .backlink-link {
            display: flex;
            align-items: center;
            gap: 10px;
            text-decoration: none;
            color: inherit;
            font-weight: 500;
        }

        .backlink-link:hover {
            text-decoration: underline;
        }

        .backlink-icon {
            font-size: 1.1em;
            flex-shrink: 0;
        }

        .backlink-name {
            flex: 1;
        }

        .backlink-badge {
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.75em;
            font-weight: 600;
            white-space: nowrap;
        }

        .backlink-badge-high {
            background: rgba(255, 215, 0, 0.2);
            color: #d4af37;
            border: 1px solid rgba(212, 175, 55, 0.3);
        }

        .backlink-badge-medium {
            background: rgba(52, 152, 219, 0.2);
            color: #3498db;
            border: 1px solid rgba(52, 152, 219, 0.3);
        }

        .backlink-preview {
            margin-top: 8px;
            padding: 8px 12px;
            font-size: 0.85em;
            opacity: 0.7;
            border-left: 3px solid;
            background: rgba(0, 0, 0, 0.03);
            border-radius: 0 4px 4px 0;
            font-style: italic;
        }

        .backlink-meta {
            display: flex;
            gap: 16px;
            margin-top: 8px;
            font-size: 0.8em;
            opacity: 0.6;
        }

        .backlink-connections,
        .backlink-pagerank {
            display: inline-flex;
            align-items: center;
            gap: 4px;
        }

        .backlink-broken {
            opacity: 0.6;
            border-color: rgba(231, 76, 60, 0.5);
        }

        .backlink-broken .backlink-name {
            text-decoration: line-through;
        }

        .backlink-warning {
            margin-top: 6px;
            padding: 4px 8px;
            background: rgba(231, 76, 60, 0.1);
            color: #e74c3c;
            border-radius: 4px;
            font-size: 0.8em;
            display: inline-block;
        }
        
        .backlinks-section {
        position: relative;
        z-index: 10;
        pointer-events: auto !important;
        
        }
        .backlink-link {
        cursor: pointer !important;
        }
        
        /* Стили для ссылок */
        a {
                color: #007acc;
                text-decoration: none;
                transition: color 0.2s;
        }
        
        a:hover {
                text-decoration: underline;
                color: #005999;
        }
        
        .dark a {
                color: #4da6ff;
        }
        
        .dark a:hover {
                color: #80c1ff;
        }
        
        /* ========== ВИКИ-ССЫЛКИ ([[ссылка]]) ========== */
        .wiki-link {
            display: inline-block;
            background: transparent;
            color: currentColor;
            padding: 3px 6px;
            border-radius: 3px;
            font-weight: 500;
            cursor: default;
            border: 1px solid currentColor;
            border-left: 2px solid currentColor;
            opacity: 0.75;
            margin: 2px 2px;
            font-size: 0.95em;
            font-style: italic;
            white-space: nowrap;
            vertical-align: baseline;
            line-height: 1.2;
        }
        
        .wiki-link:hover {
            opacity: 0.9;
        }
        
        /* Варианты стилей для разных тем */
        
        /* Light theme */
        body.light .tag {
            border-color: #667eea;
            color: #667eea;
        }
        
        body.light .wiki-link {
            border-color: #f5576c;
            color: #f5576c;
        }
        
        /* Dark theme */
        body.dark .tag {
            border-color: #8b9ef8;
            color: #8b9ef8;
        }
        
        body.dark .tag:hover {
            opacity: 0.9;
        }
        
        body.dark .wiki-link {
            border-color: #ff6b9d;
            color: #ff6b9d;
        }
        
        body.dark .wiki-link:hover {
            opacity: 0.9;
        }
        
        /* Blue theme */
        body.blue .tag {
            border-color: #0066cc;
            color: #0066cc;
        }
        
        body.blue .wiki-link {
            border-color: #43a047;
            color: #43a047;
        }
        
        /* Green theme */
        body.green .tag {
            border-color: #4caf50;
            color: #4caf50;
        }
        
        body.green .wiki-link {
            border-color: #ff9800;
            color: #ff9800;
        }
        
        /* GitHub Light */
        body.github_light .tag {
            border-color: #6366f1;
            color: #6366f1;
        }
        
        body.github_light .wiki-link {
            border-color: #ec4899;
            color: #ec4899;
        }
        
        /* GitHub Dark */
        body.github_dark .tag {
            border-color: #818cf8;
            color: #818cf8;
        }
        
        body.github_dark .wiki-link {
            border-color: #f472b6;
            color: #f472b6;
        }
        
        /* High Contrast */
        body.high_contrast .tag {
            border-color: #ffff00;
            color: #ffff00;
        }
        
        body.high_contrast .tag:hover {
            opacity: 0.9;
        }
        
        body.high_contrast .wiki-link {
            border-color: #00ffff;
            color: #00ffff;
        }
        
        body.high_contrast .wiki-link:hover {
            opacity: 0.9;
        }
        
        /* Toxic */
        body.toxic .tag {
            border-color: #22ff00;
            color: #22ff00;
            text-shadow: 0 0 3px rgba(34, 255, 0, 0.5);
        }
        
        body.toxic .wiki-link {
            border-color: #ff00ff;
            color: #ff00ff;
            text-shadow: 0 0 3px rgba(255, 0, 255, 0.5);
        }
        
        /* Sepia */
        body.sepia .tag {
            border-color: #b58900;
            color: #b58900;
        }
        
        body.sepia .wiki-link {
            border-color: #d69e2e;
            color: #d69e2e;
        }
        
        /* Nordic */
        body.nordic .tag {
            border-color: #88c0d0;
            color: #88c0d0;
        }
        
        body.nordic .wiki-link {
            border-color: #a3be8c;
            color: #a3be8c;
        }
        
        /* Pink */
        body.pink .tag {
            border-color: #d81b60;
            color: #d81b60;
        }
        
        body.pink .wiki-link {
            border-color: #f48fb1;
            color: #f48fb1;
        }
        
        /* Absolute White */
        body.absolute_white .tag {
            border-color: #000000;
            color: #000000;
        }
        
        body.absolute_white .wiki-link {
            border-color: #0000cc;
            color: #0000cc;
        }
        
        /* Absolute Black */
        body.absolute_black .tag {
            border-color: #ffffff;
            color: #ffffff;
        }
        
        body.absolute_black .wiki-link {
            border-color: #58a6ff;
            color: #58a6ff;
        }
        
        /* Chaos */
        body.chaos .tag {
            border-color: #ff00ff;
            color: #ff00ff;
            text-shadow: 0 0 5px #ff00ff;
        }
        
        body.chaos .wiki-link {
            border-color: #00ffff;
            color: #00ffff;
            text-shadow: 0 0 5px #00ffff;
        }
        
        /* Стили для темной темы */
        .dark .callout {
                background: rgba(255, 255, 255, 0.05);
        }
        
        .dark .callout-note {
                border-color: #4da6ff;
                background: rgba(77, 166, 255, 0.1);
        }
        
        .dark .callout-warning {
                border-color: #ffb347;
                background: rgba(255, 179, 71, 0.1);
        }
        
        .dark .callout-important {
                border-color: #ff6b6b;
                background: rgba(255, 107, 107, 0.1);
        }
        
        .dark .callout-tip {
                border-color: #6bff6b;
                background: rgba(107, 255, 107, 0.1);
        }
        
        .dark .callout-caution {
                border-color: #ff4757;
                background: rgba(255, 71, 87, 0.1);
        }
        
        .dark .callout-info {
                border-color: #a855f7;
                background: rgba(168, 85, 247, 0.1);
        }
        
        /* Дополнительные стили для кода и преформатированного текста */
        pre, code {
                font-family: 'Cascadia Code', 'Fira Code', monospace;
                border-radius: 4px;
        }
        
        pre {
                padding: 15px;
                background: #f8f9fa;
                overflow: auto;
        }
        
        .dark pre {
                background: #2d2d2d;
                color: #f8f8f2;
        }
        
        /* ========== АДАПТИВНЫЕ СТИЛИ ДЛЯ MERMAID ========== */
        .mermaid {
            text-align: center;
            margin: 20px 0;
            padding: 15px 10px;
            border-radius: 8px;
            overflow: auto !important;
            display: flex;
            justify-content: center;
            align-items: center;
            width: 100%;
            background: transparent;
            max-width: 100%;
        }

        .mermaid svg {
            max-width: 100% !important;
            width: auto !important;
            height: auto !important;
            display: block;
            margin: 0 auto;
            overflow: visible !important;
        }

        /* Улучшенная адаптивность для тем */
        body.light .mermaid {
            background: #f8f9fa;
            border: 1px solid #e1e4e8;
        }

        body.dark .mermaid {
            background: #2d2d2d;
            border: 1px solid #3c3c3c;
        }

        body.blue .mermaid {
            background: #e6f3ff;
            border: 1px solid #b3d9ff;
        }

        body.green .mermaid {
            background: #e6ffe6;
            border: 1px solid #99e699;
        }

        body.high_contrast .mermaid {
            background: #111100;
            border: 2px solid #ffff00;
        }

        /* Масштабирование по клику */
        .mermaid-svg.mermaid-zoomed {
            transform: scale(1.5);
            transform-origin: center;
            z-index: 1000;
            position: relative;
            box-shadow: 0 0 20px rgba(0,0,0,0.3);
        }

        /* Для узких экранов */
        @media screen and (max-width: 768px) {
            .mermaid {
                padding: 10px 5px;
                font-size: 12px;
            }
            
            .mermaid svg {
                max-height: 300px;
            }
        }
        {CUSTOM_STYLES if CUSTOM_FEATURES_AVAILABLE else ''}
    </style>

    <div id="yaml-container"></div>
    <div id="content"></div>

    <script>
        // ===== QWebChannel / PyBridge инициализация =====
        // PyBridge может появиться не сразу, поэтому используем retry-логику
        // и очередь для команд, пришедших до инициализации
        
        window.PyBridge = null;
        window._pyBridgeReady = false;
        window._pyBridgeQueue = [];   // команды до готовности bridge
        
        // Вспомогательная функция — вызов PyBridge с поддержкой очереди
        window.callPyBridge = function(method, args) {
            if (window._pyBridgeReady && window.PyBridge && typeof window.PyBridge[method] === 'function') {
                try {
                    window.PyBridge[method].apply(window.PyBridge, args);
                } catch(e) {
                    console.warn('callPyBridge error:', method, e.message);
                }
            } else {
                // Откладываем в очередь
                window._pyBridgeQueue.push({ method, args });
                console.log('callPyBridge queued:', method);
            }
        };
        
        function _flushPyBridgeQueue() {
            while (window._pyBridgeQueue.length > 0) {
                const item = window._pyBridgeQueue.shift();
                if (typeof window.PyBridge[item.method] === 'function') {
                    try {
                        window.PyBridge[item.method].apply(window.PyBridge, item.args);
                    } catch(e) {
                        console.warn('flush error:', item.method, e.message);
                    }
                }
            }
        }
        
        function _initQWebChannel() {
            if (typeof QWebChannel !== 'undefined' && typeof qt !== 'undefined' && qt.webChannelTransport) {
                new QWebChannel(qt.webChannelTransport, function(channel) {
                    window.PyBridge = channel.objects.PyBridge || {};
                    window._pyBridgeReady = true;
                    console.log('[PyBridge] QWebChannel ready. Methods:',
                        Object.keys(window.PyBridge).filter(k => typeof window.PyBridge[k] === 'function'));
                    _flushPyBridgeQueue();
                });
            } else {
                // QWebChannel ещё не загружен — повторяем
                console.warn('[PyBridge] QWebChannel not ready, retry in 100ms...');
                setTimeout(_initQWebChannel, 100);
            }
        }
        
        // Запускаем немедленно (bridge уже должен быть установлен Python до setHtml)
        _initQWebChannel();
        
        // Логика рендера
        {render_logic_here}
    </script>
</body>
</html>
"""