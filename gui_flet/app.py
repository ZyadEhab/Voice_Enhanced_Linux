"""
Voice-Enhanced Linux: Balanced Midnight Indigo & Cyan UI (Flet 1.1+ & VM optimized)
Full bilingual (English LTR / Arabic RTL) interface with header History modal
and Floating Mini-Mode capsule.
"""
from __future__ import annotations

import math
import os
import random
from pathlib import Path
import queue
import threading
import time
from typing import Callable, Dict, List, Optional, Tuple

import flet as ft

try:
    import psutil
except ImportError:
    psutil = None

from gui.events import (
    CONFIRM_TIMEOUT_SECONDS,
    EXECUTION_STATUSES,
    TERMINAL_EXECUTION,
    Confirm,
    Emit,
    Event,
)
from gui.standins import StandInPipeline
from stt.wake_word import WakeWordListener
from tts import speaker

# Balanced Midnight Indigo & Cyan Palette (Lively yet eye-resting)
BG_TOP = "#0D1426"
BG_MID = "#131C33"
BG_BOT = "#11172E"

HEADER_BG = "#151F38"
CARD_BG = "#18233E"
SIDEBAR_BG = "#141D35"
ROW_BG = "#1F2C4C"
BADGE_CYAN_BG = "#172E4D"
BADGE_INDIGO_BG = "#21254D"

BORDER_SUBTLE = "#283657"
BORDER_ACCENT = "#3B5998"

ACCENT_CYAN = "#38BDF8"
ACCENT_INDIGO = "#818CF8"
ACCENT_BLUE = "#3B82F6"

SUCCESS_FG = "#34D399"
SUCCESS_BG = "#13312E"
DANGER_FG = "#F87171"
DANGER_BG = "#331B24"
WARN_FG = "#FBBF24"
WARN_BG = "#332918"

TEXT_MAIN = "#F8FAFC"
TEXT_MUTED = "#9AA7BD"

MINI_WIDTH = 320
MINI_HEIGHT = 72
GTK_PAD = 52

PIPELINE_STEPS = [
    ("1. Audio", ft.Icons.MIC_NONE_ROUNDED),
    ("2. Whisper STT", ft.Icons.SUBTITLES_ROUNDED),
    ("3. NLP Intent", ft.Icons.PSYCHOLOGY_ROUNDED),
    ("4. Safety Gate", ft.Icons.SHIELD_ROUNDED),
    ("5. OS Exec", ft.Icons.TERMINAL_ROUNDED),
]

PIPELINE_STEPS_AR = [
    "١. التقاط الصوت",
    "٢. تحويل النص",
    "٣. فهم الأمر",
    "٤. بوابة الأمان",
    "٥. تنفيذ النظام",
]

QUICK_COMMANDS = {
    "en": [
        ("Open calculator", ft.Icons.CALCULATE_ROUNDED),
        ("Create file demo", ft.Icons.NOTE_ADD_ROUNDED),
        ("List files", ft.Icons.FOLDER_OPEN_ROUNDED),
        ("Close calculator", ft.Icons.CLOSE_ROUNDED),
    ],
    "ar": [
        ("افتح الآلة الحاسبة", ft.Icons.CALCULATE_ROUNDED),
        ("أنشئ ملف جديد", ft.Icons.NOTE_ADD_ROUNDED),
        ("اعرض الملفات", ft.Icons.FOLDER_OPEN_ROUNDED),
        ("اغلق الآلة الحاسبة", ft.Icons.CLOSE_ROUNDED),
    ],
}

COMMAND_GUIDE_ITEMS = [
    ("OPEN_APPLICATION", "Open Application", "فتح تطبيق", "Open calculator", "افتح الآلة الحاسبة", False, ft.Icons.LAUNCH_ROUNDED),
    ("CLOSE_APPLICATION", "Close Application", "إغلاق تطبيق", "Close calculator", "اغلق الآلة الحاسبة", True, ft.Icons.CLOSE_ROUNDED),
    ("LIST_FILES", "List Workspace Files", "عرض الملفات", "List files", "اعرض الملفات", False, ft.Icons.FOLDER_OPEN_ROUNDED),
    ("CREATE_FILE", "Create File", "إنشاء ملف", "Create file demo", "أنشئ ملف جديد", False, ft.Icons.NOTE_ADD_ROUNDED),
    ("CREATE_FOLDER", "Create Folder", "إنشاء مجلد", "Create folder notes", "أنشئ مجلد notes", False, ft.Icons.CREATE_NEW_FOLDER_ROUNDED),
    ("RENAME_FILE", "Rename File", "إعادة تسمية ملف", "Rename demo to test", "غير اسم demo إلى test", False, ft.Icons.DRIVE_FILE_RENAME_OUTLINE_ROUNDED),
    ("DELETE_FILE", "Delete File", "حذف ملف", "Delete file demo", "احذف ملف demo", True, ft.Icons.DELETE_OUTLINE_ROUNDED),
    ("SHOW_SYSTEM_USAGE", "CPU & RAM Usage", "استخدام المعالج والرام", "Show CPU / RAM usage", "اعرض استخدام المعالج أو الرام", False, ft.Icons.MONITOR_HEART_ROUNDED),
    ("SHOW_PROCESSES", "Running Processes", "العمليات الجارية", "Show running processes", "اعرض العمليات الجارية", False, ft.Icons.MEMORY_ROUNDED),
]

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "page_title": "Voice-Enhanced Linux",
        "app_title": "Voice-Enhanced Linux",
        "os_badge": "UBUNTU",
        "app_subtitle": "Bilingual Voice Command & Execution Control Center",
        "voice_reply": "Voice Reply",
        "history_btn": "History",
        "help_tip": "Supported Commands Guide (?)",
        "help_modal_title": "SUPPORTED COMMANDS GUIDE (9)",
        "help_subtitle": "Speak or type any of these commands in English or Arabic.",
        "help_safe": "Safe",
        "help_confirm": "Confirm",
        "help_try_tip": "Try this command",
        "mini_mode_tip": "Floating Mini-Mode",
        "wake_on_tip": "Wake Word Active (Hey Linux / يا لينكس)",
        "wake_off_tip": "Wake Word Paused (Click to enable)",
        "mini_expand_tip": "Return to Full Window",
        "mini_hint": "Tap mic to speak",
        "recognized_cmd": "RECOGNIZED COMMAND",
        "cmd_placeholder": "Tap the microphone and speak a command...",
        "listening_prompt": "Listening... Speak now",
        "processing_prompt": "Processing speech & understanding...",
        "quick_commands": "QUICK COMMANDS:",
        "cmd_input_hint": "Type a command as backup and press Enter...",
        "cmd_send_btn": "Run",
        "intent_title": "INTENT & VALIDATION",
        "waiting_input": "Waiting for input",
        "analyzing": "Analyzing...",
        "validated_safe": "Validated & Safe",
        "blocked_gate": "Blocked by Security Gate",
        "confirm_required_sub": "User Confirmation Required",
        "exec_title": "EXECUTION STATUS",
        "idle": "Idle",
        "waiting": "Waiting",
        "no_active_op": "No active operation",
        "result_title": "RESULT OUTPUT",
        "result_placeholder": "System output will appear here.",
        "history_modal_title": "SESSION HISTORY",
        "clear": "Clear",
        "col_time": "TIME",
        "col_command": "COMMAND",
        "col_intent": "INTENT",
        "col_status": "STATUS",
        "history_empty": "No commands executed yet in this session.",
        "telemetry_title": "LIVE UBUNTU TELEMETRY",
        "cpu_load": "CPU Load ({cores} vCPU)",
        "ram_label": "Memory (RAM)",
        "workspace_title": "SAFE WORKSPACE",
        "ws_items": "{n} items",
        "ws_empty": "Workspace is empty.\nTry 'Create file demo'.",
        "folder_meta": "Folder",
        "footer_sandbox": "Sandbox Root: {ws}",
        "footer_engines": "ASR Engine: {model}  •  TTS: {tts}",
        "tts_ready": "espeak-ng ready",
        "tts_missing": "espeak-ng missing",
        "confirm_title": "Confirmation Required",
        "confirm_yes": "Confirm",
        "confirm_no": "Cancel",
        "auto_cancel": "Auto-cancel in {sec}s",
        "state_ready": "Ready",
        "state_listening": "Listening...",
        "state_processing": "Processing...",
        "state_speaking": "Speaking...",
        "state_error": "Error",
        "st_awaiting_confirmation": "Awaiting Confirmation",
        "st_running": "Running...",
        "st_completed": "Completed",
        "st_rejected": "Rejected",
        "st_failed": "Failed",
        "st_cancelled": "Cancelled",
    },
    "ar": {
        "page_title": "مساعد لينكس الصوتي",
        "app_title": "مساعد لينكس الصوتي",
        "os_badge": "أوبونتو",
        "app_subtitle": "مركز التحكم والتنفيذ بالأوامر الصوتية ثنائي اللغة",
        "voice_reply": "الرد الصوتي",
        "history_btn": "السجل",
        "help_tip": "دليل الأوامر المدعومة (؟)",
        "help_modal_title": "دليل الأوامر المدعومة (٩ أوامر)",
        "help_subtitle": "تحدث أو اكتب أياً من هذه الأوامر بالعربي أو الإنجليزي.",
        "help_safe": "آمن",
        "help_confirm": "تأكيد",
        "help_try_tip": "جرّب هذا الأمر",
        "mini_mode_tip": "الشريط العائم",
        "wake_on_tip": "كلمة التشغيل مفعّلة (يا لينكس / Hey Linux)",
        "wake_off_tip": "كلمة التشغيل متوقفة (اضغط للتفعيل)",
        "mini_expand_tip": "العودة للوضع الكامل",
        "mini_hint": "اضغط المايك وتحدث",
        "recognized_cmd": "الأمر الصوتي المسموع",
        "cmd_placeholder": "اضغط على الميكروفون وتحدث بالأمر...",
        "listening_prompt": "جاري الاستماع... تحدث الآن",
        "processing_prompt": "جاري معالجة الصوت وفهم الأمر...",
        "quick_commands": "أوامر سريعة:",
        "cmd_input_hint": "اكتب الأمر هنا كبديل للمايك واضغط Enter...",
        "cmd_send_btn": "تنفيذ",
        "intent_title": "فهم الأمر وبوابة الأمان",
        "waiting_input": "في انتظار الأمر...",
        "analyzing": "جاري التحليل...",
        "validated_safe": "تم التحقق وآمن للتنفيذ",
        "blocked_gate": "تم الحظر بواسطة بوابة الأمان",
        "confirm_required_sub": "يتطلب تأكيد المستخدم",
        "exec_title": "حالة التنفيذ",
        "idle": "خامل",
        "waiting": "في الانتظار...",
        "no_active_op": "لا توجد عملية نشطة",
        "result_title": "نتيجة التنفيذ",
        "result_placeholder": "ستظهر مخرجات النظام هنا.",
        "history_modal_title": "سجل أوامر الجلسة",
        "clear": "مسح الكل",
        "col_time": "الوقت",
        "col_command": "الأمر",
        "col_intent": "نوع الأمر",
        "col_status": "الحالة",
        "history_empty": "لم يتم تنفيذ أي أوامر في هذه الجلسة بعد.",
        "telemetry_title": "مراقبة موارد أوبونتو",
        "cpu_load": "حمل المعالج ({cores} نواة)",
        "ram_label": "الذاكرة العشوائية (RAM)",
        "workspace_title": "مساحة العمل الآمنة",
        "ws_items": "{n} عناصر",
        "ws_empty": "مساحة العمل فارغة.\nجرّب 'أنشئ ملف جديد'.",
        "folder_meta": "مجلد",
        "footer_sandbox": "مسار العمل الآمن: {ws}",
        "footer_engines": "محرك الصوت: {model}  •  النطق: {tts}",
        "tts_ready": "espeak-ng جاهز",
        "tts_missing": "espeak-ng غير متاح",
        "confirm_title": "تأكيد العملية مطلوب",
        "confirm_yes": "نعم، نفّذ",
        "confirm_no": "إلغاء",
        "auto_cancel": "إلغاء تلقائي خلال {sec} ثانية",
        "state_ready": "جاهز",
        "state_listening": "جاري الاستماع...",
        "state_processing": "جاري المعالجة...",
        "state_speaking": "جاري التحدث...",
        "state_error": "خطأ",
        "st_awaiting_confirmation": "في انتظار التأكيد",
        "st_running": "جاري التنفيذ...",
        "st_completed": "مكتمل",
        "st_rejected": "مرفوض",
        "st_failed": "فشل",
        "st_cancelled": "تم الإلغاء",
    },
}

