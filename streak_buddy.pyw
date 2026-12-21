import os
import json
import ctypes
import webbrowser
import urllib.request
import tkinter as tk
from datetime import datetime, date
from PIL import Image, ImageTk, ImageSequence

try:
    import pygame
    pygame.mixer.init()
    AUDIO_OK = True
except Exception:
    AUDIO_OK = False

try:
    import pygetwindow as gw
except ImportError:
    gw = None

STATE_FILE = "streak_data.json"
ASSETS_DIR = "assets"
DASHBOARD_URL = "https://sprint-board-efwn.onrender.com"
API_URL = f"{DASHBOARD_URL}/api/state"
DISTRACTION_APPS = ("youtube", "instagram", "netflix", "reels", "shorts")

# Matching Sprint Board Neo-Brutalist Palette
BG_CREAM = "#FAF6F0"
INK = "#18181B"
MINT = "#2DD4BF"
AMBER = "#FBBF24"
CORAL = "#FF5A5F"
WHITE = "#FFFFFF"


class StreakBuddyWidget:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.configure(bg=INK)

        # Position on bottom-right corner
        w, h = 232, 286
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = sw - w - 26
        y = sh - h - 68
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        # Offset hard shadow wrapper
        self.card = tk.Frame(
            self.root,
            bg=BG_CREAM,
            highlightbackground=INK,
            highlightthickness=3,
        )
        self.card.place(x=0, y=0, width=w - 6, height=h - 6)

        # Top pill bar (Streak + Done/Total)
        self.top_bar = tk.Frame(self.card, bg=BG_CREAM)
        self.top_bar.pack(fill="x", padx=10, pady=(10, 6))

        self.streak_pill = tk.Label(
            self.top_bar,
            text="🔥 0 Days",
            bg=MINT,
            fg=INK,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=3,
            highlightbackground=INK,
            highlightthickness=2,
        )
        self.streak_pill.pack(side="left")

        self.count_pill = tk.Label(
            self.top_bar,
            text="0/0",
            bg=WHITE,
            fg=INK,
            font=("Segoe UI", 10, "bold"),
            padx=8,
            pady=3,
            highlightbackground=INK,
            highlightthickness=2,
        )
        self.count_pill.pack(side="right")

        # GIF frame with thick ink border
        self.gif_border = tk.Frame(
            self.card,
            bg=WHITE,
            highlightbackground=INK,
            highlightthickness=2,
        )
        self.gif_border.pack(padx=10, pady=2)

        self.gif_label = tk.Label(self.gif_border, bg=WHITE, cursor="hand2")
        self.gif_label.pack(padx=2, pady=2)

        # Status message bar
        self.msg_label = tk.Label(
            self.card,
            text="Syncing with Render...",
            bg=BG_CREAM,
            fg=INK,
            font=("Segoe UI", 9, "bold"),
            wraplength=200,
            justify="center",
        )
        self.msg_label.pack(padx=8, pady=(6, 4))

        # Subtle hint
        self.hint_label = tk.Label(
            self.card,
            text="Double-click: Open Board • Right-click: Menu",
            bg=BG_CREAM,
            fg="#64748B",
            font=("Segoe UI", 7),
        )
        self.hint_label.pack(side="bottom", pady=(0, 6))

        # State tracking
        self.current_mood = None
        self.frames = []
        self.frame_idx = 0
        self.last_alert_key = None

        # Interactions: drag, double-click open, right-click menu
        self._drag_x = 0
        self._drag_y = 0
        for widget in (self.card, self.gif_label, self.msg_label, self.streak_pill, self.top_bar):
            widget.bind("<Button-1>", self.start_drag)
            widget.bind("<B1-Motion>", self.do_drag)
            widget.bind("<Double-Button-1>", lambda e: webbrowser.open(DASHBOARD_URL))
            widget.bind("<Button-3>", self.show_menu)

        self.menu = tk.Menu(self.root, tearoff=0)
        self.menu.add_command(label="Open Sprint Board (Render)", command=lambda: webbrowser.open(DASHBOARD_URL))
        self.menu.add_command(label="Open Local Board (5050)", command=lambda: webbrowser.open("http://127.0.0.1:5050"))
        self.menu.add_separator()
        self.menu.add_command(label="Close Widget", command=self.root.destroy)

        self.pin_to_desktop()
        self.load_gif("happy")
        self.animate()
        self.sync_from_source()
        self.root.mainloop()

    def pin_to_desktop(self):
        try:
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            HWND_BOTTOM = 1
            SWP_NOSIZE = 0x0001
            SWP_NOMOVE = 0x0002
            SWP_NOACTIVATE = 0x0010
            ctypes.windll.user32.SetWindowPos(hwnd, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        except Exception:
            pass

    def start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def do_drag(self, event):
        x = self.root.winfo_x() + (event.x - self._drag_x)
        y = self.root.winfo_y() + (event.y - self._drag_y)
        self.root.geometry(f"+{x}+{y}")

    def show_menu(self, event):
        self.menu.tk_popup(event.x_root, event.y_root)

    def load_gif(self, mood):
        if mood == self.current_mood and self.frames:
            return
        self.current_mood = mood
        self.frames = []
        path = os.path.join(ASSETS_DIR, f"{mood}.gif")
        if not os.path.exists(path):
            return
        try:
            im = Image.open(path)
            for frame in ImageSequence.Iterator(im):
                fr = frame.convert("RGBA").resize((158, 158), Image.Resampling.LANCZOS)
                self.frames.append(ImageTk.PhotoImage(fr))
            self.frame_idx = 0
        except Exception:
            pass

    def play_audio(self, mood):
        if not AUDIO_OK:
            return
        path = os.path.join(ASSETS_DIR, f"{mood}.mp3")
        if os.path.exists(path):
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.play()
            except Exception:
                pass

    def animate(self):
        if self.frames:
            self.gif_label.configure(image=self.frames[self.frame_idx])
            self.frame_idx = (self.frame_idx + 1) % len(self.frames)
        self.root.after(90, self.animate)

    def sync_from_source(self):
        data = None
        # 1. Try live Render API first
        try:
            with urllib.request.urlopen(API_URL, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            # 2. Fallback to local streak_data.json if offline or Render is sleeping
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                self.msg_label.configure(text="Check internet / Render link!")
                self.root.after(4000, self.sync_from_source)
                return

        streak = int(data.get("streak", 0))
        day_word = "Day" if streak == 1 else "Days"
        self.streak_pill.configure(text=f"🔥 {streak} {day_word}")

        tasks = data.get("tasks", [])
        done_count = sum(1 for t in tasks if t.get("done"))
        total_count = len(tasks)
        self.count_pill.configure(text=f"{done_count}/{total_count}")

        now_hm = datetime.now().strftime("%H:%M")
        overdue_task = None
        for t in tasks:
            if not t.get("done") and t.get("target_time") and now_hm >= t["target_time"]:
                overdue_task = t
                break

        # Active Window Focus Guard
        active_title = ""
        if gw:
            try:
                win = gw.getActiveWindow()
                active_title = (win.title or "").lower() if win else ""
            except Exception:
                pass
        is_distracted = any(d in active_title for d in DISTRACTION_APPS)

        last_active = data.get("last_active_date")
        skipped_days = 0
        if last_active:
            try:
                skipped_days = (date.today() - date.fromisoformat(last_active)).days
            except Exception:
                pass

        # Mood + matching accent color
        if total_count > 0 and done_count == total_count:
            new_mood = "happy"
            line = f"Mass pa! All {total_count} tasks mudichitta"
            self.streak_pill.configure(bg=MINT)
            alert_key = "all_done"
        elif overdue_task and is_distracted:
            new_mood = "lazy"
            line = f"Dei! {overdue_task['category']} pending... Close distracting tab!"
            self.streak_pill.configure(bg=CORAL)
            alert_key = f"distract_{overdue_task['id']}"
        elif overdue_task:
            new_mood = "lazy"
            line = f"Time up! {overdue_task['category']} innum mudikkala"
            self.streak_pill.configure(bg=AMBER)
            alert_key = f"overdue_{overdue_task['id']}"
        elif skipped_days >= 2:
            new_mood = "dead"
            line = f"{skipped_days} days skip aagiruchu... Va comeback podalam!"
            self.streak_pill.configure(bg=CORAL)
            alert_key = f"dead_{skipped_days}"
        else:
            new_mood = "happy"
            line = "Keep going! One task at a time."
            self.streak_pill.configure(bg=MINT)
            alert_key = "normal"

        self.load_gif(new_mood)
        self.msg_label.configure(text=line)

        if alert_key != self.last_alert_key and alert_key not in ("normal",):
            self.play_audio(new_mood)
        self.last_alert_key = alert_key

        self.root.after(4000, self.sync_from_source)


if __name__ == "__main__":
    StreakBuddyWidget()