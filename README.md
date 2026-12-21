# Sprint Board + Desktop Buddy

A zero-friction, Neo-Brutalist productivity board designed for students to stay consistent without feeling like extra homework.

**Live Demo (Web Board):** https://sprint-board-efwn.onrender.com/  
**Repo:** https://github.com/Srimaha02/sprint-board

## Features
- **Dynamic Sprint Duration:** Choose 7, 15, 21, 30, 60, or 90 days (auto-adjusts grid layout).
- **1-Click Student Presets:** Instant setups for *Placements*, *Semester Exams*, or *Mini-Projects*.
- **Interactive Doodle Tour:** First-time animated curved SVG arrow tour (`? Tour` button anytime).
- **2-Day LinkedIn Draft Generator:** Auto-drafts public updates from your real completed tasks and notes.
- **Rest Day Shield:** Protect your streak once per sprint on busy exam/sick days.
- **Locked Wrapped Receipt:** Unlocks on your final sprint day with a downloadable PNG scorecard.
- **JSON Backup:** Export your logs anytime with one click.

## Optional: Local Windows Desktop Buddy (`streak_buddy.pyw`)
A matching Neo-Brutalist desktop widget synced live with the web board via `streak_data.json`.
- Shows dynamic moods (`happy`, `lazy`, `dead`) with optional audio cues.
- **Active Window Focus Guard:** Detects distracting tabs during overdue tasks (`pygetwindow`).

### Run Locally
```bash
pip install flask pillow pygame pygetwindow
python app.py
# In a separate terminal (or double-click start_buddy.bat):
python streak_buddy.pyw
