Дерево проекта:

OneShot-s_text_editor/
│
├── config/                      # было .conf/
│
├── logs/                        # было .logs/
│
├── src/
│   ├── core/                    # чистая бизнес-логика, без GUI
│   │   ├── editor/
│   │   │   ├── advanced.py      # из modules/advanced_editor.py
│   │   │   └── html.py          # из modules/html_editor.py
│   │   ├── timeline/            # объединить editor + logic
│   │   │   ├── editor.py
│   │   │   └── logic.py
│   │   ├── backlinks.py
│   │   ├── render.py            # из render_logic.py
│   │   └── settings.py
│   │
│   ├── gui/                     # было gui_modules/
│   │   ├── panels/
│   │   │   ├── file_explorer.py
│   │   │   └── multi_panel.py
│   │   ├── dialogs/
│   │   │   ├── help.py          # из modules/help_dialog.py
│   │   │   └── floating_notes.py
│   │   ├── themes/              # разбить themes.py по темам
│   │   │   ├── base.py
│   │   │   ├── dark.py
│   │   │   └── light.py
│   │   ├── toolbar.py
│   │   ├── templates.py
│   │   └── app.py               # из gui.py — только инициализация
│   │
│   └── app.py                   # тонкий оркестратор, был main.py
│
├── main.py                      # буквально: from src.app import run; run()
├── requirements.txt
└── ...