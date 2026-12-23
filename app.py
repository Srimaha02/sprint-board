import os
import json
from datetime import date, timedelta
from flask import Flask, request, jsonify, render_template_string, Response

app = Flask(__name__)
STATE_FILE = "streak_data.json"

PRESETS = {
    "placements": {
        "label": "Placements",
        "tasks": [
            {"category": "DSA", "title": "NeetCode 150 / Java DSA", "target_time": "19:30", "mins": 45},
            {"category": "Core CS", "title": "OS / DBMS / CN Revision", "target_time": "21:00", "mins": 30},
            {"category": "Project", "title": "Spring Boot / DevOps Build", "target_time": "", "mins": 60},
            {"category": "Prep", "title": "GitHub Copilot / AWS Prep", "target_time": "", "mins": 30},
        ],
    },
    "exams": {
        "label": "Semester Exams",
        "tasks": [
            {"category": "Core CS", "title": "Unit-wise Important Topics", "target_time": "19:00", "mins": 60},
            {"category": "Learning", "title": "Previous Year Question Papers", "target_time": "20:30", "mins": 45},
            {"category": "Prep", "title": "Short Notes & Diagram Revision", "target_time": "", "mins": 30},
        ],
    },
    "project": {
        "label": "Mini-Project",
        "tasks": [
            {"category": "Project", "title": "Build 1 Core Feature / API", "target_time": "19:30", "mins": 60},
            {"category": "Learning", "title": "Test, Fix Bugs & Push to GitHub", "target_time": "21:00", "mins": 30},
            {"category": "Prep", "title": "Update README / Architecture Notes", "target_time": "", "mins": 20},
        ],
    },
}

DEFAULT_STATE = {
    "user_name": "Sri Mahalakshmi",
    "challenge_name": "Sprint Board",
    "challenge_start_date": date.today().isoformat(),
    "challenge_days": 15,
    "linkedin_interval_days": 2,
    "streak": 0,
    "rest_shields_left": 1,
    "rest_days_used": [],
    "last_active_date": None,
    "last_linkedin_post_date": date.today().isoformat(),
    "current_day": date.today().isoformat(),
    "history": {},
    "tasks": [
        {"id": 1, "category": "DSA", "title": "NeetCode 150 / Java DSA", "target_time": "19:30", "mins": 45, "done": False},
        {"id": 2, "category": "Core CS", "title": "OS / DBMS / CN Revision", "target_time": "21:00", "mins": 30, "done": False},
        {"id": 3, "category": "Project", "title": "Spring Boot / DevOps Build", "target_time": "", "mins": 60, "done": False},
        {"id": 4, "category": "Prep", "title": "GitHub Copilot / AWS Prep", "target_time": "", "mins": 30, "done": False},
        {"id": 5, "category": "Learning", "title": "Update Obsidian Notes", "target_time": "", "mins": 15, "done": False},
    ],
}


def load_state():
    if not os.path.exists(STATE_FILE):
        save_state(DEFAULT_STATE)
        return DEFAULT_STATE.copy()
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    for k, v in DEFAULT_STATE.items():
        if k not in data:
            data[k] = v
    for t in data.get("tasks", []):
        t.setdefault("mins", 30)

    today_str = date.today().isoformat()
    if data.get("current_day") != today_str:
        for t in data.get("tasks", []):
            t["done"] = False
        data["current_day"] = today_str
        save_state(data)
    return data


def save_state(data):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def record_today_history(data, note=None):
    today_str = date.today().isoformat()
    tasks = data.get("tasks", [])
    done_tasks = [t for t in tasks if t.get("done")]
    hist = data.setdefault("history", {})
    existing_note = hist.get(today_str, {}).get("note", "")

    hist[today_str] = {
        "done": len(done_tasks),
        "total": len(tasks),
        "mins_total": sum(int(t.get("mins", 0)) for t in done_tasks),
        "completed_tasks": [
            {"category": t.get("category", "General"), "title": t.get("title", ""), "mins": int(t.get("mins", 0))}
            for t in done_tasks
        ],
        "note": note if note is not None else existing_note,
    }


