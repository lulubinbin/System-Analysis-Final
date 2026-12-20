# System-Analysis-Final

Abel Ledrappier, Pauline Bereau, Lubin Ouisse

## Installation & Setup

### 1. Clone the repository
```bash
git clone <REPO_URL>
cd System-Analysis-Final
```

### 2. Create and activate a Python virtual environment

* **Linux / macOS:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

* **Windows (PowerShell):**
  ```powershell
  python -m venv venv
  .\venv\Scripts\Activate.ps1
  ```

### 3. Install dependencies
```bash
pip install --upgrade pip
pip install -e .
```
*(If a `requirements.txt` file is used instead of `pyproject.toml`, run `pip install -r requirements.txt`.)*

### 4. Configure environment variables (optional)
If a `.env.example` file is present for AI features:
```bash
cp .env.example .env
```
Add your API key inside `.env` if required.

### 5. Run the application
```bash
python -m src.ui.app
```
Open `http://localhost:8080` in your browser.

---

## Features

### Story & Chapter Management
* **Multi-Story Workspace:** Create, switch between, and automatically persist stories locally.
* **Chapter Organization:** Create chapters, rename chapter titles, and delete chapters with a confirmation dialog.
* **Scene Protection:** Prevents accidental deletion of chapters containing locked scenes.

### Scene Writing & Editing
* **Scene Editor:** Create, select, edit, and manage scenes within each chapter.
* **Scene Status & Locking:** Lock finalized scenes to protect them from unintended modifications or deletion.

### Worldbuilding & Story Bible (CRUD)
* **Characters Directory:**
  * Create, edit, and delete character cards.
  * Manage character **Name**, **Role** (`Protagonist`, `Antagonist`, `Supporting`, `Minor`), **Background**, **Personality**, and **Linked Locations**.
* **Locations Directory:**
  * Create, edit, and delete location cards.
  * Manage location **Name**, **Setting Type** (`Exterior`, `Interior`, `Transition`, `Other`), **Atmosphere**, and **Sensory Details**.
* **Blank Topic Cards:**
  * Create, manage, and delete custom blank topic cards for flexible worldbuilding notes, lore, factions, items, or miscellaneous story concepts.

### AI Writing Assistant
* **Contextual AI Drawer:** Integrated side drawer synchronized with the active story, characters, and locations to assist during writing.