STATE_THEMES = {
    "ready": {
        "fg": SUCCESS_FG,
        "pill_bg": SUCCESS_BG,
        "border": "#23534A",
        "mic_grad": ["#2563EB", "#4F46E5"],
        "halo_inner": "#2E3B82F6",
        "halo_outer": "#176366F1",
    },
    "listening": {
        "fg": DANGER_FG,
        "pill_bg": DANGER_BG,
        "border": "#6B2B38",
        "mic_grad": ["#DC2626", "#E11D48"],
        "halo_inner": "#38EF4444",
        "halo_outer": "#1CEF4444",
    },
    "processing": {
        "fg": WARN_FG,
        "pill_bg": WARN_BG,
        "border": "#6B5224",
        "mic_grad": ["#D97706", "#EA580C"],
        "halo_inner": "#38F59E0B",
        "halo_outer": "#1CF59E0B",
    },
    "speaking": {
        "fg": ACCENT_CYAN,
        "pill_bg": BADGE_CYAN_BG,
        "border": "#2B5B8A",
        "mic_grad": ["#0284C7", "#3B82F6"],
        "halo_inner": "#3838BDF8",
        "halo_outer": "#1C818CF8",
    },
    "error": {
        "fg": DANGER_FG,
        "pill_bg": DANGER_BG,
        "border": "#6B2B38",
        "mic_grad": ["#DC2626", "#B91C1C"],
        "halo_inner": "#38EF4444",
        "halo_outer": "#1CEF4444",
    },
}

STATUS_COLORS = {
    "awaiting_confirmation": (WARN_FG, WARN_BG),
    "running": (ACCENT_CYAN, BADGE_CYAN_BG),
    "completed": (SUCCESS_FG, SUCCESS_BG),
    "rejected": (DANGER_FG, DANGER_BG),
    "failed": (DANGER_FG, DANGER_BG),
    "cancelled": (TEXT_MUTED, ROW_BG),
}


def _read_system_metrics(prev_cpu: Optional[Tuple[int, int]]) -> Tuple[float, float, str, Optional[Tuple[int, int]]]:
    if psutil is not None:
        cpu_pct = float(psutil.cpu_percent(interval=None))
        vm = psutil.virtual_memory()
        used_gb = (vm.total - vm.available) / (1024 ** 3)
        total_gb = vm.total / (1024 ** 3)
        return cpu_pct, float(vm.percent), f"{used_gb:.1f} / {total_gb:.1f} GB", prev_cpu

    cpu_pct = 0.0
    next_cpu = prev_cpu
    try:
        with open("/proc/stat", "r", encoding="utf-8") as f:
            parts = [int(x) for x in f.readline().split()[1:8]]
        idle = parts[3] + parts[4]
        total = sum(parts)
        if prev_cpu is not None:
            d_total = total - prev_cpu[0]
            d_idle = idle - prev_cpu[1]
            if d_total > 0:
                cpu_pct = max(0.0, min(100.0, 100.0 * (1.0 - d_idle / d_total)))
        next_cpu = (total, idle)
    except Exception:
        pass

    ram_pct = 0.0
    ram_str = "- / - GB"
    try:
        info = {}
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                k, v = line.split(":", 1)
                info[k.strip()] = int(v.strip().split()[0])
        total_kb = info.get("MemTotal", 1)
        avail_kb = info.get("MemAvailable", info.get("MemFree", 0))
        used_kb = max(0, total_kb - avail_kb)
        ram_pct = 100.0 * used_kb / total_kb
        ram_str = f"{used_kb / (1024 ** 2):.1f} / {total_kb / (1024 ** 2):.1f} GB"
    except Exception:
        pass

    return cpu_pct, ram_pct, ram_str, next_cpu


def _metric_color(pct: float, default_color: str) -> str:
    if pct >= 85.0:
        return DANGER_FG
    if pct >= 72.0:
        return WARN_FG
    return default_color


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 ** 2:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 ** 2):.1f} MB"


def _icon_badge(icon_name, is_indigo: bool = False) -> ft.Container:
    fg = ACCENT_INDIGO if is_indigo else ACCENT_CYAN
    bg = BADGE_INDIGO_BG if is_indigo else BADGE_CYAN_BG
    bd = "#373D75" if is_indigo else "#264B78"
    return ft.Container(
        content=ft.Icon(icon_name, size=14, color=fg),
        width=27,
        height=27,
        border_radius=8,
        bgcolor=bg,
        border=ft.Border.all(1, bd),
        alignment=ft.Alignment.CENTER,
    )


