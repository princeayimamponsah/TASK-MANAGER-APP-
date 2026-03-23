"""
Task Manager - HCI Term Project
CSM 357 Human-Computer Interaction
KNUST, Department of Computer Science

HCI Principles Demonstrated:
1. Visibility of System Status   - Status bar shows real-time feedback for every action
2. Error Prevention              - Empty input blocked; delete requires selection
3. User Control and Freedom      - Undo last delete; clear all with confirmation
4. Recognition Rather than Recall - Icon labels, tooltips, and color-coded buttons
5. Consistency and Standards     - Uniform fonts, spacing, color scheme in both modes
6. Minimalist Design             - Clean layout with only essential elements
7. Clear Feedback                - Animated status messages for add/delete/undo actions
"""

import tkinter as tk
from tkinter import messagebox
import time


# ─────────────────────────── THEME DEFINITIONS ──────────────────────────────

LIGHT = {
    "bg":           "#F5F4F0",
    "surface":      "#FFFFFF",
    "border":       "#DDD9D0",
    "primary":      "#2D6A4F",      # deep green
    "primary_text": "#FFFFFF",
    "danger":       "#C1392B",
    "danger_text":  "#FFFFFF",
    "accent":       "#E9C46A",      # warm gold
    "text":         "#1A1A1A",
    "subtext":      "#6B6B6B",
    "item_bg":      "#FAFAF8",
    "item_hover":   "#EDF7F2",
    "item_sel":     "#D4EDE3",
    "status_ok":    "#1B7A4F",
    "status_err":   "#C1392B",
    "status_info":  "#2C6EA0",
    "toggle_bg":    "#CCCCCC",
    "toggle_knob":  "#FFFFFF",
}

DARK = {
    "bg":           "#161B22",
    "surface":      "#21262D",
    "border":       "#30363D",
    "primary":      "#3FB68B",
    "primary_text": "#0D1117",
    "danger":       "#E05252",
    "danger_text":  "#FFFFFF",
    "accent":       "#E9C46A",
    "text":         "#E6EDF3",
    "subtext":      "#8B949E",
    "item_bg":      "#1C2128",
    "item_hover":   "#2D3B2D",
    "item_sel":     "#1F3A2F",
    "status_ok":    "#3FB68B",
    "status_err":   "#E05252",
    "status_info":  "#58A6FF",
    "toggle_bg":    "#3FB68B",
    "toggle_knob":  "#FFFFFF",
}


# ─────────────────────────── MAIN APPLICATION ───────────────────────────────

class TaskManagerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("TaskFlow — HCI Project")
        self.root.geometry("560x680")
        self.root.resizable(False, False)
        self.root.configure(bg=LIGHT["bg"])

        # ── State ──
        self.tasks: list[str] = []
        self.deleted_task: str | None = None   # for undo
        self.deleted_index: int | None = None
        self.is_dark = False
        self.theme = LIGHT
        self._status_job = None                # after() ID for status clear

        # ── Build UI ──
        self._build_ui()
        self._apply_theme()
        self._add_sample_tasks()

    # ────────────────────────── UI CONSTRUCTION ─────────────────────────────

    def _build_ui(self):
        # ── Header bar ──
        self.header = tk.Frame(self.root, height=60)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)

        self.lbl_title = tk.Label(
            self.header, text="✅  TaskFlow",
            font=("Georgia", 18, "bold"), pady=12
        )
        self.lbl_title.pack(side="left", padx=20)

        # Dark-mode toggle (canvas button)
        self.toggle_frame = tk.Frame(self.header)
        self.toggle_frame.pack(side="right", padx=20)
        self.lbl_toggle = tk.Label(
            self.toggle_frame, text="🌙 Dark Mode",
            font=("Segoe UI", 9), cursor="hand2"
        )
        self.lbl_toggle.pack(side="left", padx=(0, 8))
        self.toggle_canvas = tk.Canvas(
            self.toggle_frame, width=44, height=22,
            bd=0, highlightthickness=0, cursor="hand2"
        )
        self.toggle_canvas.pack(side="left")
        self.toggle_canvas.bind("<Button-1>", lambda e: self._toggle_dark())
        self.lbl_toggle.bind("<Button-1>",   lambda e: self._toggle_dark())

        # ── Divider ──
        self.divider_top = tk.Frame(self.root, height=1)
        self.divider_top.pack(fill="x")

        # ── Input area ──
        self.input_frame = tk.Frame(self.root)
        self.input_frame.pack(fill="x", padx=20, pady=(16, 0))

        self.lbl_input = tk.Label(
            self.input_frame, text="New Task",
            font=("Segoe UI", 9, "bold"), anchor="w"
        )
        self.lbl_input.pack(anchor="w", pady=(0, 4))

        self.row_input = tk.Frame(self.input_frame)
        self.row_input.pack(fill="x")

        # HCI: clear placeholder text guides user (recognition not recall)
        self.task_var = tk.StringVar()
        self.entry = tk.Entry(
            self.row_input, textvariable=self.task_var,
            font=("Segoe UI", 11), bd=0,
            relief="flat", insertwidth=2
        )
        self.entry.pack(side="left", fill="x", expand=True,
                        ipady=8, ipadx=10)
        self.entry.bind("<Return>", lambda e: self._add_task())
        self.entry.bind("<FocusIn>",  self._on_entry_focus)
        self.entry.bind("<FocusOut>", self._on_entry_blur)

        # HCI: labeled button — "Add Task" is explicit (recognition)
        self.btn_add = tk.Button(
            self.row_input, text="＋  Add Task",
            font=("Segoe UI", 10, "bold"),
            relief="flat", bd=0, padx=16, pady=8,
            cursor="hand2", command=self._add_task
        )
        self.btn_add.pack(side="left", padx=(8, 0))

        # Character counter (visibility of system status)
        self.lbl_charcount = tk.Label(
            self.input_frame, text="0 / 80",
            font=("Segoe UI", 8), anchor="e"
        )
        self.lbl_charcount.pack(anchor="e", pady=(2, 0))
        self.task_var.trace_add("write", self._update_char_count)

        # ── Task list label + count ──
        self.list_header = tk.Frame(self.root)
        self.list_header.pack(fill="x", padx=20, pady=(14, 4))

        self.lbl_list = tk.Label(
            self.list_header, text="My Tasks",
            font=("Segoe UI", 9, "bold"), anchor="w"
        )
        self.lbl_list.pack(side="left")

        self.lbl_count = tk.Label(
            self.list_header, text="0 tasks",
            font=("Segoe UI", 9), anchor="e"
        )
        self.lbl_count.pack(side="right")

        # ── Listbox with scrollbar ──
        self.list_frame = tk.Frame(self.root)
        self.list_frame.pack(fill="both", expand=True, padx=20)

        self.scrollbar = tk.Scrollbar(self.list_frame, orient="vertical")
        self.scrollbar.pack(side="right", fill="y")

        self.listbox = tk.Listbox(
            self.list_frame,
            font=("Segoe UI", 11),
            relief="flat", bd=0,
            selectmode="single",
            activestyle="none",
            highlightthickness=0,
            yscrollcommand=self.scrollbar.set,
            cursor="hand2"
        )
        self.listbox.pack(side="left", fill="both", expand=True)
        self.scrollbar.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        self.listbox.bind("<Double-Button-1>", self._mark_done)

        # Empty-state label (visibility)
        self.lbl_empty = tk.Label(
            self.list_frame,
            text="No tasks yet.\nType above and press Add Task ✦",
            font=("Segoe UI", 10), justify="center"
        )

        # ── Action buttons row ──
        self.btn_frame = tk.Frame(self.root)
        self.btn_frame.pack(fill="x", padx=20, pady=12)

        self.btn_delete = tk.Button(
            self.btn_frame, text="🗑  Delete Selected",
            font=("Segoe UI", 10, "bold"),
            relief="flat", bd=0, padx=14, pady=8,
            cursor="hand2", command=self._delete_task,
            state="disabled"
        )
        self.btn_delete.pack(side="left")

        self.btn_undo = tk.Button(
            self.btn_frame, text="↩  Undo",
            font=("Segoe UI", 10),
            relief="flat", bd=0, padx=14, pady=8,
            cursor="hand2", command=self._undo_delete,
            state="disabled"
        )
        self.btn_undo.pack(side="left", padx=(8, 0))

        self.btn_clear = tk.Button(
            self.btn_frame, text="✕  Clear All",
            font=("Segoe UI", 10),
            relief="flat", bd=0, padx=14, pady=8,
            cursor="hand2", command=self._clear_all
        )
        self.btn_clear.pack(side="right")

        # ── Status bar (visibility of system status) ──
        self.divider_bot = tk.Frame(self.root, height=1)
        self.divider_bot.pack(fill="x")

        self.status_frame = tk.Frame(self.root, height=32)
        self.status_frame.pack(fill="x")
        self.status_frame.pack_propagate(False)

        self.lbl_status = tk.Label(
            self.status_frame,
            text="Ready — add your first task",
            font=("Segoe UI", 9), anchor="w"
        )
        self.lbl_status.pack(side="left", padx=16)

        self.lbl_hint = tk.Label(
            self.status_frame,
            text="Double-click to mark done",
            font=("Segoe UI", 8), anchor="e"
        )
        self.lbl_hint.pack(side="right", padx=16)

    # ─────────────────────────── THEME SYSTEM ───────────────────────────────

    def _apply_theme(self):
        t = self.theme
        self.root.configure(bg=t["bg"])

        # Header
        self.header.configure(bg=t["surface"])
        self.lbl_title.configure(bg=t["surface"], fg=t["text"])
        self.toggle_frame.configure(bg=t["surface"])
        self.lbl_toggle.configure(bg=t["surface"], fg=t["subtext"])
        self.toggle_canvas.configure(bg=t["surface"])
        self._draw_toggle()

        # Dividers
        self.divider_top.configure(bg=t["border"])
        self.divider_bot.configure(bg=t["border"])

        # Input area
        self.input_frame.configure(bg=t["bg"])
        self.lbl_input.configure(bg=t["bg"], fg=t["subtext"])
        self.row_input.configure(bg=t["bg"])
        self.entry.configure(
            bg=t["surface"], fg=t["text"],
            insertbackground=t["text"],
            highlightbackground=t["border"],
            highlightcolor=t["primary"],
            highlightthickness=1,
            selectbackground=t["primary"],
            selectforeground=t["primary_text"]
        )
        self.lbl_charcount.configure(bg=t["bg"], fg=t["subtext"])
        self.btn_add.configure(bg=t["primary"], fg=t["primary_text"],
                               activebackground=t["primary"],
                               activeforeground=t["primary_text"])

        # List section
        self.list_header.configure(bg=t["bg"])
        self.lbl_list.configure(bg=t["bg"], fg=t["subtext"])
        self.lbl_count.configure(bg=t["bg"], fg=t["subtext"])
        self.list_frame.configure(bg=t["surface"],
                                  highlightbackground=t["border"],
                                  highlightthickness=1)
        self.listbox.configure(
            bg=t["item_bg"], fg=t["text"],
            selectbackground=t["item_sel"],
            selectforeground=t["text"]
        )
        self.scrollbar.configure(bg=t["bg"], troughcolor=t["surface"])
        self.lbl_empty.configure(bg=t["item_bg"], fg=t["subtext"])

        # Buttons
        self.btn_frame.configure(bg=t["bg"])
        self.btn_delete.configure(bg=t["danger"], fg=t["danger_text"],
                                  activebackground=t["danger"],
                                  activeforeground=t["danger_text"],
                                  disabledforeground="#999999")
        self.btn_undo.configure(bg=t["surface"], fg=t["text"],
                                activebackground=t["surface"],
                                activeforeground=t["text"],
                                disabledforeground=t["border"])
        self.btn_clear.configure(bg=t["surface"], fg=t["subtext"],
                                 activebackground=t["surface"],
                                 activeforeground=t["text"])

        # Status bar
        self.status_frame.configure(bg=t["surface"])
        self.lbl_status.configure(bg=t["surface"])
        self.lbl_hint.configure(bg=t["surface"], fg=t["subtext"])

    def _draw_toggle(self):
        t = self.theme
        c = self.toggle_canvas
        c.delete("all")
        # Track
        c.create_rounded_rect = lambda *a, **k: None   # placeholder
        c.create_oval(0, 2, 44, 20, fill=t["toggle_bg"], outline="")
        # Knob position: right=dark, left=light
        x = 26 if self.is_dark else 4
        c.create_oval(x, 3, x + 16, 19, fill=t["toggle_knob"], outline="")

    def _toggle_dark(self):
        self.is_dark = not self.is_dark
        self.theme = DARK if self.is_dark else LIGHT
        self.lbl_toggle.config(text="☀️ Light Mode" if self.is_dark else "🌙 Dark Mode")
        self._apply_theme()
        mode = "Dark" if self.is_dark else "Light"
        self._set_status(f"{mode} mode enabled", "info")

    # ──────────────────────────── TASK LOGIC ────────────────────────────────

    def _add_task(self):
        text = self.task_var.get().strip()
        # HCI: Error Prevention — block empty input
        if not text:
            self._set_status("⚠  Please enter a task before adding.", "error")
            self.entry.focus()
            return
        if len(text) > 80:
            self._set_status("⚠  Task must be 80 characters or fewer.", "error")
            return
        # Prevent exact duplicates
        if text in self.tasks:
            self._set_status("⚠  This task already exists.", "error")
            return

        self.tasks.append(text)
        self.listbox.insert(tk.END, f"  {text}")
        self.task_var.set("")
        self._refresh_ui()
        self._set_status(f'✓  Added: "{text}"', "ok")
        self.entry.focus()

    def _delete_task(self):
        sel = self.listbox.curselection()
        if not sel:
            self._set_status("⚠  Select a task to delete.", "error")
            return
        idx = sel[0]
        self.deleted_task  = self.tasks[idx]
        self.deleted_index = idx
        self.tasks.pop(idx)
        self.listbox.delete(idx)
        self.btn_undo.config(state="normal")
        self._refresh_ui()
        self._set_status(f'🗑  Deleted: "{self.deleted_task}"  (Undo available)', "info")

    def _undo_delete(self):
        if self.deleted_task is None:
            return
        idx  = min(self.deleted_index, len(self.tasks))
        self.tasks.insert(idx, self.deleted_task)
        self.listbox.insert(idx, f"  {self.deleted_task}")
        self._set_status(f'↩  Restored: "{self.deleted_task}"', "ok")
        self.deleted_task  = None
        self.deleted_index = None
        self.btn_undo.config(state="disabled")
        self._refresh_ui()

    def _clear_all(self):
        if not self.tasks:
            self._set_status("ℹ  Nothing to clear.", "info")
            return
        # HCI: User Control — confirm destructive action
        if messagebox.askyesno(
            "Clear All Tasks",
            f"Are you sure you want to delete all {len(self.tasks)} task(s)?\n"
            "This cannot be undone.",
            icon="warning"
        ):
            self.tasks.clear()
            self.listbox.delete(0, tk.END)
            self.deleted_task  = None
            self.deleted_index = None
            self.btn_undo.config(state="disabled")
            self._refresh_ui()
            self._set_status("✓  All tasks cleared.", "ok")

    def _mark_done(self, event=None):
        """Double-click marks a task with a ✔ prefix (done state)."""
        sel = self.listbox.curselection()
        if not sel:
            return
        idx  = sel[0]
        task = self.tasks[idx]
        if task.startswith("✔ "):
            new_task = task[2:]
            label    = f"  {new_task}"
            msg      = f'Unmarked: "{new_task}"'
        else:
            new_task = f"✔ {task}"
            label    = f"  {new_task}"
            msg      = f'Marked done: "{task}"'
        self.tasks[idx] = new_task
        self.listbox.delete(idx)
        self.listbox.insert(idx, label)
        self.listbox.selection_set(idx)
        self._set_status(f"✓  {msg}", "ok")

    # ─────────────────────────── UI HELPERS ─────────────────────────────────

    def _refresh_ui(self):
        count = len(self.tasks)
        self.lbl_count.config(text=f"{count} task{'s' if count != 1 else ''}")
        # Show/hide empty-state message
        if count == 0:
            self.listbox.place_forget()
            self.scrollbar.pack_forget()
            self.lbl_empty.place(relx=0.5, rely=0.5, anchor="center")
            self.lbl_empty.lift()
        else:
            self.lbl_empty.place_forget()
            if not self.scrollbar.winfo_ismapped():
                self.scrollbar.pack(side="right", fill="y")
                self.listbox.pack(side="left", fill="both", expand=True)
        # Disable Delete if nothing selected
        if not self.listbox.curselection():
            self.btn_delete.config(state="disabled")

    def _on_select(self, event=None):
        if self.listbox.curselection():
            self.btn_delete.config(state="normal")
        else:
            self.btn_delete.config(state="disabled")

    def _update_char_count(self, *_):
        n = len(self.task_var.get())
        color = self.theme["status_err"] if n > 80 else self.theme["subtext"]
        self.lbl_charcount.config(text=f"{n} / 80", fg=color)

    def _set_status(self, msg: str, kind: str = "info"):
        """Show a timed status message with colour coding."""
        if self._status_job:
            self.root.after_cancel(self._status_job)
        color_map = {
            "ok":    self.theme["status_ok"],
            "error": self.theme["status_err"],
            "info":  self.theme["status_info"],
        }
        self.lbl_status.config(text=msg, fg=color_map.get(kind, self.theme["text"]))
        self._status_job = self.root.after(
            4000, lambda: self.lbl_status.config(
                text="Ready", fg=self.theme["subtext"]
            )
        )

    def _on_entry_focus(self, event=None):
        self.entry.config(highlightthickness=2)

    def _on_entry_blur(self, event=None):
        self.entry.config(highlightthickness=1)

    def _add_sample_tasks(self):
        samples = ["Review HCI lecture notes", "Submit term project"]
        for s in samples:
            self.tasks.append(s)
            self.listbox.insert(tk.END, f"  {s}")
        self._refresh_ui()
        self._set_status("ℹ  Sample tasks loaded. Start adding your own!", "info")


# ────────────────────────────── ENTRY POINT ─────────────────────────────────

if __name__ == "__main__":
    root = tk.Tk()
    app  = TaskManagerApp(root)
    root.mainloop()
