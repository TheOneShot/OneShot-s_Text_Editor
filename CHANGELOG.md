# CHANGELOG.md
> мажор.минор.патч

## [1.2.0] - 2026-04-08
### Added
- `src/` modular architecture with clear separation of concerns
- `src/core/` directory for pure business logic (no GUI dependencies)
- `src/gui/` directory with organized UI components (panels/, dialogs/, themes/)
- enhanced startup statistics output with emoji and Unicode formatting
- architecture diagram visualization in startup message
- module status checklist in the startup output
- detailed per-file statistics in startup diagnostics
### Changed
- restructured project from flat layout to modular `src/` architecture
- `config/` and `logs/` directories now visible (renamed from `.conf/`, `.logs/`)
- `gui_modules/` → `src/gui/` with panels/, dialogs/ subdirectories
- `modules/` → `src/core/` with editor/, timeline/ subdirectories
- `render_logic.py` → `src/core/render.py`
- `main.py` → `src/app.py` (logic) + wrapper `main.py` (entry point)
- all 23+ Python files updated with new import paths
- logging path initialization to work with new `logs/` directory location
### Fixed
- import statements throughout codebase for new directory structure
- file path resolution for logs directory from project root
- startup statistics function to scan actual file locations

## [1.1.2] - 2026-03-26
### Added
- `legacy/` directory
- an option in Settings in the activity bar to enable/disable legacy modules
- legacy handling logic
### Changed
- `canvans.py` is no longer supported and is marked as "Legacy"
- `templates.py`: information related to Canvans
### Fixed
- `main.py`: output for statistics modules
- `CHANGELOG.md` and `CHANGELOG_RU.md`: typos

## [1.1.1] - 2026-03-25
### Fixed
- `.conf/` and `.logs/` directories are now included in the repository

## [1.1.0] - 2026-03-25
### Added
- `.conf/` directory for the configuration file: `.markdown_editor_config.json`
- `.logs/` directory for the log file: `markdown_editor.log`
- `gui_modules/` directory for GUI-related modules: `file_explorer.py`, `gui.py`, `multi_panel.py`, `templates.py`, `themes.py`, `toolbar.py`
- entry in `.gitignore`: `.markdown_editor_config.json`
- `LICENSE.md` between versions `1.0.4.1` (`1.0.5`) and `1.0.6`
### Changed
- `main.py`: the configuration file is now created in the `.conf/` folder next to `main.py`, instead of the user's home directory
- `main.py`: the log file is now created in `.logs/` next to `main.py`
- `main.py`: if the configuration file is missing, the directory is not opened and file scanning is not performed
- `toolbar.py`: fixed theme bug for some default widgets — when no configuration file is present, it now defaults to `"dark"` instead of `"light"`
- `floating_notes.py`: fixed smooth window appearance bug on Windows

## [1.0.6] - 2026-03-24
### Changed
- `floating_notes.py`: positioning of the non-modal window
- `CHANGELOG.md` and `CHANGELOG_RU.md`: version format (three digits: "major.minor.patch")
- `run_debug.bat`: now the script launches `.venv` instead of Python and pip from PATH, and also deactivates `.venv`

## [1.0.5] - 2026-03-22
### Fixed
- `CHANGELOG.md` and `CHANGELOG_RU.md`: date format inconsistency

## [1.0.4] - 2026-03-22
### Fixed
- `floating_notes.py`: Wayland compatibility
### Added
- `main.py`: system detection, window creation logic for Wayland

## [1.0.3] - 2026-03-21
### Fixed
- errors in `CHANGELOG.md`
### Changed
- some structure in `CHANGELOG.md`
- subsequent commits will be in English
### Added
- the changelog is now split into `CHANGELOG.md` and `CHANGELOG_RU.md`

## [1.0.2] - 2026-03-21
### Added
- `CHANGELOG.md`
### Changed
- minor adjustment in `README.md`

## [1.0.1] - 2026-03-21
### Fixed
- compatibility with Python 3.13 and PyQt6
### Changed
- updated dependencies in `requirements.txt`
- added and clarified documentation in `README.md`

## [1.0.0] - 2026-03-21
### Release
- project pushed to GitHub (Initial commit)