class ModernVoiceApp:
    def __init__(
        self,
        page: ft.Page,
        pipeline: Optional[Callable[[Emit, str, Confirm], None]] = None,
        text_pipeline: Optional[Callable[[Emit, str, str, Confirm], None]] = None,
        speak_fn: Callable[[str, str], bool] = speaker.speak,
        workspace: str = "~/VoiceLinuxWorkspace",
        model_name: str = "faster-whisper (small)",
    ):
        self.page = page
        self.pipeline = pipeline or StandInPipeline()
        self.text_pipeline = text_pipeline
        self._speak = speak_fn
        self.workspace = workspace
        self.model_name = model_name
        self._cores = os.cpu_count() or 1

        self._tts_queue: "queue.Queue[object]" = queue.Queue()
        self._ui_lock = threading.Lock()
        self._busy = False
        self._closing = False
        self._voice_on = True
        self._wake_enabled = True
        self._wake_listener: Optional[WakeWordListener] = None
        self._lang = "en"
        self._current = {"command": "", "intent": ""}
        self._prev_cpu: Optional[Tuple[int, int]] = None

        self._ui_state = "ready"
        self._intent_sub_key = "waiting_input"
        self._exec_state_key = "idle"
        self._exec_has_custom_sub = False
        self._has_result = False
        self._history_entries: List[Dict[str, str]] = []

        # Floating Mini-Mode state
        self._is_mini_mode = False
        self._saved_win_size: Tuple[float, float] = (1160, 820)

        self._eq_bars: List[ft.Container] = []
        self._step_boxes: List[ft.Container] = []
        self._step_icons: List[ft.Icon] = []
        self._step_labels: List[ft.Text] = []
        self._step_arrows: List[ft.Icon] = []

        self._configure_page()
        self._build_ui()
        self._apply_language()
        self._reset_stepper()
        self._set_state("ready")
        self._update_metrics_once()
        self._refresh_workspace_files()
        self.page.update()

        threading.Thread(target=self._tts_loop, daemon=True).start()
        threading.Thread(target=self._metrics_loop, daemon=True).start()
        threading.Thread(target=self._visualizer_loop, daemon=True).start()
        self._wake_listener = WakeWordListener(
            on_wake=self._on_wake_detected,
            is_paused=lambda: self._closing or self._busy or self._ui_state == "speaking" or not self._wake_enabled,
            get_language=lambda: self._lang,
        )
        self._wake_listener.start()
        if os.environ.get("VEL_START_MINI") == "1":
            threading.Thread(target=self._auto_enter_mini_mode, daemon=True).start()

    def _t(self, key: str, **kwargs) -> str:
        table = TRANSLATIONS.get(self._lang, TRANSLATIONS["en"])
        text = table.get(key, TRANSLATIONS["en"].get(key, key))
        return text.format(**kwargs) if kwargs else text

    def _status_label(self, status: str) -> str:
        key = f"st_{status}"
        if key in TRANSLATIONS.get(self._lang, {}):
            return self._t(key)
        return EXECUTION_STATUSES.get(status, status)

    def _refresh(self) -> None:
        async def _flush():
            self.page.update()

        try:
            self.page.run_task(_flush)
        except Exception:
            self.page.update()

    def _set_win(self, **props) -> None:
        win = getattr(self.page, "window", None)
        for key, val in props.items():
            try:
                if win is not None and hasattr(win, key):
                    setattr(win, key, val)
                elif hasattr(self.page, f"window_{key}"):
                    setattr(self.page, f"window_{key}", val)
            except Exception:
                pass

    def _get_win(self, key: str, default: float) -> float:
        win = getattr(self.page, "window", None)
        if win is not None and hasattr(win, key):
            val = getattr(win, key)
            if val:
                return float(val)
        val = getattr(self.page, f"window_{key}", None)
        return float(val) if val else float(default)

    def _configure_page(self) -> None:
        self.page.title = self._t("page_title")
        self.page.theme_mode = ft.ThemeMode.DARK
        self.page.bgcolor = BG_TOP
        self.page.padding = 0
        self.page.window.width = 1160
        self.page.window.height = 820
        # Keep min bounds low so Ubuntu GTK allows shrinking to the exact capsule height
        self.page.window.min_width = MINI_WIDTH
        self.page.window.min_height = 40
        self.page.on_disconnect = lambda _: self.close()

    def _card(
        self,
        content: ft.Control,
        padding: int = 13,
        radius: int = 14,
        border_color: str = BORDER_SUBTLE,
        expand: bool = False,
        width: Optional[float] = None,
        height: Optional[float] = None,
        bg: str = CARD_BG,
    ) -> ft.Container:
        return ft.Container(
            content=content,
            bgcolor=bg,
            border=ft.Border.all(1, border_color),
            border_radius=radius,
            padding=padding,
            expand=expand,
            width=width,
            height=height,
        )

    def _build_stepper(self) -> ft.Container:
        row_items: List[ft.Control] = []
        for idx, (label, icon_name) in enumerate(PIPELINE_STEPS):
            ic = ft.Icon(icon_name, size=14, color=TEXT_MUTED)
            tx = ft.Text(label, size=11, weight=ft.FontWeight.W_600, color=TEXT_MUTED)
            box = ft.Container(
                content=ft.Row([ic, tx], spacing=6, alignment=ft.MainAxisAlignment.CENTER, tight=True),
                bgcolor=SIDEBAR_BG,
                border=ft.Border.all(1, BORDER_SUBTLE),
                border_radius=9,
                padding=ft.Padding.symmetric(horizontal=8, vertical=6),
                expand=True,
            )
            self._step_boxes.append(box)
            self._step_icons.append(ic)
            self._step_labels.append(tx)
            row_items.append(box)

            if idx < len(PIPELINE_STEPS) - 1:
                arr = ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, size=15, color="#475569")
                self._step_arrows.append(arr)
                row_items.append(arr)

        self.stepper_row = ft.Row(row_items, spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        return ft.Container(
            content=self.stepper_row,
            bgcolor=CARD_BG,
            border=ft.Border.all(1, BORDER_SUBTLE),
            border_radius=12,
            padding=7,
        )

    def _set_step_style(self, idx: int, status: str) -> None:
        styles = {
            "idle": (SIDEBAR_BG, BORDER_SUBTLE, TEXT_MUTED, TEXT_MUTED),
            "active": (BADGE_CYAN_BG, ACCENT_CYAN, ACCENT_CYAN, TEXT_MAIN),
            "done": (BADGE_INDIGO_BG, "#4F46E5", ACCENT_INDIGO, TEXT_MAIN),
            "warn": (WARN_BG, "#6B5224", WARN_FG, WARN_FG),
            "fail": (DANGER_BG, "#6B2B38", DANGER_FG, DANGER_FG),
        }
        bg, border, ic_col, tx_col = styles.get(status, styles["idle"])
        box = self._step_boxes[idx]
        box.bgcolor = bg
        box.border = ft.Border.all(1, border)
        self._step_icons[idx].color = ic_col
        self._step_labels[idx].color = tx_col
        if idx > 0 and idx - 1 < len(self._step_arrows):
            self._step_arrows[idx - 1].color = ic_col if status != "idle" else "#475569"

    def _reset_stepper(self) -> None:
        for i in range(len(PIPELINE_STEPS)):
            self._set_step_style(i, "idle")
        for arr in self._step_arrows:
            arr.color = "#475569"

    def _build_mini_view(self) -> ft.Container:
        self.mini_mic_icon = ft.Icon(ft.Icons.MIC_ROUNDED, color=TEXT_MAIN, size=22)
        self.mini_mic_btn = ft.Container(
            content=self.mini_mic_icon,
            width=46,
            height=46,
            border_radius=23,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#2563EB", "#4F46E5"],
            ),
            border=ft.Border.all(1.5, "#93C5FD"),
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._on_listen_click,
        )

        self.mini_status_text = ft.Text(
            "Ready",
            size=12,
            weight=ft.FontWeight.BOLD,
            color=SUCCESS_FG,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.mini_cmd_text = ft.Text(
            "Tap mic to speak",
            size=11,
            color=TEXT_MUTED,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.mini_text_col = ft.Column(
            [self.mini_status_text, self.mini_cmd_text],
            spacing=1,
            alignment=ft.MainAxisAlignment.CENTER,
            expand=True,
        )

        self.mini_lang_label = ft.Text("EN", size=10, weight=ft.FontWeight.BOLD, color=ACCENT_CYAN)
        self.mini_lang_btn = ft.Container(
            content=self.mini_lang_label,
            padding=ft.Padding.symmetric(horizontal=8, vertical=5),
            border_radius=8,
            bgcolor=BADGE_CYAN_BG,
            border=ft.Border.all(1, "#264B78"),
            ink=True,
            on_click=self._toggle_lang_quick,
        )

        self.mini_wake_icon = ft.Icon(ft.Icons.HEARING_ROUNDED, size=15, color=SUCCESS_FG)
        self.mini_wake_btn = ft.Container(
            content=self.mini_wake_icon,
            width=30,
            height=30,
            border_radius=9,
            bgcolor=SUCCESS_BG,
            border=ft.Border.all(1, "#23534A"),
            alignment=ft.Alignment.CENTER,
            tooltip=self._t("wake_on_tip"),
            ink=True,
            on_click=self._toggle_wake_word,
        )

        self.mini_expand_btn = ft.Container(
            content=ft.Icon(ft.Icons.OPEN_IN_FULL_ROUNDED, size=16, color=TEXT_MAIN),
            width=32,
            height=32,
            border_radius=9,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_ACCENT),
            alignment=ft.Alignment.CENTER,
            tooltip=self._t("mini_expand_tip"),
            ink=True,
            on_click=lambda _: self._toggle_mini_mode(False),
        )

        drag_grip = ft.Icon(ft.Icons.DRAG_INDICATOR_ROUNDED, size=16, color="#64748B")

        self.mini_row = ft.Row(
            [
                drag_grip,
                self.mini_mic_btn,
                self.mini_text_col,
                self.mini_wake_btn,
                self.mini_lang_btn,
                self.mini_expand_btn,
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        self.mini_confirm_prompt = ft.Text(
            "",
            size=11,
            weight=ft.FontWeight.W_600,
            color=TEXT_MAIN,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.mini_confirm_timer = ft.Text(
            "",
            size=10,
            weight=ft.FontWeight.BOLD,
            color=WARN_FG,
            max_lines=1,
        )
        self.mini_confirm_col = ft.Column(
            [self.mini_confirm_prompt, self.mini_confirm_timer],
            spacing=1,
            alignment=ft.MainAxisAlignment.CENTER,
            expand=True,
        )
        self.mini_confirm_yes_btn = ft.Container(
            content=ft.Icon(ft.Icons.CHECK_ROUNDED, size=18, color=TEXT_MAIN),
            width=34,
            height=34,
            border_radius=17,
            bgcolor="#DC2626",
            border=ft.Border.all(1, DANGER_FG),
            alignment=ft.Alignment.CENTER,
            tooltip=self._t("confirm_yes"),
            ink=True,
        )
        self.mini_confirm_no_btn = ft.Container(
            content=ft.Icon(ft.Icons.CLOSE_ROUNDED, size=18, color=TEXT_MAIN),
            width=34,
            height=34,
            border_radius=17,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_ACCENT),
            alignment=ft.Alignment.CENTER,
            tooltip=self._t("confirm_no"),
            ink=True,
        )
        self.mini_confirm_row = ft.Row(
            [
                ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, size=18, color=WARN_FG),
                self.mini_confirm_col,
                self.mini_confirm_no_btn,
                self.mini_confirm_yes_btn,
            ],
            spacing=7,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            visible=False,
        )

        self.mini_capsule = ft.Container(
            content=ft.Column(
                [self.mini_row, self.mini_confirm_row],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=0,
            ),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#151F38", "#1F2247"],
            ),
            border=ft.Border.all(1.5, BORDER_ACCENT),
            border_radius=16,
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
            expand=True,
        )

        return ft.Container(
            content=ft.WindowDragArea(content=self.mini_capsule, expand=True),
            padding=0,
            bgcolor=ft.Colors.TRANSPARENT,
            expand=True,
            visible=False,
        )

    def _build_ui(self) -> None:
        # --------------------------------------------------------- Top Header
        self.state_dot = ft.Container(width=9, height=9, border_radius=5, bgcolor=SUCCESS_FG)
        self.state_text = ft.Text("Ready", size=12, weight=ft.FontWeight.W_600, color=SUCCESS_FG)
        self.state_pill_row = ft.Row([self.state_dot, self.state_text], spacing=7, tight=True)
        self.state_pill = ft.Container(
            content=self.state_pill_row,
            padding=ft.Padding.symmetric(horizontal=13, vertical=6),
            border_radius=20,
            bgcolor=SUCCESS_BG,
            border=ft.Border.all(1, "#23534A"),
        )

        self.lang_switch = ft.SegmentedButton(
            selected=["en"],
            allow_multiple_selection=False,
            segments=[
                ft.Segment(value="en", label=ft.Text("EN")),
                ft.Segment(value="ar", label=ft.Text("عربي")),
            ],
            on_change=self._on_lang_change,
        )

        self.voice_switch = ft.Switch(
            label="Voice Reply",
            value=True,
            active_color=ACCENT_CYAN,
            on_change=self._on_voice_toggle,
        )

        # Header History Button with live count badge
        self.history_btn_label = ft.Text("History", size=12, weight=ft.FontWeight.W_600, color=TEXT_MAIN)
        self.history_count_text = ft.Text("0", size=10, weight=ft.FontWeight.BOLD, color=ACCENT_CYAN)
        self.history_count_badge = ft.Container(
            content=self.history_count_text,
            padding=ft.Padding.symmetric(horizontal=6, vertical=1),
            border_radius=10,
            bgcolor=BADGE_CYAN_BG,
            border=ft.Border.all(1, "#264B78"),
        )
        self.history_btn_row = ft.Row(
            [
                ft.Icon(ft.Icons.HISTORY_ROUNDED, size=15, color=ACCENT_INDIGO),
                self.history_btn_label,
                self.history_count_badge,
            ],
            spacing=6,
            tight=True,
        )
        self.history_header_btn = ft.Container(
            content=self.history_btn_row,
            padding=ft.Padding.symmetric(horizontal=11, vertical=6),
            border_radius=20,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_ACCENT),
            ink=True,
            on_click=self._open_history,
        )

        # Header Floating Mini-Mode Button
        self.mini_mode_header_btn = ft.Container(
            content=ft.Icon(ft.Icons.PICTURE_IN_PICTURE_ALT_ROUNDED, size=16, color=ACCENT_CYAN),
            width=34,
            height=32,
            border_radius=16,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_ACCENT),
            alignment=ft.Alignment.CENTER,
            tooltip=self._t("mini_mode_tip"),
            ink=True,
            on_click=lambda _: self._toggle_mini_mode(True),
        )

        # Header Commands Guide (?) Button
        self.help_header_btn = ft.Container(
            content=ft.Icon(ft.Icons.HELP_OUTLINE_ROUNDED, size=17, color=ACCENT_INDIGO),
            width=34,
            height=32,
            border_radius=16,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_ACCENT),
            alignment=ft.Alignment.CENTER,
            tooltip=self._t("help_tip"),
            ink=True,
            on_click=self._open_help,
        )

        # Header Wake Word Toggle Button
        self.wake_header_icon = ft.Icon(ft.Icons.HEARING_ROUNDED, size=16, color=SUCCESS_FG)
        self.wake_header_btn = ft.Container(
            content=self.wake_header_icon,
            width=34,
            height=32,
            border_radius=16,
            bgcolor=SUCCESS_BG,
            border=ft.Border.all(1, "#23534A"),
            alignment=ft.Alignment.CENTER,
            tooltip=self._t("wake_on_tip"),
            ink=True,
            on_click=self._toggle_wake_word,
        )

        self.app_title_text = ft.Text("Voice-Enhanced Linux", size=17, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)
        self.os_badge_text = ft.Text("UBUNTU", size=9, weight=ft.FontWeight.BOLD, color=ACCENT_INDIGO)
        self.app_subtitle_text = ft.Text("Bilingual Voice Command & Execution Control Center", size=11, color=TEXT_MUTED)

        self.header_title_row = ft.Row(
            [
                self.app_title_text,
                ft.Container(
                    content=self.os_badge_text,
                    padding=ft.Padding.symmetric(horizontal=7, vertical=2),
                    border_radius=5,
                    bgcolor=BADGE_INDIGO_BG,
                    border=ft.Border.all(1, "#373D75"),
                ),
            ],
            spacing=8,
        )
        self.header_title_col = ft.Column(
            [self.header_title_row, self.app_subtitle_text],
            spacing=1,
        )
        self.header_brand_row = ft.Row(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.GRAPHIC_EQ_ROUNDED, color=TEXT_MAIN, size=21),
                    width=38,
                    height=38,
                    border_radius=10,
                    gradient=ft.LinearGradient(
                        begin=ft.Alignment.TOP_LEFT,
                        end=ft.Alignment.BOTTOM_RIGHT,
                        colors=["#2563EB", "#6366F1"],
                    ),
                    border=ft.Border.all(1, "#60A5FA"),
                    alignment=ft.Alignment.CENTER,
                ),
                self.header_title_col,
            ],
            spacing=12,
        )
        self.header_controls_row = ft.Row(
            [
                self.lang_switch,
                self.voice_switch,
                self.history_header_btn,
                self.help_header_btn,
                self.wake_header_btn,
                self.mini_mode_header_btn,
                self.state_pill,
            ],
            spacing=10,
        )
        self.header_main_row = ft.Row(
            [self.header_brand_row, self.header_controls_row],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        header_bar = ft.Container(
            content=self.header_main_row,
            bgcolor=HEADER_BG,
            border=ft.Border.all(1, BORDER_SUBTLE),
            border_radius=14,
            padding=ft.Padding.symmetric(horizontal=16, vertical=8),
        )

        # --------------------------------------------------------- Left Column
        stepper_bar = self._build_stepper()

        self.mic_icon = ft.Icon(ft.Icons.MIC_ROUNDED, color=TEXT_MAIN, size=30)
        self.mic_btn = ft.Container(
            content=self.mic_icon,
            width=62,
            height=62,
            border_radius=31,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#2563EB", "#4F46E5"],
            ),
            border=ft.Border.all(1.5, "#93C5FD"),
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._on_listen_click,
        )
        self.mic_halo_inner = ft.Container(
            content=self.mic_btn,
            width=76,
            height=76,
            border_radius=38,
            bgcolor="#2E3B82F6",
            alignment=ft.Alignment.CENTER,
        )
        self.mic_halo_outer = ft.Container(
            content=self.mic_halo_inner,
            width=90,
            height=90,
            border_radius=45,
            bgcolor="#176366F1",
            alignment=ft.Alignment.CENTER,
        )

        self.recognized_cmd_label = ft.Text("RECOGNIZED COMMAND", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)
        self.command_text = ft.Text(
            "Tap the microphone and speak a command...",
            size=20,
            weight=ft.FontWeight.W_600,
            color=TEXT_MUTED,
        )
        self.detected_lang_badge = ft.Container(
            content=ft.Text("ENGLISH", size=10, weight=ft.FontWeight.BOLD, color=ACCENT_CYAN),
            padding=ft.Padding.symmetric(horizontal=8, vertical=2),
            border_radius=6,
            bgcolor=BADGE_CYAN_BG,
            border=ft.Border.all(1, "#264B78"),
            visible=False,
        )

        self.chips_label = ft.Text("QUICK COMMANDS:", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)
        self.chips_row = ft.Row(spacing=7, wrap=True)

        self.hero_cmd_header = ft.Row(
            [self.recognized_cmd_label, self.detected_lang_badge],
            spacing=8,
        )
        self.hero_cmd_col = ft.Column(
            [self.hero_cmd_header, self.command_text],
            spacing=5,
            expand=True,
        )
        idle_heights = [10, 16, 24, 14, 28, 20, 12, 26, 18, 30, 15, 22, 12, 25, 16, 10]
        bar_palette = [ACCENT_CYAN, "#60A5FA", ACCENT_INDIGO, "#A78BFA"]
        for i, h in enumerate(idle_heights):
            bar = ft.Container(
                width=4,
                height=h,
                border_radius=3,
                bgcolor=bar_palette[i % len(bar_palette)],
            )
            self._eq_bars.append(bar)

        self.visualizer_box = ft.Container(
            content=ft.Row(
                self._eq_bars,
                spacing=4,
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            height=48,
            padding=ft.Padding.symmetric(horizontal=12, vertical=6),
            border_radius=12,
            bgcolor="#121B33",
            border=ft.Border.all(1, BORDER_SUBTLE),
        )

        self.hero_main_row = ft.Row(
            [self.mic_halo_outer, self.hero_cmd_col, self.visualizer_box],
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self.chips_container_row = ft.Row(
            [self.chips_label, self.chips_row],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        # Backup Text Command Bar (for noisy rooms / mic fallback)
        self.text_cmd_input = ft.TextField(
            hint_text="Type a command as backup and press Enter...",
            text_size=13,
            color=TEXT_MAIN,
            hint_style=ft.TextStyle(color=TEXT_MUTED, size=12),
            bgcolor="#111A30",
            border_color=BORDER_SUBTLE,
            focused_border_color=ACCENT_CYAN,
            border_radius=10,
            content_padding=ft.Padding.symmetric(horizontal=12, vertical=6),
            height=38,
            expand=True,
            on_submit=self._on_text_submit,
        )
        self.text_cmd_send_label = ft.Text("Run", size=12, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)
        self.text_cmd_send_row = ft.Row(
            [
                ft.Icon(ft.Icons.SEND_ROUNDED, size=14, color=TEXT_MAIN),
                self.text_cmd_send_label,
            ],
            spacing=6,
            tight=True,
        )
        self.text_cmd_send_btn = ft.Container(
            content=self.text_cmd_send_row,
            height=38,
            padding=ft.Padding.symmetric(horizontal=14, vertical=6),
            border_radius=10,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#2563EB", "#4F46E5"],
            ),
            border=ft.Border.all(1, "#60A5FA"),
            alignment=ft.Alignment.CENTER,
            ink=True,
            on_click=self._on_text_submit,
        )
        self.text_cmd_row = ft.Row(
            [self.text_cmd_input, self.text_cmd_send_btn],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        self.hero_card = ft.Container(
            content=ft.Column(
                [
                    self.hero_main_row,
                    ft.Divider(height=1, color=BORDER_SUBTLE),
                    self.text_cmd_row,
                    self.chips_container_row,
                ],
                spacing=10,
            ),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#182747", "#1F2247"],
            ),
            border=ft.Border.all(1, BORDER_ACCENT),
            border_radius=15,
            padding=14,
        )

        # Intent & Execution Cards
        self.intent_title_text = ft.Text("INTENT & VALIDATION", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)
        self.intent_header_row = ft.Row(
            [_icon_badge(ft.Icons.VERIFIED_USER_ROUNDED, is_indigo=True), self.intent_title_text],
            spacing=8,
        )
        self.intent_text = ft.Text("-", size=15, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)
        self.intent_sub = ft.Text("Waiting for input", size=11, color=TEXT_MUTED)
        self.understanding_col = ft.Column(
            [self.intent_header_row, self.intent_text, self.intent_sub],
            spacing=5,
        )
        self.understanding_card = self._card(
            content=self.understanding_col,
            padding=12,
            radius=13,
            expand=True,
        )

        self.exec_title_text = ft.Text("EXECUTION STATUS", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)
        self.exec_header_row = ft.Row(
            [_icon_badge(ft.Icons.BOLT_ROUNDED, is_indigo=False), self.exec_title_text],
            spacing=8,
        )
        self.exec_status_text = ft.Text("Idle", size=15, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)
        self.exec_sub = ft.Text("No active operation", size=11, color=TEXT_MUTED)
        self.execution_col = ft.Column(
            [self.exec_header_row, self.exec_status_text, self.exec_sub],
            spacing=5,
        )
        self.execution_card = self._card(
            content=self.execution_col,
            padding=12,
            radius=13,
            expand=True,
        )

        self.mid_row = ft.Row([self.understanding_card, self.execution_card], spacing=10)

        # Result Output Card
        self.result_title_text = ft.Text("RESULT OUTPUT", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)
        self.result_header_row = ft.Row(
            [_icon_badge(ft.Icons.ARTICLE_ROUNDED, is_indigo=False), self.result_title_text],
            spacing=8,
        )
        self.result_text = ft.Text(
            "System output will appear here.",
            size=15,
            color=TEXT_MAIN,
            selectable=True,
        )
        self.result_scroll_col = ft.Column([self.result_text], scroll=ft.ScrollMode.AUTO)
        result_card = self._card(
            content=ft.Column(
                [
                    self.result_header_row,
                    ft.Divider(height=1, color=BORDER_SUBTLE),
                    ft.Container(
                        content=self.result_scroll_col,
                        expand=True,
                        padding=ft.Padding.symmetric(horizontal=2, vertical=4),
                    ),
                ],
                spacing=8,
                expand=True,
            ),
            padding=14,
            radius=13,
            width=float("inf"),
            expand=True,
        )

        left_column = ft.Column(
            [stepper_bar, self.hero_card, self.mid_row, result_card],
            spacing=10,
            expand=True,
        )

        # --------------------------------------------------------- History Overlay Modal
        self.history_modal_title = ft.Text("SESSION HISTORY", size=12, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)
        self.clear_btn_text = ft.Text("Clear", size=11, weight=ft.FontWeight.W_500, color=TEXT_MUTED)
        self.clear_btn_row = ft.Row(
            [ft.Icon(ft.Icons.DELETE_SWEEP_ROUNDED, size=14, color=TEXT_MUTED), self.clear_btn_text],
            spacing=4,
            tight=True,
        )
        clear_btn = ft.Container(
            content=self.clear_btn_row,
            padding=ft.Padding.symmetric(horizontal=10, vertical=5),
            border_radius=8,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_SUBTLE),
            ink=True,
            on_click=self._clear_history,
        )

        close_history_btn = ft.Container(
            content=ft.Icon(ft.Icons.CLOSE_ROUNDED, size=16, color=TEXT_MAIN),
            padding=5,
            border_radius=8,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_SUBTLE),
            ink=True,
            on_click=self._close_history,
        )

        self.hist_col_time = ft.Text("TIME", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED, width=72)
        self.hist_col_cmd = ft.Text("COMMAND", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED, expand=2)
        self.hist_col_intent = ft.Text("INTENT", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED, expand=1)
        self.hist_col_status = ft.Text(
            "STATUS", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED, width=120, text_align=ft.TextAlign.RIGHT
        )
        self.history_table_header_row = ft.Row(
            [self.hist_col_time, self.hist_col_cmd, self.hist_col_intent, self.hist_col_status]
        )
        history_header = ft.Container(
            content=self.history_table_header_row,
            padding=ft.Padding.symmetric(horizontal=8, vertical=2),
        )

        self.history_empty = ft.Text("No commands executed yet in this session.", size=13, color=TEXT_MUTED)
        self.history_list = ft.ListView(expand=True, spacing=6)

        self.history_modal_title_row = ft.Row(
            [_icon_badge(ft.Icons.HISTORY_ROUNDED, is_indigo=True), self.history_modal_title],
            spacing=8,
        )
        self.history_modal_actions_row = ft.Row([clear_btn, close_history_btn], spacing=8)
        self.history_modal_top_row = ft.Row(
            [self.history_modal_title_row, self.history_modal_actions_row],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        history_modal_box = ft.Container(
            content=ft.Column(
                [
                    self.history_modal_top_row,
                    ft.Divider(height=1, color=BORDER_SUBTLE),
                    history_header,
                    ft.Divider(height=1, color=BORDER_SUBTLE),
                    self.history_empty,
                    self.history_list,
                ],
                spacing=8,
                expand=True,
            ),
            bgcolor=CARD_BG,
            border=ft.Border.all(1, BORDER_ACCENT),
            border_radius=16,
            padding=20,
            width=760,
            height=500,
        )

        self.history_overlay = ft.Container(
            content=ft.Stack(
                [
                    ft.Container(
                        bgcolor="#AA080D1A",
                        expand=True,
                        on_click=self._close_history,
                    ),
                    ft.Container(
                        content=history_modal_box,
                        alignment=ft.Alignment.CENTER,
                        expand=True,
                    ),
                ],
                expand=True,
            ),
            expand=True,
            visible=False,
        )

        # --------------------------------------------------------- Commands Guide (?) Overlay Modal
        self.help_modal_title = ft.Text("SUPPORTED COMMANDS GUIDE (9)", size=12, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)
        self.help_modal_sub = ft.Text("", size=11, color=TEXT_MUTED)
        close_help_btn = ft.Container(
            content=ft.Icon(ft.Icons.CLOSE_ROUNDED, size=16, color=TEXT_MAIN),
            padding=5,
            border_radius=8,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_SUBTLE),
            ink=True,
            on_click=self._close_help,
        )
        self.help_modal_title_row = ft.Row(
            [_icon_badge(ft.Icons.HELP_OUTLINE_ROUNDED, is_indigo=True), self.help_modal_title],
            spacing=8,
        )
        self.help_modal_top_row = ft.Row(
            [self.help_modal_title_row, close_help_btn],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        self.help_list = ft.ListView(expand=True, spacing=7)

        help_modal_box = ft.Container(
            content=ft.Column(
                [
                    self.help_modal_top_row,
                    self.help_modal_sub,
                    ft.Divider(height=1, color=BORDER_SUBTLE),
                    self.help_list,
                ],
                spacing=8,
                expand=True,
            ),
            bgcolor=CARD_BG,
            border=ft.Border.all(1, BORDER_ACCENT),
            border_radius=16,
            padding=20,
            width=780,
            height=540,
        )

        self.help_overlay = ft.Container(
            content=ft.Stack(
                [
                    ft.Container(
                        bgcolor="#AA080D1A",
                        expand=True,
                        on_click=self._close_help,
                    ),
                    ft.Container(
                        content=help_modal_box,
                        alignment=ft.Alignment.CENTER,
                        expand=True,
                    ),
                ],
                expand=True,
            ),
            expand=True,
            visible=False,
        )

        # --------------------------------------------------------- Right Column (Live OS & Workspace Sidebar)
        self.telemetry_title_text = ft.Text("LIVE UBUNTU TELEMETRY", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)
        self.telemetry_header_row = ft.Row(
            [_icon_badge(ft.Icons.MONITOR_HEART_ROUNDED, is_indigo=False), self.telemetry_title_text],
            spacing=8,
        )
        self.cpu_label_text = ft.Text(f"CPU Load ({self._cores} vCPU)", size=12, color=TEXT_MAIN)
        self.cpu_pct_text = ft.Text("0.0%", size=15, weight=ft.FontWeight.BOLD, color=ACCENT_CYAN)
        self.cpu_row = ft.Row(
            [self.cpu_label_text, self.cpu_pct_text],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        self.cpu_bar = ft.ProgressBar(
            value=0.0,
            color=ACCENT_CYAN,
            bgcolor=ROW_BG,
            height=5,
            border_radius=4,
        )

        self.ram_label_text = ft.Text("Memory (RAM)", size=12, color=TEXT_MAIN)
        self.ram_pct_text = ft.Text("0.0%", size=15, weight=ft.FontWeight.BOLD, color=ACCENT_INDIGO)
        self.ram_detail_text = ft.Text("- / - GB", size=11, color=TEXT_MUTED)
        self.ram_label_col = ft.Column([self.ram_label_text, self.ram_detail_text], spacing=0)
        self.ram_row = ft.Row(
            [self.ram_label_col, self.ram_pct_text],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        self.ram_bar = ft.ProgressBar(
            value=0.0,
            color=ACCENT_INDIGO,
            bgcolor=ROW_BG,
            height=5,
            border_radius=4,
        )

        telemetry_card = self._card(
            content=ft.Column(
                [
                    self.telemetry_header_row,
                    ft.Divider(height=1, color=BORDER_SUBTLE),
                    self.cpu_row,
                    self.cpu_bar,
                    ft.Container(height=4),
                    self.ram_row,
                    self.ram_bar,
                ],
                spacing=6,
            ),
            padding=13,
            radius=13,
            bg=SIDEBAR_BG,
        )

        # Live Safe Workspace Explorer
        refresh_ws_btn = ft.Container(
            content=ft.Icon(ft.Icons.REFRESH_ROUNDED, size=14, color=ACCENT_CYAN),
            padding=5,
            border_radius=7,
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_SUBTLE),
            ink=True,
            on_click=lambda _: self._manual_refresh_ws(),
        )

        self.ws_title_text = ft.Text("SAFE WORKSPACE", size=10, weight=ft.FontWeight.BOLD, color=TEXT_MUTED)
        self.ws_title_row = ft.Row(
            [_icon_badge(ft.Icons.FOLDER_SPECIAL_ROUNDED, is_indigo=True), self.ws_title_text],
            spacing=8,
        )
        self.ws_count_text = ft.Text("0 items", size=11, color=TEXT_MUTED)
        self.ws_actions_row = ft.Row([self.ws_count_text, refresh_ws_btn], spacing=8)
        self.ws_header_row = ft.Row(
            [self.ws_title_row, self.ws_actions_row],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        self.ws_empty_text = ft.Text("Workspace is empty.\nTry 'Create file demo'.", size=12, color=TEXT_MUTED)
        self.ws_files_list = ft.ListView(expand=True, spacing=5)

        workspace_card = self._card(
            content=ft.Column(
                [
                    self.ws_header_row,
                    ft.Container(
                        content=ft.Text(self.workspace, size=10, color=ACCENT_CYAN, font_family="monospace", selectable=True),
                        bgcolor="#0E1526",
                        border=ft.Border.all(1, BORDER_SUBTLE),
                        border_radius=6,
                        padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                        width=float("inf"),
                    ),
                    self.ws_empty_text,
                    self.ws_files_list,
                ],
                spacing=7,
                expand=True,
            ),
            padding=13,
            radius=13,
            expand=True,
            bg=SIDEBAR_BG,
        )

        right_column = ft.Container(
            content=ft.Column(
                [telemetry_card, workspace_card],
                spacing=8,
                expand=True,
            ),
            width=330,
        )

        self.body_split = ft.Row(
            [left_column, right_column],
            spacing=10,
            expand=True,
        )

        self.footer_left_text = ft.Text("", size=11, color=TEXT_MUTED)
        self.footer_right_text = ft.Text("", size=11, color=TEXT_MUTED)
        self.footer_row = ft.Row(
            [self.footer_left_text, self.footer_right_text],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        footer = ft.Container(
            content=self.footer_row,
            padding=ft.Padding.symmetric(horizontal=4),
        )

        # Confirmation Overlay Modal
        self.confirm_title_text = ft.Text("Confirmation Required", size=18, weight=ft.FontWeight.BOLD, color=TEXT_MAIN)
        self.confirm_title_row = ft.Row(
            [_icon_badge(ft.Icons.WARNING_AMBER_ROUNDED, is_indigo=False), self.confirm_title_text],
            spacing=10,
        )
        self.confirm_prompt_txt = ft.Text("", size=16, color=TEXT_MAIN)
        self.confirm_timer_txt = ft.Text("", size=12, color=DANGER_FG)
        self.confirm_yes_btn = ft.Container(
            content=ft.Text("Confirm", weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
            bgcolor="#DC2626",
            border=ft.Border.all(1, DANGER_FG),
            padding=ft.Padding.symmetric(horizontal=22, vertical=10),
            border_radius=10,
            ink=True,
        )
        self.confirm_no_btn = ft.Container(
            content=ft.Text("Cancel", weight=ft.FontWeight.BOLD, color=TEXT_MAIN),
            bgcolor=ROW_BG,
            border=ft.Border.all(1, BORDER_ACCENT),
            padding=ft.Padding.symmetric(horizontal=22, vertical=10),
            border_radius=10,
            ink=True,
        )
        self.confirm_actions_row = ft.Row(
            [self.confirm_no_btn, self.confirm_yes_btn],
            alignment=ft.MainAxisAlignment.END,
            spacing=12,
        )
        self.confirm_col = ft.Column(
            [
                self.confirm_title_row,
                self.confirm_prompt_txt,
                self.confirm_timer_txt,
                self.confirm_actions_row,
            ],
            tight=True,
            spacing=14,
        )

        confirm_box = ft.Container(
            content=self.confirm_col,
            bgcolor=CARD_BG,
            border=ft.Border.all(1, "#6B5224"),
            border_radius=14,
            padding=24,
            width=450,
        )

        self.confirm_overlay = ft.Container(
            content=confirm_box,
            alignment=ft.Alignment.CENTER,
            bgcolor="#AA080D1A",
            expand=True,
            visible=False,
        )

        self.ambient_bg = ft.Container(
            expand=True,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=[BG_TOP, BG_MID, BG_BOT],
            ),
        )

        self.main_layout = ft.Container(
            content=ft.Column(
                [header_bar, self.body_split, footer],
                spacing=8,
                expand=True,
            ),
            padding=12,
            expand=True,
        )

        self.mini_view = self._build_mini_view()

        self.page.add(
            ft.Stack(
                [
                    self.ambient_bg,
                    self.main_layout,
                    self.history_overlay,
                    self.help_overlay,
                    self.confirm_overlay,
                    self.mini_view,
                ],
                expand=True,
            )
        )

    # --------------------------------------------------------- Floating Mini-Mode
    def _apply_mini_mode_locked(self, enable: bool) -> None:
        if enable == self._is_mini_mode:
            return
        self._is_mini_mode = enable

        if enable:
            self._saved_win_size = (
                self._get_win("width", 1160),
                self._get_win("height", 820),
            )
            self.history_overlay.visible = False
            self.help_overlay.visible = False
            self.main_layout.visible = False
            self.ambient_bg.visible = False
            self.mini_view.visible = True
            self.page.bgcolor = ft.Colors.TRANSPARENT

            # Step 1: Hide title bar & frame with transparent background first
            self._set_win(
                maximized=False,
                resizable=True,
                title_bar_hidden=True,
                frameless=True,
                always_on_top=True,
                bgcolor=ft.Colors.TRANSPARENT,
            )

            # Step 2: Shrink window to exact capsule size after GTK removes title bar
            def _enforce_mini_size():
                time.sleep(0.15)
                with self._ui_lock:
                    if not self._is_mini_mode or self._closing:
                        return
                    self._set_win(
                        width=MINI_WIDTH + GTK_PAD,
                        height=MINI_HEIGHT + GTK_PAD,
                        always_on_top=True,
                    )
                    self._refresh()

            threading.Thread(target=_enforce_mini_size, daemon=True).start()
        else:
            w, h = self._saved_win_size
            target_w = max(960, w)
            target_h = max(680, h)

            self.page.bgcolor = BG_TOP
            self._set_win(
                title_bar_hidden=False,
                frameless=False,
                always_on_top=False,
                resizable=True,
                bgcolor=BG_TOP,
                width=target_w,
                height=target_h,
            )
            self.mini_view.visible = False
            self.ambient_bg.visible = True
            self.main_layout.visible = True

            def _enforce_full_size():
                time.sleep(0.15)
                with self._ui_lock:
                    if self._is_mini_mode or self._closing:
                        return
                    self._set_win(
                        width=target_w,
                        height=target_h,
                    )
                    self._refresh()

            threading.Thread(target=_enforce_full_size, daemon=True).start()

    def _auto_enter_mini_mode(self) -> None:
        time.sleep(0.45)
        if not self._closing:
            self._toggle_mini_mode(True)

    def _toggle_mini_mode(self, enable: bool) -> None:
        with self._ui_lock:
            self._apply_mini_mode_locked(enable)
            self._refresh()

    def _toggle_lang_quick(self, _) -> None:
        with self._ui_lock:
            self._lang = "ar" if self._lang == "en" else "en"
            self.lang_switch.selected = [self._lang]
            self._apply_language()
            self._refresh()

    # --------------------------------------------------------- Workspace Explorer
    def _refresh_workspace_files(self) -> None:
        is_ar = self._lang == "ar"
        ws_path = Path(os.path.expanduser(self.workspace))
        rows: List[ft.Control] = []
        try:
            if ws_path.exists() and ws_path.is_dir():
                entries = sorted(
                    ws_path.iterdir(),
                    key=lambda p: (not p.is_dir(), p.name.lower()),
                )
                for entry in entries:
                    if entry.name.startswith("."):
                        continue
                    is_dir = entry.is_dir()
                    icon = ft.Icons.FOLDER_ROUNDED if is_dir else ft.Icons.DESCRIPTION_ROUNDED
                    meta = self._t("folder_meta") if is_dir else _format_size(entry.stat().st_size)
                    rows.append(
                        ft.Container(
                            content=ft.Row(
                                [
                                    _icon_badge(icon, is_indigo=is_dir),
                                    ft.Text(
                                        entry.name,
                                        size=12,
                                        color=TEXT_MAIN,
                                        expand=True,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                        text_align=ft.TextAlign.RIGHT if is_ar else ft.TextAlign.LEFT,
                                    ),
                                    ft.Text(meta, size=10, color=TEXT_MUTED),
                                ],
                                spacing=8,
                                rtl=is_ar,
                            ),
                            bgcolor=ROW_BG,
                            border=ft.Border.all(1, BORDER_SUBTLE),
                            border_radius=8,
                            padding=ft.Padding.symmetric(horizontal=8, vertical=5),
                        )
                    )
        except Exception:
            pass

        self.ws_files_list.controls = rows
        self.ws_count_text.value = self._t("ws_items", n=len(rows))
        self.ws_empty_text.visible = len(rows) == 0

    def _manual_refresh_ws(self) -> None:
        with self._ui_lock:
            self._refresh_workspace_files()
            self._refresh()

    # --------------------------------------------------------- Quick Chips
    def _rebuild_quick_chips(self) -> None:
        is_ar = self._lang == "ar"
        cmds = QUICK_COMMANDS.get(self._lang, QUICK_COMMANDS["en"])
        self.chips_label.value = self._t("quick_commands")
        chips = []
        for cmd_text, icon_name in cmds:
            chip = ft.Container(
                content=ft.Row(
                    [
                        ft.Icon(icon_name, size=13, color=ACCENT_CYAN),
                        ft.Text(cmd_text, size=11, weight=ft.FontWeight.W_500, color=TEXT_MAIN),
                    ],
                    spacing=5,
                    tight=True,
                    rtl=is_ar,
                ),
                bgcolor=ROW_BG,
                border=ft.Border.all(1, BORDER_ACCENT),
                border_radius=18,
                padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                ink=True,
                on_click=lambda _, c=cmd_text: self._on_chip_click(c),
            )
            chips.append(chip)
        self.chips_row.controls = chips

    def _on_text_submit(self, _) -> None:
        if self._busy or self._closing:
            return
        cmd = (self.text_cmd_input.value or "").strip()
        if not cmd:
            return
        self.text_cmd_input.value = ""
        self._on_chip_click(cmd)

    def _on_chip_click(self, cmd_text: str) -> None:
        if self._busy or self._closing:
            return
        with self._ui_lock:
            self._busy = True
            self._current = {"command": "", "intent": ""}
            self._reset_stepper()
            self._set_step_style(0, "done")
            self._set_step_style(1, "done")
            self._set_step_style(2, "active")
            self._set_state("processing")
            self.detected_lang_badge.visible = False
            self.intent_text.value = "-"
            self.intent_text.color = TEXT_MAIN
            self._intent_sub_key = "analyzing"
            self.intent_sub.value = self._t("analyzing")
            self.understanding_card.border = ft.Border.all(1, BORDER_SUBTLE)
            self._exec_state_key = "waiting"
            self._exec_has_custom_sub = True
            self.exec_status_text.value = self._t("waiting")
            self.exec_status_text.color = TEXT_MUTED
            self.exec_sub.value = ""
            self.execution_card.border = ft.Border.all(1, BORDER_SUBTLE)
            self._has_result = True
            self.result_text.value = ""
            self._refresh()

        threading.Thread(
            target=self._run_chip_pipeline,
            args=(cmd_text, self._lang),
            daemon=True,
        ).start()

    def _run_chip_pipeline(self, cmd_text: str, language: str) -> None:
        try:
            if self.text_pipeline is not None:
                self.text_pipeline(self.emit, cmd_text, language, self.confirm)
            else:
                self.emit(Event("command", language, cmd_text))
                self.pipeline(self.emit, language, self.confirm)
        except Exception as exc:
            self.emit(Event("error", "failed", f"Unexpected error: {exc}"))
        finally:
            self._tts_queue.join()
            self._busy = False
            self.emit(Event("listening", "ready"))

    # --------------------------------------------------------- Live Telemetry
    def _update_metrics_once(self) -> None:
        cpu_pct, ram_pct, ram_str, self._prev_cpu = _read_system_metrics(self._prev_cpu)
        cpu_col = _metric_color(cpu_pct, ACCENT_CYAN)
        ram_col = _metric_color(ram_pct, ACCENT_INDIGO)

        self.cpu_pct_text.value = f"{cpu_pct:.1f}%"
        self.cpu_pct_text.color = cpu_col
        self.cpu_bar.value = min(1.0, max(0.0, cpu_pct / 100.0))
        self.cpu_bar.color = cpu_col

        self.ram_pct_text.value = f"{ram_pct:.1f}%"
        self.ram_pct_text.color = ram_col
        self.ram_detail_text.value = ram_str
        self.ram_bar.value = min(1.0, max(0.0, ram_pct / 100.0))
        self.ram_bar.color = ram_col

    def _metrics_loop(self) -> None:
        while not self._closing:
            time.sleep(3.0)
            if self._closing:
                break
            try:
                with self._ui_lock:
                    self._update_metrics_once()
                    if not self._is_mini_mode:
                        self._refresh()
            except Exception:
                pass

    def _visualizer_loop(self) -> None:
        idle_heights = [10, 16, 24, 14, 28, 20, 12, 26, 18, 30, 15, 22, 12, 25, 16, 10]
        tick = 0.0
        while not self._closing:
            active = self._ui_state in ("listening", "speaking", "processing")
            time.sleep(0.14 if active else 0.7)
            if self._closing or not self._eq_bars or self._is_mini_mode:
                continue
            tick += 0.55
            try:
                with self._ui_lock:
                    st = self._ui_state
                    for i, bar in enumerate(self._eq_bars):
                        if st == "listening":
                            wave = math.sin(tick + i * 0.65)
                            bar.height = max(8, min(38, int(22 + wave * 12 + random.randint(-4, 5))))
                            bar.bgcolor = DANGER_FG if i % 2 == 0 else "#FB7185"
                        elif st == "speaking":
                            wave = math.cos(tick * 1.2 + i * 0.55)
                            bar.height = max(8, min(36, int(20 + wave * 11 + random.randint(-3, 4))))
                            bar.bgcolor = ACCENT_CYAN if i % 2 == 0 else ACCENT_INDIGO
                        elif st == "processing":
                            wave = math.sin(tick * 0.9 + i * 0.4)
                            bar.height = max(8, min(28, int(17 + wave * 8)))
                            bar.bgcolor = WARN_FG
                        else:
                            bar.height = idle_heights[i]
                            bar.bgcolor = ACCENT_CYAN if i % 2 == 0 else ACCENT_INDIGO
                    self._refresh()
            except Exception:
                pass

    # --------------------------------------------------------- State & Full Localization
    def _set_state(self, state: str) -> None:
        self._ui_state = state
        theme = STATE_THEMES.get(state, STATE_THEMES["ready"])
        fg = theme["fg"]
        state_lbl = self._t(f"state_{state}") if f"state_{state}" in TRANSLATIONS["en"] else state

        self.state_dot.bgcolor = fg
        self.state_text.value = state_lbl
        self.state_text.color = fg
        self.state_pill.bgcolor = theme["pill_bg"]
        self.state_pill.border = ft.Border.all(1, theme["border"])

        hero_border = BORDER_ACCENT if state == "ready" else theme["border"]
        self.hero_card.border = ft.Border.all(1, hero_border)
        grad_colors = theme["mic_grad"] if (state != "ready" or not self._busy) else ["#334155", "#1E293B"]
        mic_grad = ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=grad_colors,
        )
        self.mic_btn.gradient = mic_grad
        self.mic_halo_inner.bgcolor = theme["halo_inner"]
        self.mic_halo_outer.bgcolor = theme["halo_outer"]

        # Sync Floating Mini-Mode visual state
        self.mini_mic_btn.gradient = mic_grad
        self.mini_status_text.value = state_lbl
        self.mini_status_text.color = fg
        if not self.mini_confirm_row.visible:
            self.mini_capsule.border = ft.Border.all(1.5, hero_border)

        if state == "listening":
            icon_name = ft.Icons.GRAPHIC_EQ_ROUNDED
            self._set_step_style(0, "active")
            if not self._current["command"]:
                self.command_text.value = self._t("listening_prompt")
                self.command_text.color = DANGER_FG
                self.mini_cmd_text.value = self._t("listening_prompt")
        elif state == "processing":
            icon_name = ft.Icons.HOURGLASS_TOP_ROUNDED
            self._set_step_style(0, "done")
            self._set_step_style(1, "active")
            if not self._current["command"]:
                self.command_text.value = self._t("processing_prompt")
                self.command_text.color = WARN_FG
                self.mini_cmd_text.value = self._t("processing_prompt")
        elif state == "speaking":
            icon_name = ft.Icons.VOLUME_UP_ROUNDED
        else:
            icon_name = ft.Icons.MIC_ROUNDED
            if not self._current["command"]:
                self.mini_cmd_text.value = self._t("mini_hint")

        self.mic_icon.name = icon_name
        self.mini_mic_icon.name = icon_name

    def _apply_language(self) -> None:
        is_ar = self._lang == "ar"
        align_cross = ft.CrossAxisAlignment.END if is_ar else ft.CrossAxisAlignment.START
        align_text = ft.TextAlign.RIGHT if is_ar else ft.TextAlign.LEFT

        self.page.title = self._t("page_title")

        # Header
        self.app_title_text.value = self._t("app_title")
        self.os_badge_text.value = self._t("os_badge")
        self.app_subtitle_text.value = self._t("app_subtitle")
        self.voice_switch.label = self._t("voice_reply")
        self.history_btn_label.value = self._t("history_btn")
        self.mini_mode_header_btn.tooltip = self._t("mini_mode_tip")
        self.help_header_btn.tooltip = self._t("help_tip")
        self._sync_wake_buttons()
        self.help_modal_title.value = self._t("help_modal_title")
        self.help_modal_sub.value = self._t("help_subtitle")
        self.help_modal_sub.text_align = align_text
        self.help_modal_title_row.rtl = is_ar
        self.help_modal_top_row.rtl = is_ar
        self._render_help_guide()
        self.state_text.value = self._t(f"state_{self._ui_state}")

        self.header_main_row.rtl = is_ar
        self.header_brand_row.rtl = is_ar
        self.header_title_row.rtl = is_ar
        self.header_title_col.horizontal_alignment = align_cross
        self.header_controls_row.rtl = is_ar
        self.history_btn_row.rtl = is_ar
        self.state_pill_row.rtl = is_ar

        # Floating Mini-Mode localization
        self.mini_row.rtl = is_ar
        self.mini_text_col.horizontal_alignment = align_cross
        self.mini_confirm_row.rtl = is_ar
        self.mini_confirm_col.horizontal_alignment = align_cross
        self.mini_confirm_prompt.text_align = align_text
        self.mini_confirm_yes_btn.tooltip = self._t("confirm_yes")
        self.mini_confirm_no_btn.tooltip = self._t("confirm_no")
        self.mini_status_text.value = self._t(f"state_{self._ui_state}")
        self.mini_lang_label.value = "عربي" if is_ar else "EN"
        self.mini_expand_btn.tooltip = self._t("mini_expand_tip")
        if not self._current["command"]:
            self.mini_cmd_text.value = self._t("mini_hint")
            self.mini_cmd_text.text_align = align_text

        # Body Split (flips main area & sidebar in RTL)
        self.body_split.rtl = is_ar

        # Stepper
        for i, (en_lbl, _) in enumerate(PIPELINE_STEPS):
            self._step_labels[i].value = PIPELINE_STEPS_AR[i] if is_ar else en_lbl
            self._step_boxes[i].content.rtl = is_ar
        arrow_icon = ft.Icons.CHEVRON_LEFT_ROUNDED if is_ar else ft.Icons.CHEVRON_RIGHT_ROUNDED
        for arr in self._step_arrows:
            arr.name = arrow_icon
        self.stepper_row.rtl = is_ar

        # Hero Card & Quick Chips
        self.recognized_cmd_label.value = self._t("recognized_cmd")
        self.hero_main_row.rtl = is_ar
        self.hero_cmd_header.rtl = is_ar
        self.hero_cmd_col.horizontal_alignment = align_cross
        self.text_cmd_input.hint_text = self._t("cmd_input_hint")
        self.text_cmd_input.text_align = align_text
        self.text_cmd_send_label.value = self._t("cmd_send_btn")
        self.text_cmd_send_row.rtl = is_ar
        self.text_cmd_row.rtl = is_ar
        self.chips_container_row.rtl = is_ar
        self.chips_row.rtl = is_ar
        self._rebuild_quick_chips()
        if not self._current["command"]:
            if self._ui_state == "listening":
                self.command_text.value = self._t("listening_prompt")
            elif self._ui_state == "processing":
                self.command_text.value = self._t("processing_prompt")
            else:
                self.command_text.value = self._t("cmd_placeholder")
            self.command_text.text_align = align_text

        # Intent & Execution Cards
        self.mid_row.rtl = is_ar
        self.intent_title_text.value = self._t("intent_title")
        self.intent_header_row.rtl = is_ar
        self.understanding_col.horizontal_alignment = align_cross
        self.intent_sub.value = self._t(self._intent_sub_key)

        self.exec_title_text.value = self._t("exec_title")
        self.exec_header_row.rtl = is_ar
        self.execution_col.horizontal_alignment = align_cross
        if self._exec_state_key in ("idle", "waiting"):
            self.exec_status_text.value = self._t(self._exec_state_key)
        else:
            self.exec_status_text.value = self._status_label(self._exec_state_key)
        if not self._exec_has_custom_sub:
            self.exec_sub.value = self._t("no_active_op")

        # Result Output Card
        self.result_title_text.value = self._t("result_title")
        self.result_header_row.rtl = is_ar
        self.result_scroll_col.horizontal_alignment = align_cross
        if not self._has_result:
            self.result_text.value = self._t("result_placeholder")
            self.result_text.text_align = align_text

        # Sidebar: Telemetry & Safe Workspace
        self.telemetry_title_text.value = self._t("telemetry_title")
        self.telemetry_header_row.rtl = is_ar
        self.cpu_label_text.value = self._t("cpu_load", cores=self._cores)
        self.cpu_row.rtl = is_ar
        self.ram_label_text.value = self._t("ram_label")
        self.ram_label_col.horizontal_alignment = align_cross
        self.ram_row.rtl = is_ar

        self.ws_title_text.value = self._t("workspace_title")
        self.ws_title_row.rtl = is_ar
        self.ws_actions_row.rtl = is_ar
        self.ws_header_row.rtl = is_ar
        self.ws_empty_text.value = self._t("ws_empty")
        self.ws_empty_text.text_align = align_text
        self._refresh_workspace_files()

        # Footer
        tts_txt = self._t("tts_ready") if speaker.is_available() else self._t("tts_missing")
        self.footer_left_text.value = self._t("footer_sandbox", ws=self.workspace)
        self.footer_right_text.value = self._t("footer_engines", model=self.model_name, tts=tts_txt)
        self.footer_row.rtl = is_ar

        # History Modal
        self.history_modal_title.value = self._t("history_modal_title")
        self.clear_btn_text.value = self._t("clear")
        self.clear_btn_row.rtl = is_ar
        self.history_modal_title_row.rtl = is_ar
        self.history_modal_actions_row.rtl = is_ar
        self.history_modal_top_row.rtl = is_ar
        self.hist_col_time.value = self._t("col_time")
        self.hist_col_cmd.value = self._t("col_command")
        self.hist_col_intent.value = self._t("col_intent")
        self.hist_col_status.value = self._t("col_status")
        self.hist_col_time.text_align = align_text
        self.hist_col_cmd.text_align = align_text
        self.hist_col_intent.text_align = align_text
        self.hist_col_status.text_align = ft.TextAlign.LEFT if is_ar else ft.TextAlign.RIGHT
        self.history_table_header_row.rtl = is_ar
        self.history_empty.value = self._t("history_empty")
        self.history_empty.text_align = align_text
        self._render_history()

        # Confirmation Modal
        self.confirm_title_text.value = self._t("confirm_title")
        self.confirm_title_row.rtl = is_ar
        self.confirm_col.horizontal_alignment = align_cross
        self.confirm_prompt_txt.text_align = align_text
        self.confirm_yes_btn.content.value = self._t("confirm_yes")
        self.confirm_no_btn.content.value = self._t("confirm_no")
        self.confirm_actions_row.rtl = is_ar

    def _on_lang_change(self, e) -> None:
        if e.control.selected:
            with self._ui_lock:
                self._lang = list(e.control.selected)[0]
                self._apply_language()
                self._refresh()

    def _sync_wake_buttons(self) -> None:
        tip = self._t("wake_on_tip") if self._wake_enabled else self._t("wake_off_tip")
        icon = ft.Icons.HEARING_ROUNDED if self._wake_enabled else ft.Icons.HEARING_DISABLED_ROUNDED
        fg = SUCCESS_FG if self._wake_enabled else TEXT_MUTED
        bg = SUCCESS_BG if self._wake_enabled else ROW_BG
        bd = "#23534A" if self._wake_enabled else BORDER_SUBTLE
        self.wake_header_icon.name = icon
        self.wake_header_icon.color = fg
        self.wake_header_btn.bgcolor = bg
        self.wake_header_btn.border = ft.Border.all(1, bd)
        self.wake_header_btn.tooltip = tip
        self.mini_wake_icon.name = icon
        self.mini_wake_icon.color = fg
        self.mini_wake_btn.bgcolor = bg
        self.mini_wake_btn.border = ft.Border.all(1, bd)
        self.mini_wake_btn.tooltip = tip

    def _toggle_wake_word(self, _) -> None:
        with self._ui_lock:
            self._wake_enabled = not self._wake_enabled
            self._sync_wake_buttons()
            self._refresh()

    def _on_wake_detected(self, detected_lang: Optional[str]) -> None:
        if self._busy or self._closing or not self._wake_enabled:
            return
        self._on_listen_click(None)

    def _on_voice_toggle(self, e) -> None:
        self._voice_on = bool(e.control.value)
        if not self._voice_on:
            speaker.stop()

    def _open_history(self, _) -> None:
        with self._ui_lock:
            self.history_overlay.visible = True
            self._refresh()

    def _close_history(self, _) -> None:
        with self._ui_lock:
            self.history_overlay.visible = False
            self._refresh()

    def _open_help(self, _) -> None:
        with self._ui_lock:
            self.help_overlay.visible = True
            self._refresh()

    def _close_help(self, _) -> None:
        with self._ui_lock:
            self.help_overlay.visible = False
            self._refresh()

    def _render_help_guide(self) -> None:
        is_ar = self._lang == "ar"
        align_text = ft.TextAlign.RIGHT if is_ar else ft.TextAlign.LEFT
        align_cross = ft.CrossAxisAlignment.END if is_ar else ft.CrossAxisAlignment.START
        items: List[ft.Control] = []

        for intent_code, title_en, title_ar, ex_en, ex_ar, needs_confirm, icon_name in COMMAND_GUIDE_ITEMS:
            badge_fg = WARN_FG if needs_confirm else SUCCESS_FG
            badge_bg = WARN_BG if needs_confirm else SUCCESS_BG
            badge_txt = self._t("help_confirm") if needs_confirm else self._t("help_safe")

            safety_pill = ft.Container(
                content=ft.Text(badge_txt, size=11, weight=ft.FontWeight.W_600, color=badge_fg),
                padding=ft.Padding.symmetric(horizontal=10, vertical=4),
                border_radius=10,
                bgcolor=badge_bg,
            )

            title_col = ft.Column(
                [
                    ft.Text(title_ar if is_ar else title_en, size=12, weight=ft.FontWeight.BOLD, color=TEXT_MAIN, text_align=align_text),
                    ft.Text(intent_code, size=10, color=ACCENT_INDIGO, font_family="monospace", text_align=align_text),
                ],
                spacing=1,
                horizontal_alignment=align_cross,
                width=165,
            )

            examples_col = ft.Column(
                [
                    ft.Text(f'EN: "{ex_en}"', size=11, color=TEXT_MAIN, text_align=align_text),
                    ft.Text(f'AR: "{ex_ar}"', size=11, color=ACCENT_CYAN, text_align=align_text),
                ],
                spacing=2,
                horizontal_alignment=align_cross,
                expand=True,
            )

            items.append(
                ft.Container(
                    content=ft.Row(
                        [
                            _icon_badge(icon_name, is_indigo=needs_confirm),
                            title_col,
                            examples_col,
                            safety_pill,
                        ],
                        spacing=10,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        rtl=is_ar,
                    ),
                    bgcolor=ROW_BG,
                    border=ft.Border.all(1, BORDER_SUBTLE),
                    border_radius=10,
                    padding=ft.Padding.symmetric(horizontal=10, vertical=8),
                )
            )

        self.help_list.controls = items

    def _clear_history(self, _) -> None:
        with self._ui_lock:
            self._history_entries.clear()
            self._render_history()
            self._refresh()

    def _render_history(self) -> None:
        is_ar = self._lang == "ar"
        align_text = ft.TextAlign.RIGHT if is_ar else ft.TextAlign.LEFT
        pill_align = ft.Alignment.CENTER_LEFT if is_ar else ft.Alignment.CENTER_RIGHT
        controls: List[ft.Control] = []

        for item in self._history_entries:
            status = item["status"]
            fg_col, pill_bg = STATUS_COLORS.get(status, (TEXT_MUTED, ROW_BG))
            label = self._status_label(status)
            status_pill = ft.Container(
                content=ft.Text(label, size=10, weight=ft.FontWeight.W_600, color=fg_col),
                padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                border_radius=10,
                bgcolor=pill_bg,
            )
            controls.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Text(item["stamp"], size=11, color=TEXT_MUTED, font_family="monospace", width=72, text_align=align_text),
                            ft.Text(item["command"], size=12, color=TEXT_MAIN, expand=2, overflow=ft.TextOverflow.ELLIPSIS, text_align=align_text),
                            ft.Text(item["intent"], size=11, color=ACCENT_INDIGO, expand=1, overflow=ft.TextOverflow.ELLIPSIS, text_align=align_text),
                            ft.Container(content=status_pill, width=120, alignment=pill_align),
                        ],
                        rtl=is_ar,
                    ),
                    bgcolor=ROW_BG,
                    border=ft.Border.all(1, BORDER_SUBTLE),
                    border_radius=8,
                    padding=ft.Padding.symmetric(horizontal=8, vertical=5),
                )
            )

        self.history_list.controls = controls
        self.history_empty.visible = len(controls) == 0
        self.history_count_text.value = str(len(controls))

    def _add_history(self, status: str) -> None:
        self._history_entries.insert(
            0,
            {
                "stamp": time.strftime("%H:%M:%S"),
                "command": self._current["command"] or "-",
                "intent": self._current["intent"] or "-",
                "status": status,
            },
        )
        self._render_history()

    def _on_listen_click(self, _) -> None:
        if self._busy or self._closing:
            return
        with self._ui_lock:
            self._busy = True
            self._current = {"command": "", "intent": ""}
            self._reset_stepper()
            self._set_state("listening")
            self.detected_lang_badge.visible = False
            self.intent_text.value = "-"
            self.intent_text.color = TEXT_MAIN
            self._intent_sub_key = "analyzing"
            self.intent_sub.value = self._t("analyzing")
            self.understanding_card.border = ft.Border.all(1, BORDER_SUBTLE)
            self._exec_state_key = "waiting"
            self._exec_has_custom_sub = True
            self.exec_status_text.value = self._t("waiting")
            self.exec_status_text.color = TEXT_MUTED
            self.exec_sub.value = ""
            self.execution_card.border = ft.Border.all(1, BORDER_SUBTLE)
            self._has_result = True
            self.result_text.value = ""
            self._refresh()

        threading.Thread(target=self._run_pipeline, args=(self._lang,), daemon=True).start()

    def _run_pipeline(self, language: str) -> None:
        try:
            self.pipeline(self.emit, language, self.confirm)
        except Exception as exc:
            self.emit(Event("error", "failed", f"Unexpected error: {exc}"))
        finally:
            self._tts_queue.join()
            self._busy = False
            self.emit(Event("listening", "ready"))

    def emit(self, event: Event) -> None:
        if event.stage == "result" and self._voice_on and event.text:
            self._tts_queue.put((event.text, event.state))

        with self._ui_lock:
            if self._closing:
                return
            stage, state, text = event.stage, event.state, event.text

            if stage == "listening":
                self._set_state(state)
            elif stage == "command":
                self._current["command"] = text
                self.command_text.value = text
                self.command_text.color = TEXT_MAIN
                self.command_text.text_align = ft.TextAlign.RIGHT if state == "ar" else ft.TextAlign.LEFT
                self.mini_cmd_text.value = text
                self.mini_cmd_text.text_align = ft.TextAlign.RIGHT if state == "ar" else ft.TextAlign.LEFT
                self.detected_lang_badge.content.value = "العربية" if state == "ar" else "ENGLISH"
                self.detected_lang_badge.visible = True
                self._set_step_style(0, "done")
                self._set_step_style(1, "done")
                self._set_step_style(2, "active")
            elif stage == "understanding":
                self._current["intent"] = text
                self.intent_text.value = text
                self._set_step_style(2, "done")
                if state == "allowed":
                    self.intent_text.color = ACCENT_CYAN
                    self._intent_sub_key = "validated_safe"
                    self.intent_sub.value = self._t("validated_safe")
                    self.understanding_card.border = ft.Border.all(1, BORDER_ACCENT)
                    self._set_step_style(3, "done")
                    self._set_step_style(4, "active")
                elif state == "rejected":
                    self.intent_text.color = DANGER_FG
                    self._intent_sub_key = "blocked_gate"
                    self.intent_sub.value = self._t("blocked_gate")
                    self.understanding_card.border = ft.Border.all(1, "#6B2B38")
                    self._set_step_style(3, "fail")
                else:
                    self.intent_text.color = WARN_FG
                    self._intent_sub_key = "confirm_required_sub"
                    self.intent_sub.value = self._t("confirm_required_sub")
                    self.understanding_card.border = ft.Border.all(1, "#6B5224")
                    self._set_step_style(3, "warn")
            elif stage == "execution":
                self._exec_state_key = state
                color, _ = STATUS_COLORS.get(state, (TEXT_MAIN, ROW_BG))
                self.exec_status_text.value = self._status_label(state)
                self.exec_status_text.color = color
                if text:
                    self._exec_has_custom_sub = True
                    self.exec_sub.value = text[:80]
                if state == "completed":
                    self.execution_card.border = ft.Border.all(1, BORDER_ACCENT)
                    self._set_step_style(3, "done")
                    self._set_step_style(4, "done")
                elif state in ("failed", "rejected"):
                    self.execution_card.border = ft.Border.all(1, "#6B2B38")
                    self._set_step_style(4, "fail")
                elif state == "cancelled":
                    self.execution_card.border = ft.Border.all(1, BORDER_SUBTLE)
                    self._set_step_style(3, "fail")
                elif state in ("running", "awaiting_confirmation"):
                    self.execution_card.border = ft.Border.all(1, ACCENT_CYAN)
                    if state == "running":
                        self._set_step_style(3, "done")
                        self._set_step_style(4, "active")
                if state in TERMINAL_EXECUTION:
                    self._add_history(state)
                    self._refresh_workspace_files()
            elif stage == "result":
                self._has_result = True
                self.result_text.value = text
                self.result_text.text_align = ft.TextAlign.RIGHT if state == "ar" else ft.TextAlign.LEFT
            elif stage == "error":
                self._set_state("error")
                self._exec_state_key = "failed"
                self.exec_status_text.value = self._status_label("failed")
                self.exec_status_text.color = DANGER_FG
                self.execution_card.border = ft.Border.all(1, "#6B2B38")
                self._has_result = True
                self.result_text.value = text
                self.mini_cmd_text.value = text
                self._add_history("failed")

            self._refresh()

    def confirm(self, prompt: str) -> bool:
        done = threading.Event()
        answer = [False]
        if self._voice_on and prompt:
            self._tts_queue.put((prompt, self._lang))

        def finish(val: bool):
            if done.is_set():
                return
            answer[0] = val
            done.set()
            with self._ui_lock:
                self.confirm_overlay.visible = False
                self.mini_confirm_row.visible = False
                self.mini_row.visible = True
                theme = STATE_THEMES.get(self._ui_state, STATE_THEMES["ready"])
                border_col = BORDER_ACCENT if self._ui_state == "ready" else theme["border"]
                self.mini_capsule.border = ft.Border.all(1.5, border_col)
                self._refresh()

        with self._ui_lock:
            remaining = [CONFIRM_TIMEOUT_SECONDS]
            timer_str = self._t("auto_cancel", sec=remaining[0])
            if self._is_mini_mode:
                self.mini_confirm_prompt.value = prompt
                self.mini_confirm_timer.value = timer_str
                self.mini_confirm_yes_btn.on_click = lambda _: finish(True)
                self.mini_confirm_no_btn.on_click = lambda _: finish(False)
                self.mini_row.visible = False
                self.mini_confirm_row.visible = True
                self.mini_capsule.border = ft.Border.all(1.5, WARN_FG)
            else:
                self.confirm_prompt_txt.value = prompt
                self.confirm_timer_txt.value = timer_str
                self.confirm_yes_btn.content.value = self._t("confirm_yes")
                self.confirm_no_btn.content.value = self._t("confirm_no")
                self.confirm_yes_btn.on_click = lambda _: finish(True)
                self.confirm_no_btn.on_click = lambda _: finish(False)
                self.confirm_overlay.visible = True
            self._refresh()

        def timer_loop():
            while not done.is_set() and remaining[0] > 0:
                time.sleep(1)
                remaining[0] -= 1
                if not done.is_set():
                    with self._ui_lock:
                        t_str = self._t("auto_cancel", sec=remaining[0])
                        self.confirm_timer_txt.value = t_str
                        self.mini_confirm_timer.value = t_str
                        self._refresh()
            if not done.is_set():
                finish(False)

        threading.Thread(target=timer_loop, daemon=True).start()
        done.wait(CONFIRM_TIMEOUT_SECONDS + 3)
        return answer[0]

    def _tts_loop(self) -> None:
        while not self._closing:
            item = self._tts_queue.get()
            try:
                if item is None:
                    return
                msg, lang = item
                if not self._closing and self._voice_on:
                    self.emit(Event("listening", "speaking"))
                    self._speak(msg, lang)
            finally:
                self._tts_queue.task_done()

    def close(self) -> None:
        self._closing = True
        if self._wake_listener is not None:
            self._wake_listener.stop()
        speaker.stop()
        self._tts_queue.put(None)