def generate_linkedin_draft(data):
    history = data.get("history", {})
    today = date.today()
    recent_items = []
    recent_notes = []

    for offset in (0, 1):
        iso = (today - timedelta(days=offset)).isoformat()
        info = history.get(iso, {})
        for t in info.get("completed_tasks", []):
            if t["category"] != "DSA":
                recent_items.append(f"{t['category']}: {t['title']}")
        if info.get("note"):
            recent_notes.append(info["note"].strip())

    challenge_days = int(data.get("challenge_days", 15))
    start_d = date.fromisoformat(data["challenge_start_date"])
    day_num = min(challenge_days, max(1, (today - start_d).days + 1))

    highlights = list(dict.fromkeys(recent_items))[:3]
    work_line = ", ".join(highlights) if highlights else "consistent learning and project building"
    note_line = f"\nKey takeaway: {recent_notes[0]}" if recent_notes else ""

    return (
        f"Day {day_num}/{challenge_days} of my {data['challenge_name']}!\n"
        f"Over the last 2 days, I focused on: {work_line}.{note_line}\n"
        f"Keeping the momentum alive one small win at a time.\n"
        f"#{challenge_days}DaySprint #BuildInPublic #Consistency"
    )


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Sprint Board</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&family=Space+Grotesk:wght@500;700&family=Syne:wght@700;800&display=swap" rel="stylesheet">
  <script src="https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/canvas-confetti@1.9.3/dist/confetti.browser.min.js"></script>
  <style>
    :root {
      --bg: #FAF6F0;
      --ink: #18181B;
      --card: #FFFFFF;
      --coral: #FF5A5F;
      --mint: #2DD4BF;
      --amber: #FBBF24;
      --lilac: #C4B5FD;
      --muted: #64748B;
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 26px 16px 60px;
      background-color: var(--bg);
      background-image:
        linear-gradient(to right, rgba(24,24,27,0.05) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(24,24,27,0.05) 1px, transparent 1px);
      background-size: 28px 28px;
      color: var(--ink);
      font-family: 'Space Grotesk', sans-serif;
      display: flex;
      justify-content: center;
    }
    .container { width: 100%; max-width: 820px; position: relative; }

    /* Header */
    .header { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 14px; margin-bottom: 18px; }
    .title { font-family: 'Syne', sans-serif; font-size: 32px; font-weight: 800; margin: 0; letter-spacing: -0.5px; }
    .title span { background: var(--amber); padding: 0 8px; border: 2px solid var(--ink); border-radius: 6px; display: inline-block; transform: rotate(-1.2deg); }
    .subtitle { font-size: 13px; color: var(--muted); font-weight: 600; margin-top: 4px; }
    .header-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

    .chip { background: var(--mint); border: 2px solid var(--ink); border-radius: 999px; padding: 7px 14px; font-weight: 700; font-size: 13px; box-shadow: 3px 3px 0 var(--ink); }
    .chip-time { background: #E0F2FE; }
    .btn {
      font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 13px;
      padding: 8px 13px; border: 2px solid var(--ink); border-radius: 10px;
      box-shadow: 3px 3px 0 var(--ink); cursor: pointer; transition: transform 0.1s, box-shadow 0.1s;
    }
    .btn:hover { transform: translate(-1px, -1px); box-shadow: 4px 4px 0 var(--ink); }
    .btn:active { transform: translate(2px, 2px); box-shadow: 1px 1px 0 var(--ink); }
    .btn-coral { background: var(--coral); color: #fff; }
    .btn-dark { background: var(--ink); color: #fff; }
    .btn-mint { background: var(--mint); color: var(--ink); }
    .btn-white { background: #fff; color: var(--ink); }
    .btn-amber { background: var(--amber); color: var(--ink); }
    .btn-locked { background: #E2E8F0; color: #475569; }
    .btn-sm { padding: 5px 10px; font-size: 12px; box-shadow: 2px 2px 0 var(--ink); }

    /* Quick Preset Strip */
    .preset-strip {
      display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;
      background: #fff; border: 2px dashed var(--ink); border-radius: 12px; padding: 10px 14px; margin-bottom: 18px;
    }
    .preset-btns { display: flex; gap: 8px; flex-wrap: wrap; }

    /* Top Grid */
    .top-grid { display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; margin-bottom: 18px; }
    @media (max-width: 720px) { .top-grid { grid-template-columns: 1fr; } }

    .card { background: var(--card); border: 2.5px solid var(--ink); border-radius: 16px; box-shadow: 5px 5px 0 var(--ink); padding: 18px; }
    .card-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; gap: 8px; }
    .card-title { font-family: 'Syne', sans-serif; font-size: 17px; font-weight: 700; margin: 0; }

    .bar-bg { height: 11px; background: #F1F5F9; border: 2px solid var(--ink); border-radius: 999px; overflow: hidden; margin-bottom: 12px; }
    .bar-fill { height: 100%; background: linear-gradient(90deg, var(--coral), var(--amber)); transition: width 0.3s; }
    .dots { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; max-height: 220px; overflow-y: auto; padding-right: 2px; }
    .dot {
      height: 32px; border: 2px solid #CBD5E1; border-radius: 8px;
      display: flex; align-items: center; justify-content: center;
      font-size: 11px; font-weight: 700; color: #94A3B8; background: #F8FAFC; cursor: pointer;
    }
    .dot.done { background: var(--mint); border-color: var(--ink); color: var(--ink); box-shadow: 2px 2px 0 var(--ink); }
    .dot.rest { background: #DDD6FE; border-color: var(--ink); color: var(--ink); box-shadow: 2px 2px 0 var(--ink); }
    .dot.today { background: var(--amber); border-color: var(--ink); color: var(--ink); box-shadow: 2px 2px 0 var(--ink); }

    /* Ticket Card */
    .ticket {
      background: #FFF1F2; border: 2.5px solid var(--ink); border-radius: 16px;
      box-shadow: 5px 5px 0 var(--ink); padding: 16px; display: flex; flex-direction: column; justify-content: space-between;
    }
    .ticket-badge { display: inline-block; background: var(--coral); color: #fff; font-size: 10px; font-weight: 700; letter-spacing: 0.7px; padding: 3px 8px; border-radius: 999px; border: 1.5px solid var(--ink); margin-bottom: 8px; }
    .draft-box { background: #fff; border: 1.5px dashed rgba(24,24,27,0.35); border-radius: 8px; padding: 8px 10px; font-size: 12px; line-height: 1.4; white-space: pre-wrap; margin: 8px 0 10px; color: #334155; max-height: 105px; overflow-y: auto; }

    /* Selected Day Log Panel */
    .log-panel { display: none; background: #F8FAFC; border: 2px dashed var(--ink); border-radius: 12px; padding: 12px 14px; margin-top: 12px; font-size: 13px; }

    /* Task Rows */
    .task-row { display: flex; align-items: center; justify-content: space-between; padding: 11px 6px; border-bottom: 1.5px solid #F1F5F9; gap: 10px; }
    .task-row:last-child { border-bottom: none; }
    .task-left { display: flex; align-items: center; gap: 10px; cursor: pointer; flex: 1; flex-wrap: wrap; }
    .check-box { width: 22px; height: 22px; border: 2px solid var(--ink); border-radius: 6px; display: flex; align-items: center; justify-content: center; font-size: 14px; font-weight: 800; background: #fff; flex-shrink: 0; }
    .check-box.checked { background: var(--mint); }
    .tag { font-size: 11px; font-weight: 700; padding: 2px 8px; border: 1.5px solid var(--ink); border-radius: 6px; background: var(--lilac); }
    .tag[data-cat="DSA"] { background: #BFDBFE; }
    .tag[data-cat="Core CS"] { background: #DDD6FE; }
    .tag[data-cat="Project"] { background: #FDE68A; }
    .tag[data-cat="Prep"] { background: #FBCFE8; }
    .tag[data-cat="Learning"] { background: #A7F3D0; }
    .task-title { font-size: 14px; font-weight: 600; }
    .done-text { text-decoration: line-through; color: #94A3B8; }
    .pill { font-size: 11px; font-weight: 700; padding: 2px 7px; border: 1.5px solid var(--ink); border-radius: 6px; background: #FEF3C7; }
    .pill-min { background: #E0F2FE; }
    .del-btn { background: transparent; border: none; font-size: 16px; font-weight: 700; color: var(--coral); cursor: pointer; }

    /* Forms */
    .add-form { display: flex; gap: 8px; margin-top: 14px; padding-top: 12px; border-top: 2px solid var(--ink); flex-wrap: wrap; }
    select, input[type="text"], input[type="time"], input[type="number"], input[type="date"] {
      font-family: 'Space Grotesk', sans-serif; font-size: 13px; padding: 8px 10px;
      border: 2px solid var(--ink); border-radius: 9px; background: #fff; color: var(--ink); outline: none;
    }
    input[type="text"] { flex: 1; min-width: 160px; }
    input[type="number"] { width: 78px; }
    .note-row { display: flex; gap: 8px; margin-top: 12px; }

    /* Animated Doodle Tour Overlay */
    #tourOverlay {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(24, 24, 27, 0.52);
      z-index: 300;
      pointer-events: auto;
    }
    #tourSvg {
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100vh;
      pointer-events: none;
      z-index: 302;
    }
    .doodle-path {
      fill: none;
      stroke: #FBBF24;
      stroke-width: 4;
      stroke-linecap: round;
      stroke-linejoin: round;
      stroke-dasharray: 420;
      stroke-dashoffset: 420;
      animation: drawArrow 0.7s ease-out forwards;
    }
    @keyframes drawArrow {
      to { stroke-dashoffset: 0; }
    }
    .tour-highlight {
      position: relative !important;
      z-index: 305 !important;
      box-shadow: 0 0 0 4px #FBBF24, 0 0 25px rgba(251,191,36,0.6) !important;
      border-radius: 14px;
    }
    #tourBubble {
      position: fixed;
      z-index: 310;
      background: #FEF9C3;
      border: 2.5px solid #18181B;
      border-radius: 14px;
      box-shadow: 5px 5px 0 #18181B;
      padding: 14px 16px;
      max-width: 270px;
      color: #18181B;
      animation: popIn 0.25s ease-out;
    }
    @keyframes popIn {
      from { transform: scale(0.88); opacity: 0; }
      to { transform: scale(1); opacity: 1; }
    }
    #tourTitle {
      font-family: 'Caveat', cursive;
      font-size: 24px;
      font-weight: 700;
      line-height: 1.05;
      margin-bottom: 4px;
    }
    #tourText {
      font-size: 13px;
      font-weight: 600;
      line-height: 1.35;
      margin-bottom: 12px;
    }
    .tour-btns { display: flex; justify-content: space-between; align-items: center; gap: 8px; }

    /* Toast */
    .toast {
      display: none; position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%);
      background: var(--ink); color: #fff; padding: 10px 18px; border-radius: 999px;
      font-size: 13px; font-weight: 700; z-index: 400; box-shadow: 4px 4px 0 var(--coral);
    }

    /* Modals */
    .modal-backdrop { display: none; position: fixed; inset: 0; background: rgba(24,24,27,0.55); backdrop-filter: blur(3px); justify-content: center; align-items: center; padding: 16px; z-index: 150; }
    .modal-card { background: var(--bg); border: 3px solid var(--ink); border-radius: 18px; box-shadow: 8px 8px 0 var(--ink); width: 100%; max-width: 440px; padding: 22px; }
    .field { margin-bottom: 12px; }
    .field label { display: block; font-size: 12px; font-weight: 700; margin-bottom: 4px; }
    .field input, .field select { width: 100%; }

    /* High-Tech Spotify/LinkedIn Style Wrapped Story Deck */
    #wrappedModal {
      background: rgba(10, 10, 14, 0.92);
      backdrop-filter: blur(10px);
    }
    .story-shell {
      position: relative;
      width: 100%;
      max-width: 390px;
      height: 620px;
      border: 3px solid #18181B;
      border-radius: 26px;
      overflow: hidden;
      box-shadow: 0 25px 60px rgba(0, 0, 0, 0.65);
      display: flex;
      flex-direction: column;
      color: #FFFFFF;
    }
    .story-progress {
      position: absolute;
      top: 14px; left: 14px; right: 14px;
      display: flex; gap: 6px;
      z-index: 20;
    }
    .story-bar {
      flex: 1; height: 4px;
      background: rgba(255,255,255,0.28);
      border-radius: 99px; overflow: hidden;
    }
    .story-bar-fill {
      height: 100%; width: 0%;
      background: #FFFFFF;
      transition: width 0.35s ease;
    }
    .story-close {
      position: absolute; top: 26px; right: 16px;
      z-index: 25; background: rgba(0,0,0,0.45);
      color: #fff; border: 1.5px solid rgba(255,255,255,0.4);
      border-radius: 99px; width: 32px; height: 32px;
      font-weight: 800; cursor: pointer;
    }
    .story-slide {
      display: none;
      flex: 1;
      padding: 58px 26px 80px;
      flex-direction: column;
      justify-content: center;
      animation: slideFade 0.4s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .story-slide.active { display: flex; }
    @keyframes slideFade {
      from { opacity: 0; transform: translateY(18px) scale(0.97); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }
    .s-bg-1 { background: linear-gradient(155deg, #0F172A 0%, #312E81 55%, #FF5A5F 100%); }
    .s-bg-2 { background: linear-gradient(155deg, #064E3B 0%, #0F766E 55%, #2DD4BF 100%); }
    .s-bg-3 { background: linear-gradient(155deg, #1E1B4B 0%, #6D28D9 60%, #EC4899 100%); }
    .s-bg-4 { background: linear-gradient(155deg, #7C2D12 0%, #EA580C 50%, #FBBF24 100%); color: #18181B; }
    .s-bg-5 { background: #FAF6F0; color: #18181B; }

    .story-kicker {
      font-size: 11px; font-weight: 800; letter-spacing: 2px;
      text-transform: uppercase; opacity: 0.85; margin-bottom: 10px;
    }
    .story-hero {
      font-family: 'Syne', sans-serif;
      font-size: 46px; font-weight: 800; line-height: 1.02; margin: 0 0 12px;
    }
    .story-big-num {
      font-family: 'Syne', sans-serif;
      font-size: 72px; font-weight: 800; line-height: 1;
    }
    .cat-row { margin-bottom: 14px; }
    .cat-meta { display: flex; justify-content: space-between; font-size: 13px; font-weight: 700; margin-bottom: 5px; }
    .cat-track { height: 14px; background: rgba(255,255,255,0.2); border-radius: 99px; overflow: hidden; }
    .cat-fill { height: 100%; background: #FBBF24; border-radius: 99px; transition: width 0.6s ease; }

    .story-nav {
      position: absolute; bottom: 18px; left: 18px; right: 18px;
      display: flex; justify-content: space-between; gap: 10px; z-index: 25;
    }
    .poster-grid {
      display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 16px 0;
    }
    .poster-box {
      background: #fff; border: 2px solid #18181B; border-radius: 12px;
      padding: 12px; box-shadow: 3px 3px 0 #18181B; text-align: center;
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div>
        <h1 class="title" id="sprintTitle"><span>Sprint</span> Board</h1>
        <div class="subtitle" id="userSubtitle">Built for Sri Mahalakshmi • Synced with Desktop Buddy</div>
      </div>
      <div class="header-actions">
        <div class="chip" id="streakBadge">🔥 0 Days</div>
        <div class="chip chip-time" id="todayMinsBadge">⏱ 0m</div>
        <button class="btn btn-white" id="shieldBtn" onclick="useRestShield()">🛡️ Shield (1)</button>
        <button class="btn btn-white" onclick="openSettings()">⚙️ Settings</button>
        <a href="/api/export" class="btn btn-white" style="text-decoration:none; color:inherit;">⬇ Backup</a>
        <button class="btn btn-amber" onclick="startTour(true)">✏️ Tour</button>
        <button class="btn btn-locked" id="wrappedBtn" onclick="handleWrappedClick()">🔒 Wrapped</button>
      </div>
    </div>

    <!-- 1-Click Student Preset Strip -->
    <div class="preset-strip" id="presetCard">
      <div style="font-size:12px; font-weight:700;">⚡ Quick Setup — Load a 1-Click Student Pack:</div>
      <div class="preset-btns">
        <button class="btn btn-white btn-sm" onclick="applyPreset('placements')">💼 Placements</button>
        <button class="btn btn-white btn-sm" onclick="applyPreset('exams')">📚 Semester Exams</button>
        <button class="btn btn-white btn-sm" onclick="applyPreset('project')">🛠️ Mini-Project</button>
      </div>
    </div>

    <div class="top-grid">
      <div class="card" id="dayGridCard">
        <div class="card-head">
          <h3 class="card-title" id="dayLabel">Day 1 of 15</h3>
          <span id="dateRangeLabel" style="font-size:12px; font-weight:700; color:var(--muted);">—</span>
        </div>
        <div class="bar-bg"><div class="bar-fill" id="progressBar" style="width: 6%;"></div></div>
        <div class="dots" id="dayDots"></div>
        <div class="log-panel" id="dayLogPanel"></div>
      </div>

      <div class="ticket" id="linkedinCard">
        <div>
          <span class="ticket-badge">2-DAY LINKEDIN DRAFT</span>
          <div style="font-size:13px; font-weight:700;" id="linkedinStatus">Checking...</div>
          <div class="draft-box" id="linkedinDraft">Generating draft from your recent logs...</div>
        </div>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-white" style="flex:1;" onclick="copyDraft()">Copy Draft</button>
          <button class="btn btn-dark" style="flex:1;" id="liBtn" onclick="markLinkedinPosted()">Mark Posted</button>
        </div>
      </div>
    </div>

    <div class="card" id="checklistCard">
      <div class="card-head">
        <h3 class="card-title">Today's Checklist</h3>
        <span style="font-size:12px; font-weight:700; color:var(--muted);">Click any day box above to inspect past logs</span>
      </div>
      <div id="taskList"></div>

      <div class="add-form">
        <select id="catInput">
          <option value="DSA">DSA</option>
          <option value="Core CS">Core CS</option>
          <option value="Project">Project</option>
          <option value="Prep">Prep</option>
          <option value="Learning">Learning</option>
        </select>
        <input type="text" id="titleInput" placeholder="Add a new task..." />
        <input type="number" id="minsInput" placeholder="Mins" value="30" min="5" max="480" title="Estimated minutes" />
        <input type="time" id="timeInput" title="Optional deadline" />
        <button class="btn btn-mint" onclick="addTask()">+ Add</button>
      </div>

      <div class="note-row">
        <input type="text" id="dailyNoteInput" placeholder="Optional 1-line learning log / key takeaway (used in LinkedIn draft & Wrapped)..." />
        <button class="btn btn-amber" onclick="saveDailyNote()">Save Note</button>
      </div>
    </div>
  </div>

  <!-- Animated Curved Doodle Tour -->
  <div id="tourOverlay">
    <svg id="tourSvg"></svg>
    <div id="tourBubble">
      <div id="tourTitle"></div>
      <div id="tourText"></div>
      <div class="tour-btns">
        <button class="btn btn-white btn-sm" onclick="endTour()">Skip</button>
        <span id="tourStepCount" style="font-size:11px; font-weight:700; color:#64748B;">1/7</span>
        <button class="btn btn-dark btn-sm" id="tourNextBtn" onclick="nextTourStep()">Next →</button>
      </div>
    </div>
  </div>

  <!-- Settings Modal -->
  <div class="modal-backdrop" id="settingsModal" onclick="if(event.target.id==='settingsModal')this.style.display='none'">
    <div class="modal-card" onclick="event.stopPropagation()">
      <h3 style="font-family:'Syne',sans-serif; margin-top:0;">Sprint Settings</h3>
      <div class="field">
        <label>Your Name</label>
        <input type="text" id="setName" />
      </div>
      <div class="field">
        <label>Challenge Name</label>
        <input type="text" id="setChallenge" />
      </div>
      <div class="field">
        <label>Duration (Days)</label>
        <select id="setDays">
          <option value="7">7 Days (1 Week)</option>
          <option value="15">15 Days (Sprint)</option>
          <option value="21">21 Days (Habit)</option>
          <option value="30">30 Days (1 Month)</option>
          <option value="60">60 Days (2 Months)</option>
          <option value="90">90 Days (3 Months)</option>
        </select>
      </div>
      <div class="field">
        <label>Start Date</label>
        <input type="date" id="setStart" />
      </div>
      <div style="display:flex; gap:8px; justify-content:flex-end;">
        <button class="btn btn-white" onclick="document.getElementById('settingsModal').style.display='none'">Cancel</button>
        <button class="btn btn-mint" onclick="saveSettings()">Save Settings</button>
      </div>
    </div>
  </div>

  <!-- High-Tech Spotify/LinkedIn Style Wrapped Modal -->
  <div class="modal-backdrop" id="wrappedModal" onclick="if(event.target.id==='wrappedModal')closeWrapped()">
    <div class="story-shell" id="wrappedCapture" onclick="event.stopPropagation()">
      <div class="story-progress">
        <div class="story-bar"><div class="story-bar-fill" id="sb0"></div></div>
        <div class="story-bar"><div class="story-bar-fill" id="sb1"></div></div>
        <div class="story-bar"><div class="story-bar-fill" id="sb2"></div></div>
        <div class="story-bar"><div class="story-bar-fill" id="sb3"></div></div>
        <div class="story-bar"><div class="story-bar-fill" id="sb4"></div></div>
      </div>
      <button class="story-close" onclick="closeWrapped()">✕</button>

      <!-- Slide 1: Intro -->
      <div class="story-slide s-bg-1 active" data-slide="0">
        <div class="story-kicker" id="wS1Badge">SPRINT WRAPPED</div>
        <h2 class="story-hero">You actually<br>showed up.</h2>
        <div style="font-size:15px; opacity:0.9; font-weight:600;" id="wS1Meta"></div>
      </div>

      <!-- Slide 2: Hours & Active Days -->
      <div class="story-slide s-bg-2" data-slide="1">
        <div class="story-kicker">TOTAL FOCUS LOGGED</div>
        <div class="story-big-num" id="wS2Hours">0h</div>
        <div style="font-size:16px; font-weight:700; margin:8px 0 24px;" id="wS2Tasks">0 tasks crushed</div>
        <div style="background:rgba(0,0,0,0.22); border-radius:16px; padding:16px;">
          <div style="font-size:12px; opacity:0.85; font-weight:700;">CONSISTENCY SCORE</div>
          <div style="font-family:'Syne',sans-serif; font-size:38px; font-weight:800;" id="wS2Pct">0%</div>
          <div style="font-size:13px;" id="wS2Days">0/15 active days</div>
        </div>
      </div>

      <!-- Slide 3: Top Categories -->
      <div class="story-slide s-bg-3" data-slide="2">
        <div class="story-kicker">YOUR TOP OBSESSION</div>
        <h2 class="story-hero" style="font-size:36px;" id="wS3Top">—</h2>
        <div id="wS3Bars" style="margin-top:16px;"></div>
      </div>

      <!-- Slide 4: Persona -->
      <div class="story-slide s-bg-4" data-slide="3">
        <div class="story-kicker" style="color:#18181B;">YOUR SPRINT PERSONA</div>
        <h2 class="story-hero" style="font-size:38px;" id="wS4Persona">THE BUILDER</h2>
        <div style="font-size:17px; font-weight:700; line-height:1.4;" id="wS4Desc"></div>
      </div>

      <!-- Slide 5: Shareable Official Poster -->
      <div class="story-slide s-bg-5" data-slide="4" id="posterSlide">
        <div style="text-align:center;">
          <span style="background:#FF5A5F; color:#fff; font-size:10px; font-weight:800; padding:4px 10px; border-radius:99px; border:2px solid #18181B;" id="wS5Tag">OFFICIAL SPRINT RECEIPT</span>
          <h2 style="font-family:'Syne',sans-serif; font-size:26px; margin:10px 0 2px;" id="wS5User">Wrapped</h2>
          <div style="font-size:12px; color:#64748B; font-weight:700;" id="wS5Dates"></div>
        </div>
        <div class="poster-grid">
          <div class="poster-box"><div style="font-family:'Syne',sans-serif; font-size:26px; font-weight:800;" id="wS5Tasks">0</div><div style="font-size:11px; font-weight:700; color:#64748B;">TASKS</div></div>
          <div class="poster-box"><div style="font-family:'Syne',sans-serif; font-size:26px; font-weight:800;" id="wS5Hours">0h</div><div style="font-size:11px; font-weight:700; color:#64748B;">FOCUS</div></div>
          <div class="poster-box"><div style="font-family:'Syne',sans-serif; font-size:26px; font-weight:800;" id="wS5Pct">0%</div><div style="font-size:11px; font-weight:700; color:#64748B;">CONSISTENCY</div></div>
          <div class="poster-box"><div style="font-family:'Syne',sans-serif; font-size:20px; font-weight:800;" id="wS5Top">—</div><div style="font-size:11px; font-weight:700; color:#64748B;">TOP FOCUS</div></div>
        </div>
        <div style="background:#FBBF24; border:2px solid #18181B; border-radius:12px; padding:10px; text-align:center; font-weight:800; font-size:14px; box-shadow:3px 3px 0 #18181B;" id="wS5Persona"></div>
        <button class="btn btn-coral" style="width:100%; margin-top:16px;" onclick="downloadWrappedPng()">📸 Download Shareable Poster (PNG)</button>
      </div>

      <div class="story-nav" id="storyNav">
        <button class="btn btn-white btn-sm" onclick="moveWrappedSlide(-1)">← Back</button>
        <button class="btn btn-amber btn-sm" id="wNextBtn" onclick="moveWrappedSlide(1)">Next →</button>
      </div>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>
    let cachedState = null;

    function saveLocal(data) {
      try {
        localStorage.setItem('sprint_board_data', JSON.stringify(data));
      } catch (e) {}
    }

    const TOUR_STEPS = [
      { id: 'streakBadge', title: 'Live Streak Counter 🔥', text: 'Every day you finish at least 1 task, your streak increments and syncs straight to your Desktop Buddy!' },
      { id: 'shieldBtn', title: '1 Rest Day Shield 🛡️', text: 'Exam or sick day? Use this once to protect your streak guilt-free.' },
      { id: 'wrappedBtn', title: 'Locked Wrapped 🎁', text: 'Stays locked until your final sprint day, then unlocks a Spotify-style Wrapped story & PNG poster!' },
      { id: 'presetCard', title: '1-Click Student Packs ⚡', text: 'Don’t waste time typing. Load Placements, Exams, or Project tasks in one click.' },
      { id: 'dayGridCard', title: 'Clickable Day Log Grid', text: 'Click any box to inspect what tasks & notes you completed on that day.' },
      { id: 'linkedinCard', title: '2-Day LinkedIn Draft ✍️', text: 'Auto-writes your update from real completed tasks & notes. Just copy & post!' },
      { id: 'checklistCard', title: '10-Sec Daily Checklist', text: 'Tap to toggle done. Focus mins, deadlines, and daily notes are all optional.' },
    ];
    let tourIndex = 0;
    let activeHighlightEl = null;

    function startTour(force = false) {
      if (!force && localStorage.getItem('sprint_tour_seen') === '1') return;
      tourIndex = 0;
      document.getElementById('tourOverlay').style.display = 'block';
      renderTourStep();
    }

    function endTour() {
      document.getElementById('tourOverlay').style.display = 'none';
      if (activeHighlightEl) activeHighlightEl.classList.remove('tour-highlight');
      activeHighlightEl = null;
      localStorage.setItem('sprint_tour_seen', '1');
    }

    function nextTourStep() {
      if (tourIndex < TOUR_STEPS.length - 1) {
        tourIndex++;
        renderTourStep();
      } else {
        endTour();
      }
    }

    function renderTourStep() {
      const step = TOUR_STEPS[tourIndex];
      const target = document.getElementById(step.id);
      if (!target) { nextTourStep(); return; }

      if (activeHighlightEl) activeHighlightEl.classList.remove('tour-highlight');
      target.classList.add('tour-highlight');
      activeHighlightEl = target;

      target.scrollIntoView({ behavior: 'smooth', block: 'center' });

      setTimeout(() => {
        const rect = target.getBoundingClientRect();
        const bubble = document.getElementById('tourBubble');
        document.getElementById('tourTitle').innerText = step.title;
        document.getElementById('tourText').innerText = step.text;
        document.getElementById('tourStepCount').innerText = `${tourIndex + 1}/${TOUR_STEPS.length}`;
        document.getElementById('tourNextBtn').innerText = tourIndex === TOUR_STEPS.length - 1 ? 'Done!' : 'Next →';

        const vw = window.innerWidth;
        const vh = window.innerHeight;
        let bx = Math.min(vw - 290, Math.max(16, rect.left + rect.width / 2 - 135));
        let by = rect.bottom + 72;
        if (by + 160 > vh) by = Math.max(16, rect.top - 175);

        bubble.style.left = `${bx}px`;
        bubble.style.top = `${by}px`;

        const svg = document.getElementById('tourSvg');
        const sx = bx + 135;
        const sy = by < rect.top ? by + bubble.offsetHeight : by;
        const ex = rect.left + rect.width / 2;
        const ey = by < rect.top ? rect.top - 6 : rect.bottom + 6;
        const cx = (sx + ex) / 2 + (sx < ex ? -45 : 45);
        const cy = (sy + ey) / 2;

        const angle = Math.atan2(ey - cy, ex - cx);
        const hl = 12;
        const ax1 = ex - hl * Math.cos(angle - Math.PI / 6);
        const ay1 = ey - hl * Math.sin(angle - Math.PI / 6);
        const ax2 = ex - hl * Math.cos(angle + Math.PI / 6);
        const ay2 = ey - hl * Math.sin(angle + Math.PI / 6);

        svg.innerHTML = `
          <path class="doodle-path" d="M ${sx} ${sy} Q ${cx} ${cy} ${ex} ${ey}" />
          <path class="doodle-path" style="animation-delay:0.45s;" d="M ${ax1} ${ay1} L ${ex} ${ey} L ${ax2} ${ay2}" />
        `;
      }, 220);
    }

    function showToast(msg) {
      const t = document.getElementById('toast');
      t.innerText = msg;
      t.style.display = 'block';
      setTimeout(() => { t.style.display = 'none'; }, 2600);
    }

    function formatTime12(t) {
      if (!t) return '';
      const [h, m] = t.split(':').map(Number);
      const ampm = h >= 12 ? 'PM' : 'AM';
      return `⏰ ${h % 12 || 12}:${String(m).padStart(2, '0')} ${ampm}`;
    }

    function toIso(d) {
      const tzOffset = d.getTimezoneOffset() * 60000;
      return new Date(d - tzOffset).toISOString().split('T')[0];
    }

    async function fetchState(isInitial = false) {
      if (isInitial) {
        const saved = localStorage.getItem('sprint_board_data');
        if (saved) {
          try {
            await fetch('/api/sync', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: saved
            });
          } catch (e) {}
        }
      }
      const res = await fetch('/api/state');
      const data = await res.json();
      cachedState = data;
      saveLocal(data);

      const totalDays = parseInt(data.challenge_days || 15, 10);
      document.getElementById('sprintTitle').innerHTML = `${data.challenge_name.replace('Sprint', '<span>Sprint</span>')}`;
      document.getElementById('userSubtitle').innerText = `Built for ${data.user_name} • Synced with Desktop Buddy`;

      const dayWord = data.streak === 1 ? 'Day' : 'Days';
      document.getElementById('streakBadge').innerText = `🔥 ${data.streak} ${dayWord}`;
      document.getElementById('shieldBtn').innerText = `🛡️ Shield (${data.rest_shields_left})`;

      const todayIso = toIso(new Date());
      const todayHist = (data.history || {})[todayIso] || {};
      document.getElementById('todayMinsBadge').innerText = `⏱ ${todayHist.mins_total || 0}m`;
      if (document.activeElement.id !== 'dailyNoteInput') {
        document.getElementById('dailyNoteInput').value = todayHist.note || '';
      }

      const startDate = new Date(data.challenge_start_date + 'T00:00:00');
      const today = new Date(); today.setHours(0, 0, 0, 0);
      const dayNum = Math.min(totalDays, Math.max(1, Math.floor((today - startDate) / 86400000) + 1));
      const endDate = new Date(startDate); endDate.setDate(startDate.getDate() + totalDays - 1);

      document.getElementById('dayLabel').innerText = `Day ${dayNum} of ${totalDays}`;
      document.getElementById('dateRangeLabel').innerText = `${data.challenge_start_date} → ${toIso(endDate)}`;
      document.getElementById('progressBar').style.width = `${Math.round((dayNum / totalDays) * 100)}%`;

      const wBtn = document.getElementById('wrappedBtn');
      if (dayNum >= totalDays) {
        wBtn.className = 'btn btn-coral';
        wBtn.innerText = '🎁 Open Wrapped';
      } else {
        wBtn.className = 'btn btn-locked';
        wBtn.innerText = `🔒 Wrapped (${dayNum}/${totalDays})`;
      }

      const dotsEl = document.getElementById('dayDots');
      dotsEl.style.gridTemplateColumns = totalDays > 20 ? 'repeat(10, 1fr)' : 'repeat(5, 1fr)';
      dotsEl.innerHTML = '';
      for (let i = 0; i < totalDays; i++) {
        const d = new Date(startDate); d.setDate(startDate.getDate() + i);
        const iso = toIso(d);
        const dot = document.createElement('div');
        dot.className = 'dot';
        const hist = (data.history || {})[iso];
        if ((data.rest_days_used || []).includes(iso)) {
          dot.classList.add('rest');
          dot.innerText = '🛡️';
        } else if (hist && hist.done > 0) {
          dot.classList.add('done');
          dot.innerText = totalDays > 20 ? `${i + 1}` : `${i + 1} ✓`;
        } else {
          dot.innerText = totalDays > 20 ? `${i + 1}` : `D${i + 1}`;
        }
        if (i + 1 === dayNum) dot.classList.add('today');
        dot.onclick = () => showDayLog(iso, i + 1);
        dotsEl.appendChild(dot);
      }

      const lastPost = new Date(data.last_linkedin_post_date + 'T00:00:00');
      const diffDays = Math.floor((today - lastPost) / 86400000);
      const remaining = (data.linkedin_interval_days || 2) - diffDays;
      document.getElementById('linkedinStatus').innerText = remaining <= 0
        ? "Post due today! Draft generated from your logs:"
        : `Next post in ${remaining} day(s) (Last: ${data.last_linkedin_post_date})`;
      document.getElementById('linkedinDraft').innerText = data.linkedin_draft;

      const list = document.getElementById('taskList');
      list.innerHTML = '';
      data.tasks.forEach(t => {
        const row = document.createElement('div');
        row.className = 'task-row';
        const timePill = t.target_time ? `<span class="pill">${formatTime12(t.target_time)}</span>` : '';
        row.innerHTML = `
          <div class="task-left" onclick="toggleTask(${t.id})">
            <div class="check-box ${t.done ? 'checked' : ''}">${t.done ? '✓' : ''}</div>
            <span class="tag" data-cat="${t.category}">${t.category}</span>
            <span class="task-title ${t.done ? 'done-text' : ''}">${t.title}</span>
            <span class="pill pill-min">${t.mins || 30}m</span>
            ${timePill}
          </div>
          <button class="del-btn" onclick="deleteTask(${t.id})">✕</button>
        `;
        list.appendChild(row);
      });
    }

    async function applyPreset(key) {
      if (!confirm('Replace today’s checklist with this preset pack?')) return;
      const res = await fetch('/api/preset', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ preset: key })
      });
      if (res.ok) {
        showToast('✅ Preset pack loaded!');
        fetchState();
      }
    }

    function showDayLog(iso, dayNum) {
      const panel = document.getElementById('dayLogPanel');
      const hist = (cachedState.history || {})[iso];
      if (!hist || (hist.done === 0 && !hist.note)) {
        panel.innerHTML = `<strong>Day ${dayNum} (${iso}):</strong> No tasks logged yet.`;
      } else {
        const items = (hist.completed_tasks || []).map(x => `<li><b>${x.category}:</b> ${x.title} (${x.mins || 0}m)</li>`).join('');
        panel.innerHTML = `<strong>Day ${dayNum} (${iso}) — ${hist.done}/${hist.total} done (${hist.mins_total || 0}m)</strong>
          <ul style="margin:6px 0; padding-left:18px;">${items}</ul>
          ${hist.note ? `<div><b>Note:</b> ${hist.note}</div>` : ''}`;
      }
      panel.style.display = 'block';
    }

    async function toggleTask(id) {
      await fetch(`/api/tasks/${id}/toggle`, { method: 'POST' });
      fetchState();
    }

    async function addTask() {
      const category = document.getElementById('catInput').value;
      const title = document.getElementById('titleInput').value.trim();
      const mins = parseInt(document.getElementById('minsInput').value || '30', 10);
      const target_time = document.getElementById('timeInput').value;
      if (!title) return;
      await fetch('/api/tasks', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ category, title, mins, target_time })
      });
      document.getElementById('titleInput').value = '';
      document.getElementById('timeInput').value = '';
      fetchState();
    }

    async function deleteTask(id) {
      await fetch(`/api/tasks/${id}`, { method: 'DELETE' });
      fetchState();
    }

    async function saveDailyNote() {
      const note = document.getElementById('dailyNoteInput').value.trim();
      await fetch('/api/note', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ note })
      });
      showToast('✅ Daily note saved!');
      fetchState();
    }

    async function useRestShield() {
      const res = await fetch('/api/shield', { method: 'POST' });
      const data = await res.json();
      if (data.ok) {
        showToast('🛡️ Rest Day Shield activated! Streak protected.');
        fetchState();
      } else {
        showToast(data.error || 'No shields left!');
      }
    }

    function copyDraft() {
      navigator.clipboard.writeText(document.getElementById('linkedinDraft').innerText);
      showToast('📋 LinkedIn draft copied!');
    }

    async function markLinkedinPosted() {
      const btn = document.getElementById('liBtn');
      const res = await fetch('/api/linkedin', { method: 'POST' });
      if (res.ok) {
        btn.innerText = '✅ Saved!';
        btn.className = 'btn btn-mint';
        await fetchState();
        setTimeout(() => { btn.innerText = 'Mark Posted'; btn.className = 'btn btn-dark'; }, 1800);
      }
    }

    function openSettings() {
      document.getElementById('setName').value = cachedState.user_name;
      document.getElementById('setChallenge').value = cachedState.challenge_name;
      document.getElementById('setDays').value = String(cachedState.challenge_days || 15);
      document.getElementById('setStart').value = cachedState.challenge_start_date;
      document.getElementById('settingsModal').style.display = 'flex';
    }

    async function saveSettings() {
      await fetch('/api/settings', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_name: document.getElementById('setName').value.trim(),
          challenge_name: document.getElementById('setChallenge').value.trim(),
          challenge_days: parseInt(document.getElementById('setDays').value, 10),
          challenge_start_date: document.getElementById('setStart').value
        })
      });
      document.getElementById('settingsModal').style.display = 'none';
      showToast('✅ Sprint settings updated!');
      fetchState();
    }

    // High-Tech Wrapped Story Deck JS
    let wSlide = 0;

    function showWrappedSlide(idx) {
      wSlide = Math.max(0, Math.min(4, idx));
      document.querySelectorAll('.story-slide').forEach((el, i) => {
        el.classList.toggle('active', i === wSlide);
      });
      for (let i = 0; i < 5; i++) {
        document.getElementById(`sb${i}`).style.width = i <= wSlide ? '100%' : '0%';
      }
      document.getElementById('wNextBtn').innerText = wSlide === 4 ? 'Done' : 'Next →';
      if (wSlide === 4 && typeof confetti === 'function') {
        confetti({ particleCount: 90, spread: 70, origin: { y: 0.6 } });
      }
    }

    function moveWrappedSlide(dir) {
      if (dir === 1 && wSlide === 4) { closeWrapped(); return; }
      showWrappedSlide(wSlide + dir);
    }

    function closeWrapped() {
      document.getElementById('wrappedModal').style.display = 'none';
    }

    async function handleWrappedClick() {
      const res = await fetch('/api/wrapped');
      const w = await res.json();
      if (!w.unlocked) {
        showToast(`🔒 Unlocks on Day ${w.challenge_days}! ${w.days_left} day(s) left.`);
        return;
      }
      document.getElementById('wS1Badge').innerText = `${w.challenge_days}-DAY ${w.challenge_name.toUpperCase()} WRAPPED`;
      document.getElementById('wS1Meta').innerText = `${w.user_name} • ${w.start_date} → ${w.end_date}`;
      document.getElementById('wS2Hours').innerText = `${w.total_hours}h`;
      document.getElementById('wS2Tasks').innerText = `${w.total_tasks_done} tasks crushed`;
      document.getElementById('wS2Pct').innerText = `${w.consistency_pct}%`;
      document.getElementById('wS2Days').innerText = `${w.active_days}/${w.challenge_days} active days`;
      document.getElementById('wS3Top').innerText = w.top_category;

      document.getElementById('wS3Bars').innerHTML = (w.cat_breakdown || []).map(c => `
        <div class="cat-row">
          <div class="cat-meta"><span>${c.name}</span><span>${c.pct}% (${c.count})</span></div>
          <div class="cat-track"><div class="cat-fill" style="width:${c.pct}%"></div></div>
        </div>
      `).join('');

      document.getElementById('wS4Persona').innerText = w.persona;
      document.getElementById('wS4Desc').innerText = w.persona_desc;

      document.getElementById('wS5Tag').innerText = `${w.challenge_days}-DAY WRAPPED RECEIPT`;
      document.getElementById('wS5User').innerText = `${w.user_name}'s Sprint`;
      document.getElementById('wS5Dates').innerText = `${w.start_date} → ${w.end_date}`;
      document.getElementById('wS5Tasks').innerText = w.total_tasks_done;
      document.getElementById('wS5Hours').innerText = `${w.total_hours}h`;
      document.getElementById('wS5Pct').innerText = `${w.consistency_pct}%`;
      document.getElementById('wS5Top').innerText = w.top_category;
      document.getElementById('wS5Persona').innerText = w.persona;

      document.getElementById('wrappedModal').style.display = 'flex';
      showWrappedSlide(0);
    }

    function downloadWrappedPng() {
      html2canvas(document.getElementById('posterSlide'), { scale: 2 }).then(canvas => {
        const link = document.createElement('a');
        link.download = 'sprint-wrapped-poster.png';
        link.href = canvas.toDataURL('image/png');
        link.click();
      });
    }

    fetchState(true).then(() => setTimeout(() => startTour(false), 600));
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)


@app.route("/api/state", methods=["GET"])
def get_state():
    data = load_state()
    data["linkedin_draft"] = generate_linkedin_draft(data)
    return jsonify(data)


@app.route("/api/sync", methods=["POST"])
def sync_state():
    data = request.json
    if not data or "tasks" not in data:
        return jsonify({"ok": False}), 400
    today_str = date.today().isoformat()
    if data.get("current_day") != today_str:
        for t in data.get("tasks", []):
            t["done"] = False
        data["current_day"] = today_str
    save_state(data)
    return jsonify({"ok": True})


@app.route("/api/preset", methods=["POST"])
def apply_preset():
    data = load_state()
    key = request.json.get("preset")
    preset = PRESETS.get(key)
    if not preset:
        return jsonify({"ok": False, "error": "Invalid preset"}), 400
    data["tasks"] = [
        {
            "id": i + 1,
            "category": t["category"],
            "title": t["title"],
            "target_time": t["target_time"],
            "mins": t["mins"],
            "done": False,
        }
        for i, t in enumerate(preset["tasks"])
    ]
    record_today_history(data)
    save_state(data)
    return jsonify({"ok": True})


@app.route("/api/export", methods=["GET"])
def export_backup():
    data = load_state()
    return Response(
        json.dumps(data, indent=2),
        mimetype="application/json",
        headers={"Content-Disposition": "attachment;filename=my_sprint_backup.json"},
    )


@app.route("/api/settings", methods=["POST"])
def update_settings():
    data = load_state()
    payload = request.json
    if payload.get("user_name"):
        data["user_name"] = payload["user_name"]
    if payload.get("challenge_name"):
        data["challenge_name"] = payload["challenge_name"]
    if payload.get("challenge_days"):
        data["challenge_days"] = max(1, min(365, int(payload["challenge_days"])))
    if payload.get("challenge_start_date"):
        data["challenge_start_date"] = payload["challenge_start_date"]
    save_state(data)
    return jsonify({"ok": True})


@app.route("/api/note", methods=["POST"])
def save_note():
    data = load_state()
    record_today_history(data, note=request.json.get("note", ""))
    save_state(data)
    return jsonify({"ok": True})


@app.route("/api/shield", methods=["POST"])
def use_shield():
    data = load_state()
    today_str = date.today().isoformat()
    if today_str in data.get("rest_days_used", []):
        return jsonify({"ok": False, "error": "Shield already active today!"})
    if data.get("rest_shields_left", 0) <= 0:
        return jsonify({"ok": False, "error": "No Rest Day Shields left!"})

    data["rest_shields_left"] -= 1
    data.setdefault("rest_days_used", []).append(today_str)
    data["last_active_date"] = today_str
    save_state(data)
    return jsonify({"ok": True})


@app.route("/api/wrapped", methods=["GET"])
def get_wrapped():
    data = load_state()
    challenge_days = int(data.get("challenge_days", 15))
    start_d = date.fromisoformat(data["challenge_start_date"])
    end_d = start_d + timedelta(days=challenge_days - 1)
    days_passed = (date.today() - start_d).days + 1

    if days_passed < challenge_days:
        return jsonify({
            "unlocked": False,
            "challenge_days": challenge_days,
            "days_left": challenge_days - max(1, days_passed),
        })

    history = data.get("history", {})
    total_tasks = sum(h.get("done", 0) for h in history.values())
    total_mins = sum(h.get("mins_total", 0) for h in history.values())
    active_days = sum(1 for h in history.values() if h.get("done", 0) > 0)
    consistency_pct = round((active_days / max(1, challenge_days)) * 100)

    cat_counts = {}
    for h in history.values():
        for t in h.get("completed_tasks", []):
            c = t.get("category", "General")
            cat_counts[c] = cat_counts.get(c, 0) + 1

    sorted_cats = sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)
    top_category = sorted_cats[0][0] if sorted_cats else "General"
    cat_breakdown = [
        {"name": k, "count": v, "pct": round((v / max(1, total_tasks)) * 100)}
        for k, v in sorted_cats[:4]
    ]

    if top_category == "Project":
        persona, persona_desc = "THE BUILDER 🛠️", "You turned ideas into shipped features."
    elif top_category == "DSA":
        persona, persona_desc = "THE ALGO GRINDER ⚡", "Problem after problem. Pure focus."
    elif consistency_pct >= 80:
        persona, persona_desc = "CONSISTENCY MACHINE 🔥", "You showed up even on the hard days."
    else:
        persona, persona_desc = "THE COMEBACK KID 🚀", "Progress over perfection. Always moving."

    return jsonify({
        "unlocked": True,
        "challenge_days": challenge_days,
        "challenge_name": data.get("challenge_name", "Sprint Board"),
        "user_name": data.get("user_name", "Builder"),
        "start_date": start_d.isoformat(),
        "end_date": end_d.isoformat(),
        "total_tasks_done": total_tasks,
        "total_hours": round(total_mins / 60, 1),
        "active_days": active_days,
        "consistency_pct": consistency_pct,
        "streak": int(data.get("streak", 0)),
        "top_category": top_category,
        "cat_breakdown": cat_breakdown,
        "persona": persona,
        "persona_desc": persona_desc,
    })


@app.route("/api/tasks", methods=["POST"])
def create_task():
    data = load_state()
    payload = request.json
    new_id = max([t["id"] for t in data["tasks"]], default=0) + 1
    data["tasks"].append({
        "id": new_id,
        "category": payload.get("category", "General"),
        "title": payload["title"],
        "mins": int(payload.get("mins", 30)),
        "target_time": payload.get("target_time", ""),
        "done": False,
    })
    record_today_history(data)
    save_state(data)
    return jsonify({"ok": True})


@app.route("/api/tasks/<int:task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    data = load_state()
    for t in data["tasks"]:
        if t["id"] == task_id:
            t["done"] = not t["done"]
            break

    today_str = date.today().isoformat()
    any_done = any(t["done"] for t in data["tasks"])
    last_active = data.get("last_active_date")

    if any_done and last_active != today_str:
        if last_active and (date.today() - date.fromisoformat(last_active)).days == 1:
            data["streak"] += 1
        else:
            data["streak"] = 1
        data["last_active_date"] = today_str

    record_today_history(data)
    save_state(data)
    return jsonify({"ok": True})


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def remove_task(task_id):
    data = load_state()
    data["tasks"] = [t for t in data["tasks"] if t["id"] != task_id]
    record_today_history(data)
    save_state(data)
    return jsonify({"ok": True})


@app.route("/api/linkedin", methods=["POST"])
def update_linkedin():
    data = load_state()
    data["last_linkedin_post_date"] = date.today().isoformat()
    save_state(data)
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(port=5050, debug=False)