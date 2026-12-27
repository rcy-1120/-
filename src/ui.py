"""Tkinter user interface for the radix conversion step demonstrator."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .converter import (
    ConversionError,
    ConversionResult,
    DEFAULT_PRECISION,
    Step,
    convert,
    format_fraction,
)
from .step_state import StepState

BG = "#F2EEE5"
CARD = "#FFFFFF"
INK = "#152E3D"
MUTED = "#68767E"
LINE = "#E2DCCF"
SOFT = "#F6F3EC"
HEADER = "#102A38"
ACCENT = "#0E766E"
ACCENT_HOVER = "#0A5F59"
MINT_BG = "#E7F5EF"
AMBER = "#B35C16"
AMBER_BG = "#FFF3DF"
VIOLET = "#5948B3"
VIOLET_BG = "#EFECFB"
DANGER = "#B42318"
DANGER_BG = "#FDEDEA"

STAGES = ("integer", "fraction", "verify")
STAGE_SHORT = {
    "integer": "整数 · 除基取余",
    "fraction": "小数 · 乘基取整",
    "verify": "按权展开 · 验算",
}
STAGE_STYLE = {
    "integer": {"accent": "#0E766E", "bg": MINT_BG, "border": "#B9E0D3"},
    "fraction": {"accent": AMBER, "bg": AMBER_BG, "border": "#EED3A6"},
    "verify": {"accent": VIOLET, "bg": VIOLET_BG, "border": "#D4CCF2"},
}
NEUTRAL_STYLE = {"accent": "#53636C", "bg": SOFT, "border": LINE}

CN_NUMBERS = {
    2: "二",
    3: "三",
    4: "四",
    5: "五",
    6: "六",
    7: "七",
    8: "八",
    9: "九",
    10: "十",
    11: "十一",
    12: "十二",
    13: "十三",
    14: "十四",
    15: "十五",
    16: "十六",
}

EXAMPLES = {
    "hex_integer": ("255 → 十六进制", "255", 10, 16, DEFAULT_PRECISION),
    "binary_fraction": ("10.5 → 二进制", "10.5", 10, 2, DEFAULT_PRECISION),
    "hex_fraction": ("A.8 → 二进制", "A.8", 16, 2, DEFAULT_PRECISION),
    "truncating": ("0.1 → 二进制", "0.1", 10, 2, 8),
}


def base_name(base: int) -> str:
    special = {2: "二进制", 8: "八进制", 10: "十进制", 16: "十六进制"}
    return special.get(base, f"{CN_NUMBERS.get(base, str(base))}进制")


def base_label(base: int) -> str:
    return f"{base} · {base_name(base)}"


def parse_base_label(label: str) -> int:
    return int(label.split("·", 1)[0].strip())


def _coerce_precision(value: object) -> object:
    if isinstance(value, str):
        text = value.strip()
        if text.lstrip("+-").isdigit():
            return int(text)
        return value
    return value


def display_expression(expression: str) -> str:
    """Add reading breaks so long step expressions never wrap mid-number."""

    if " → 取整" in expression:
        return expression.replace(" → 取整", "\n→ 取整", 1)
    if " + " in expression and len(expression) > 24 and " = " in expression:
        left, right = expression.rsplit(" = ", 1)
        return f"{left}\n= {right}"
    return expression


class ConverterApp:
    """Own the Tk widgets, event state and playback timer."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.state: StepState | None = None
        self.current_result: ConversionResult | None = None
        self.last_error: ConversionError | None = None
        self.is_playing = False
        self._play_job: str | None = None
        self._ready = False

        self._setup_window()
        self._setup_fonts()
        self._setup_vars()
        self._setup_style()
        self._build_layout()
        self._bind_events()
        self._ready = True
        self.load_example("binary_fraction")

    # ------------------------------------------------------------------ setup
    def _setup_window(self) -> None:
        self.root.title("进位制转换 · 步骤演示器")
        self.root.configure(bg=BG)
        self.root.minsize(1280, 840)
        width, height = 1360, 860
        self.root.update_idletasks()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _setup_fonts(self) -> None:
        families = set(tkfont.families(self.root))
        sans_candidates = ("Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI")
        mono_candidates = ("Cascadia Mono", "Consolas", "Courier New")
        self.sans = next((f for f in sans_candidates if f in families), "TkDefaultFont")
        self.mono = next((f for f in mono_candidates if f in families), "TkFixedFont")

    def _setup_vars(self) -> None:
        self.input_var = tk.StringVar(value="10.5")
        self.source_var = tk.StringVar(value=base_label(10))
        self.target_var = tk.StringVar(value=base_label(2))
        self.precision_var = tk.StringVar(value=str(DEFAULT_PRECISION))
        self.result_var = tk.StringVar(value="—")
        self.truncated_var = tk.StringVar(value="")
        self.direction_var = tk.StringVar(value="—")
        self.integer_count_var = tk.StringVar(value="—")
        self.fraction_count_var = tk.StringVar(value="—")
        self.total_steps_var = tk.StringVar(value="—")
        self.verify_status_var = tk.StringVar(value="等待转换")
        self.verify_detail_var = tk.StringVar(value="有效输入后，这里会显示按权展开的验算结论。")
        self.error_var = tk.StringVar(value="")
        self.step_counter_var = tk.StringVar(value="等待输入")
        self.progress_percent_var = tk.StringVar(value="0%")
        self.step_title_var = tk.StringVar(value="等待输入")
        self.stage_name_var = tk.StringVar(value="步骤演示")
        self.expression_var = tk.StringVar(value="输入一个数，点击“开始演示”")
        self.explanation_var = tk.StringVar(value="每一步都会写清计算过程与读数方向。")
        self.play_button_var = tk.StringVar(value="自动播放")
        self.progress_value = tk.DoubleVar(value=0)

    def _setup_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Primary.TButton",
            font=(self.sans, 10, "bold"),
            foreground="#FFFFFF",
            background=ACCENT,
            bordercolor=ACCENT,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            padding=(12, 10),
            relief="flat",
        )
        style.map(
            "Primary.TButton",
            background=[
                ("disabled", "#A8C9C5"),
                ("pressed", "#084E49"),
                ("active", ACCENT_HOVER),
            ],
            foreground=[("disabled", "#F4F8F7")],
            lightcolor=[
                ("disabled", "#A8C9C5"),
                ("pressed", "#084E49"),
                ("active", ACCENT_HOVER),
            ],
            darkcolor=[
                ("disabled", "#A8C9C5"),
                ("pressed", "#084E49"),
                ("active", ACCENT_HOVER),
            ],
        )
        style.configure(
            "Nav.TButton",
            font=(self.sans, 9, "bold"),
            foreground=INK,
            background="#FFFFFF",
            bordercolor="#CFC7B8",
            lightcolor="#FFFFFF",
            darkcolor="#FFFFFF",
            padding=(7, 10),
            relief="flat",
        )
        style.map(
            "Nav.TButton",
            background=[
                ("disabled", "#F2EFE8"),
                ("pressed", "#E8E2D6"),
                ("active", "#F5F1E8"),
            ],
            foreground=[("disabled", "#A8AFB3")],
            bordercolor=[("disabled", "#E6E0D5")],
        )
        style.configure(
            "Example.TButton",
            font=(self.sans, 9),
            foreground="#294556",
            background=SOFT,
            bordercolor="#E0D8CA",
            lightcolor=SOFT,
            darkcolor=SOFT,
            padding=(7, 8),
            relief="flat",
        )
        style.map(
            "Example.TButton",
            background=[("pressed", "#DCEFE9"), ("active", MINT_BG)],
            foreground=[("active", ACCENT_HOVER)],
        )
        style.configure(
            "TCombobox",
            font=(self.sans, 10),
            foreground=INK,
            fieldbackground="#FFFFFF",
            background=SOFT,
            arrowcolor=ACCENT,
            bordercolor=LINE,
            lightcolor=LINE,
            darkcolor=LINE,
            padding=6,
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#FFFFFF")],
            foreground=[("readonly", INK)],
            selectbackground=[("readonly", "#FFFFFF")],
            selectforeground=[("readonly", INK)],
        )
        style.configure(
            "Input.TEntry",
            font=(self.mono, 21, "bold"),
            foreground=INK,
            fieldbackground="#FFFFFF",
            bordercolor=LINE,
            lightcolor=LINE,
            darkcolor=LINE,
            padding=(11, 9),
        )
        style.configure(
            "Precision.TSpinbox",
            font=(self.mono, 11, "bold"),
            foreground=INK,
            fieldbackground="#FFFFFF",
            background=SOFT,
            arrowcolor=ACCENT,
            bordercolor=LINE,
            lightcolor=LINE,
            darkcolor=LINE,
            padding=5,
        )
        style.configure(
            "Steps.Horizontal.TProgressbar",
            troughcolor="#EBE5DA",
            background=ACCENT,
            bordercolor="#EBE5DA",
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            thickness=8,
        )

    # ------------------------------------------------------------------ layout
    def _build_layout(self) -> None:
        self._build_header()
        self._build_footer()

        self.content = tk.Frame(self.root, bg=BG)
        self.content.pack(fill="both", expand=True, padx=20, pady=(14, 6))
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=0, minsize=350)
        self.content.grid_columnconfigure(1, weight=1, minsize=500)
        self.content.grid_columnconfigure(2, weight=0, minsize=350)

        self._build_left_card()
        self._build_center_card()
        self._build_right_card()

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=HEADER, height=98)
        header.pack(fill="x")
        header.pack_propagate(False)

        left = tk.Frame(header, bg=HEADER)
        left.pack(side="left", padx=28, pady=10)
        tk.Label(
            left,
            text="RADIX LAB  /  进位制",
            font=(self.sans, 9, "bold"),
            fg="#73D4C3",
            bg=HEADER,
        ).pack(anchor="w")
        tk.Label(
            left,
            text="进位制转换 · 步骤演示器",
            font=(self.sans, 22, "bold"),
            fg="#FFFFFF",
            bg=HEADER,
        ).pack(anchor="w", pady=(1, 0))
        tk.Label(
            left,
            text="把每一次 ÷ 基数 和 × 基数 摊开来看，让结果有迹可循。",
            font=(self.sans, 10),
            fg="#B9CCD4",
            bg=HEADER,
        ).pack(anchor="w", pady=(2, 0))

        right = tk.Frame(header, bg=HEADER)
        right.pack(side="right", padx=28)
        badges = ("2–16 进制", "整数 + 小数 + 负数", "逐步验算")
        for index, text in enumerate(badges):
            tk.Label(
                right,
                text=text,
                font=(self.sans, 9, "bold"),
                fg="#E7F4F1" if index == 2 else "#D7E6EB",
                bg="#1D4557",
                padx=11,
                pady=6,
            ).pack(side="left", padx=(0 if index == 0 else 7, 0))

    def _build_footer(self) -> None:
        footer = tk.Frame(self.root, bg=BG)
        footer.pack(side="bottom", fill="x", padx=24, pady=(0, 6))
        tk.Label(
            footer,
            text="本地运行  ·  Python 标准库  ·  无需联网",
            font=(self.sans, 8),
            fg="#7A858A",
            bg=BG,
        ).pack(side="left")
        tk.Label(
            footer,
            text="快捷键：← / → 翻步  ·  空格 播放/暂停  ·  Home / End 首尾",
            font=(self.sans, 8),
            fg="#7A858A",
            bg=BG,
        ).pack(side="right")

    def _card(self, parent: tk.Misc, **kwargs: object) -> tk.Frame:
        return tk.Frame(
            parent,
            bg=CARD,
            highlightbackground=LINE,
            highlightthickness=1,
            bd=0,
            **kwargs,
        )

    def _build_left_card(self) -> None:
        self.left_card = self._card(self.content, width=350)
        self.left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.left_card.grid_propagate(False)
        pad = 20

        tk.Label(
            self.left_card,
            text="01  输入与设置",
            font=(self.sans, 9, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).pack(anchor="w", padx=pad, pady=(12, 2))
        tk.Label(
            self.left_card,
            text="给出一个数，选好方向",
            font=(self.sans, 15, "bold"),
            fg=INK,
            bg=CARD,
        ).pack(anchor="w", padx=pad)
        tk.Label(
            self.left_card,
            text="输入数值，选择进制，开始演示。",
            font=(self.sans, 9),
            fg=MUTED,
            bg=CARD,
            justify="left",
            wraplength=302,
        ).pack(anchor="w", padx=pad, pady=(3, 8))

        bases = [base_label(b) for b in range(2, 17)]
        base_row = tk.Frame(self.left_card, bg=CARD)
        base_row.pack(fill="x", padx=pad, pady=(0, 6))
        base_row.grid_columnconfigure(0, weight=1, uniform="base")
        base_row.grid_columnconfigure(2, weight=1, uniform="base")

        source_col = tk.Frame(base_row, bg=CARD)
        source_col.grid(row=0, column=0, sticky="ew")
        tk.Label(
            source_col,
            text="源进制",
            font=(self.sans, 8, "bold"),
            fg=MUTED,
            bg=CARD,
        ).pack(anchor="w", pady=(0, 3))
        self.source_combo = ttk.Combobox(
            source_col,
            textvariable=self.source_var,
            values=bases,
            state="readonly",
            width=12,
        )
        self.source_combo.pack(fill="x")

        tk.Label(
            base_row,
            text="→",
            font=(self.sans, 15, "bold"),
            fg="#8A959A",
            bg=CARD,
        ).grid(row=0, column=1, padx=7, pady=(17, 0))

        target_col = tk.Frame(base_row, bg=CARD)
        target_col.grid(row=0, column=2, sticky="ew")
        tk.Label(
            target_col,
            text="目标进制",
            font=(self.sans, 8, "bold"),
            fg=MUTED,
            bg=CARD,
        ).pack(anchor="w", pady=(0, 3))
        self.target_combo = ttk.Combobox(
            target_col,
            textvariable=self.target_var,
            values=bases,
            state="readonly",
            width=12,
        )
        self.target_combo.pack(fill="x")

        tk.Label(
            self.left_card,
            text="待转换的数  ·  最多 32 位数字",
            font=(self.sans, 8, "bold"),
            fg=MUTED,
            bg=CARD,
        ).pack(anchor="w", padx=pad, pady=(4, 3))
        self.input_entry = ttk.Entry(
            self.left_card,
            textvariable=self.input_var,
            style="Input.TEntry",
        )
        self.input_entry.pack(fill="x", padx=pad)

        self.error_container = tk.Frame(self.left_card, bg=CARD, height=0)
        self.error_container.pack(fill="x", padx=pad)
        self.error_frame = tk.Frame(
            self.error_container,
            bg=DANGER_BG,
            highlightbackground="#F1BDB7",
            highlightthickness=1,
        )
        tk.Label(
            self.error_frame,
            textvariable=self.error_var,
            font=(self.sans, 9),
            fg=DANGER,
            bg=DANGER_BG,
            justify="left",
            wraplength=286,
        ).pack(anchor="w", padx=10, pady=8)

        precision_row = tk.Frame(self.left_card, bg=CARD)
        precision_row.pack(fill="x", padx=pad, pady=(9, 9))
        tk.Label(
            precision_row,
            text="小数最大位数（1–20）",
            font=(self.sans, 9),
            fg="#42545E",
            bg=CARD,
        ).pack(side="left")
        self.precision_spin = ttk.Spinbox(
            precision_row,
            from_=1,
            to=20,
            increment=1,
            width=5,
            justify="center",
            textvariable=self.precision_var,
            style="Precision.TSpinbox",
            command=self._on_setting_change,
        )
        self.precision_spin.pack(side="right")
        self.precision_spin.bind("<Return>", self._on_spin_return)
        self.precision_spin.bind("<FocusOut>", self._on_spin_return)

        action_row = tk.Frame(self.left_card, bg=CARD)
        action_row.pack(fill="x", padx=pad)
        self.convert_button = ttk.Button(
            action_row,
            text="开始演示",
            style="Primary.TButton",
            command=self.convert_now,
        )
        self.convert_button.pack(side="left", fill="x", expand=True)
        self.clear_button = ttk.Button(
            action_row,
            text="清空",
            style="Nav.TButton",
            command=self.clear_input,
        )
        self.clear_button.pack(side="left", padx=(8, 0))

        tk.Label(
            self.left_card,
            text="快速示例",
            font=(self.sans, 8, "bold"),
            fg=MUTED,
            bg=CARD,
        ).pack(anchor="w", padx=pad, pady=(12, 4))
        example_grid = tk.Frame(self.left_card, bg=CARD)
        example_grid.pack(fill="x", padx=pad)
        example_grid.grid_columnconfigure(0, weight=1, uniform="examples")
        example_grid.grid_columnconfigure(1, weight=1, uniform="examples")
        for index, (key, (label, *_rest)) in enumerate(EXAMPLES.items()):
            button = ttk.Button(
                example_grid,
                text=label,
                style="Example.TButton",
                command=lambda k=key: self.load_example(k),
            )
            button.grid(
                row=index // 2,
                column=index % 2,
                sticky="ew",
                padx=(0 if index % 2 == 0 else 4, 0 if index % 2 == 1 else 4),
                pady=3,
            )

        scope = tk.Frame(
            self.left_card,
            bg=SOFT,
            highlightbackground="#E7E1D5",
            highlightthickness=1,
        )
        self.scope_frame = scope
        scope.pack(fill="x", padx=pad, pady=(10, 12))
        tk.Label(
            scope,
            text="演示范围",
            font=(self.sans, 9, "bold"),
            fg=INK,
            bg=SOFT,
        ).pack(anchor="w", padx=12, pady=(7, 2))
        scope_text = (
            "范围：2–16 进制 · 负数 · A–F · 32 位内\n"
            "精度：小数上限 20 位，超出即近似"
        )
        tk.Label(
            scope,
            text=scope_text,
            font=(self.sans, 8),
            fg="#52626B",
            bg=SOFT,
            justify="left",
            wraplength=280,
        ).pack(anchor="w", padx=12, pady=(0, 8))

    def _build_center_card(self) -> None:
        self.center_card = self._card(self.content)
        self.center_card.grid(row=0, column=1, sticky="nsew", padx=0)
        pad = 20
        self.center_inner = tk.Frame(self.center_card, bg=CARD)
        self.center_inner.pack(fill="both", expand=True, padx=pad, pady=(12, 12))

        tk.Label(
            self.center_inner,
            text="02  分步演算",
            font=(self.sans, 9, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).pack(anchor="w", pady=(0, 2))
        tk.Label(
            self.center_inner,
            text="每一步，都有据可查",
            font=(self.sans, 15, "bold"),
            fg=INK,
            bg=CARD,
        ).pack(anchor="w")
        tk.Label(
            self.center_inner,
            text="像老师板书一样，把商、余数与取整过程依次摊开。",
            font=(self.sans, 9),
            fg=MUTED,
            bg=CARD,
        ).pack(anchor="w", pady=(2, 8))

        stage_row = tk.Frame(self.center_inner, bg=CARD)
        stage_row.pack(fill="x", pady=(0, 8))
        self.stage_pills: dict[str, tk.Label] = {}
        for index, stage in enumerate(STAGES):
            stage_row.grid_columnconfigure(index, weight=1, uniform="stage")
            pill = tk.Label(
                stage_row,
                text="",
                font=(self.sans, 8, "bold"),
                fg="#7A858B",
                bg="#F5F1E8",
                padx=3,
                pady=5,
                justify="center",
            )
            pill.grid(
                row=0,
                column=index,
                sticky="ew",
                padx=(0 if index == 0 else 3, 0 if index == len(STAGES) - 1 else 3),
            )
            self.stage_pills[stage] = pill

        progress_row = tk.Frame(self.center_inner, bg=CARD)
        progress_row.pack(fill="x", pady=(0, 4))
        tk.Label(
            progress_row,
            textvariable=self.step_counter_var,
            font=(self.sans, 9, "bold"),
            fg=INK,
            bg=CARD,
        ).pack(side="left")
        tk.Label(
            progress_row,
            textvariable=self.progress_percent_var,
            font=(self.mono, 9, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).pack(side="right")
        self.progress_bar = ttk.Progressbar(
            self.center_inner,
            style="Steps.Horizontal.TProgressbar",
            mode="determinate",
            maximum=1,
            variable=self.progress_value,
        )
        self.progress_bar.pack(fill="x", pady=(0, 9))

        self.formula_panel = tk.Frame(
            self.center_inner,
            bg=NEUTRAL_STYLE["bg"],
            highlightbackground=NEUTRAL_STYLE["border"],
            highlightcolor=NEUTRAL_STYLE["border"],
            highlightthickness=1,
        )
        self.formula_panel.pack(fill="x", pady=(0, 8))
        self.formula_inner = tk.Frame(self.formula_panel, bg=NEUTRAL_STYLE["bg"])
        self.formula_inner.pack(fill="x", padx=16, pady=11)
        self.formula_header = tk.Frame(self.formula_inner, bg=NEUTRAL_STYLE["bg"])
        self.formula_header.pack(fill="x", pady=(0, 6))
        self.step_title_label = tk.Label(
            self.formula_header,
            textvariable=self.step_title_var,
            font=(self.sans, 11, "bold"),
            fg=NEUTRAL_STYLE["accent"],
            bg=NEUTRAL_STYLE["bg"],
        )
        self.step_title_label.pack(side="left")
        self.stage_badge = tk.Label(
            self.formula_header,
            textvariable=self.stage_name_var,
            font=(self.sans, 8, "bold"),
            fg="#FFFFFF",
            bg=NEUTRAL_STYLE["accent"],
            padx=8,
            pady=3,
        )
        self.stage_badge.pack(side="right")
        self.expression_label = tk.Label(
            self.formula_inner,
            textvariable=self.expression_var,
            font=(self.mono, 17, "bold"),
            fg=INK,
            bg=NEUTRAL_STYLE["bg"],
            justify="left",
            anchor="w",
            wraplength=470,
        )
        self.expression_label.pack(fill="x", pady=(0, 6))
        self.explanation_label = tk.Label(
            self.formula_inner,
            textvariable=self.explanation_var,
            font=(self.sans, 9),
            fg="#3C4F5A",
            bg=NEUTRAL_STYLE["bg"],
            justify="left",
            anchor="w",
            wraplength=470,
        )
        self.explanation_label.pack(fill="x")
        self.expression_label.bind("<Configure>", self._on_wrap_label)
        self.explanation_label.bind("<Configure>", self._on_wrap_label)

        controls = tk.Frame(self.center_inner, bg=CARD)
        controls.pack(side="bottom", fill="x", pady=(6, 0))
        for col in range(4):
            controls.grid_columnconfigure(col, weight=1, uniform="controls")
        self.go_previous_button = ttk.Button(
            controls,
            text="← 上一步",
            style="Nav.TButton",
            command=self.go_previous,
        )
        self.go_next_button = ttk.Button(
            controls,
            text="下一步 →",
            style="Primary.TButton",
            command=self.go_next,
        )
        self.play_button = ttk.Button(
            controls,
            textvariable=self.play_button_var,
            style="Nav.TButton",
            command=self.toggle_play,
        )
        self.reset_button = ttk.Button(
            controls,
            text="重置",
            style="Nav.TButton",
            command=self.reset_steps,
        )
        for col, button in enumerate(
            (
                self.go_previous_button,
                self.go_next_button,
                self.play_button,
                self.reset_button,
            )
        ):
            button.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 3, 0))

        self.board_container = tk.Frame(self.center_inner, bg=CARD)
        self.board_container.pack(fill="both", expand=True, pady=(2, 4))

    def _build_right_card(self) -> None:
        self.right_card = self._card(self.content, width=350)
        self.right_card.grid(row=0, column=2, sticky="nsew", padx=(12, 0))
        self.right_card.grid_propagate(False)
        pad = 20

        tk.Label(
            self.right_card,
            text="03  结果与验算",
            font=(self.sans, 9, "bold"),
            fg=ACCENT,
            bg=CARD,
        ).pack(anchor="w", padx=pad, pady=(12, 2))
        tk.Label(
            self.right_card,
            text="答案与每一步对得上",
            font=(self.sans, 15, "bold"),
            fg=INK,
            bg=CARD,
        ).pack(anchor="w", padx=pad)
        tk.Label(
            self.right_card,
            text="转换结果",
            font=(self.sans, 8, "bold"),
            fg=MUTED,
            bg=CARD,
        ).pack(anchor="w", padx=pad, pady=(10, 0))
        self.result_label = tk.Label(
            self.right_card,
            textvariable=self.result_var,
            font=(self.mono, 26, "bold"),
            fg=INK,
            bg=CARD,
            justify="left",
            anchor="w",
            wraplength=294,
        )
        self.result_label.pack(anchor="w", padx=pad, pady=(0, 1))

        self.truncated_container = tk.Frame(self.right_card, bg=CARD)
        self.truncated_container.pack(fill="x", padx=pad)
        self.truncated_label = tk.Label(
            self.truncated_container,
            textvariable=self.truncated_var,
            font=(self.sans, 8, "bold"),
            fg=AMBER,
            bg=AMBER_BG,
            justify="left",
            anchor="w",
            wraplength=286,
            padx=9,
            pady=6,
        )

        self.direction_label = tk.Label(
            self.right_card,
            textvariable=self.direction_var,
            font=(self.sans, 9),
            fg="#53626A",
            bg=CARD,
            justify="left",
            anchor="w",
            wraplength=300,
        )
        self.direction_label.pack(anchor="w", padx=pad, pady=(4, 8))

        stats = tk.Frame(self.right_card, bg=CARD)
        stats.pack(fill="x", padx=pad)
        for col in range(3):
            stats.grid_columnconfigure(col, weight=1, uniform="stats")
        for col, (caption, variable) in enumerate(
            (
                ("整数位", self.integer_count_var),
                ("小数位", self.fraction_count_var),
                ("总步数", self.total_steps_var),
            )
        ):
            box = tk.Frame(stats, bg=SOFT)
            box.grid(
                row=0,
                column=col,
                sticky="ew",
                padx=(0 if col == 0 else 4, 0 if col == 2 else 4),
            )
            tk.Label(
                box,
                textvariable=variable,
                font=(self.mono, 16, "bold"),
                fg=INK,
                bg=SOFT,
            ).pack(pady=(6, 0))
            tk.Label(
                box,
                text=caption,
                font=(self.sans, 8),
                fg=MUTED,
                bg=SOFT,
            ).pack(pady=(0, 6))

        self.verify_panel = tk.Frame(
            self.right_card,
            bg=SOFT,
            highlightbackground="#E7E1D5",
            highlightthickness=1,
        )
        self.verify_panel.pack(fill="x", padx=pad, pady=(10, 0))
        self.verify_title_label = tk.Label(
            self.verify_panel,
            text="按权展开验算",
            font=(self.sans, 8, "bold"),
            fg=MUTED,
            bg=SOFT,
        )
        self.verify_title_label.pack(anchor="w", padx=12, pady=(8, 1))
        self.verify_status_label = tk.Label(
            self.verify_panel,
            textvariable=self.verify_status_var,
            font=(self.sans, 11, "bold"),
            fg=INK,
            bg=SOFT,
            justify="left",
            anchor="w",
            wraplength=276,
        )
        self.verify_status_label.pack(anchor="w", padx=12)
        self.verify_detail_label = tk.Label(
            self.verify_panel,
            textvariable=self.verify_detail_var,
            font=(self.sans, 9),
            fg="#4E5D65",
            bg=SOFT,
            justify="left",
            anchor="w",
            wraplength=276,
        )
        self.verify_detail_label.pack(anchor="w", padx=12, pady=(2, 8))

        legend = tk.Frame(self.right_card, bg=CARD)
        legend.pack(fill="x", padx=pad, pady=(9, 0))
        tk.Label(
            legend,
            text="颜色",
            font=(self.sans, 8, "bold"),
            fg=MUTED,
            bg=CARD,
        ).pack(side="left")
        short_labels = {"integer": "整数取余", "fraction": "小数取整", "verify": "按权验算"}
        for stage in STAGES:
            tk.Label(
                legend,
                text="■",
                font=(self.sans, 8),
                fg=STAGE_STYLE[stage]["accent"],
                bg=CARD,
            ).pack(side="left", padx=(8, 1))
            tk.Label(
                legend,
                text=short_labels[stage],
                font=(self.sans, 8),
                fg="#485962",
                bg=CARD,
            ).pack(side="left")

        tk.Label(
            self.right_card,
            text="口诀：整数余数从下往上读，小数位从上往下读。",
            font=(self.sans, 8),
            fg="#0C6B61",
            bg=CARD,
            justify="left",
            anchor="w",
            wraplength=300,
        ).pack(anchor="w", padx=pad, pady=(8, 0))

    # ------------------------------------------------------------------ events
    def _bind_events(self) -> None:
        self.input_entry.bind("<Return>", lambda _event: self.convert_now())
        self.source_combo.bind("<<ComboboxSelected>>", self._on_setting_change)
        self.target_combo.bind("<<ComboboxSelected>>", self._on_setting_change)
        self.right_card.bind("<Configure>", self._on_right_resize)
        self.root.bind("<Left>", self._on_left_key)
        self.root.bind("<Right>", self._on_right_key)
        self.root.bind("<space>", self._on_space_key)
        self.root.bind("<Home>", self._on_home_key)
        self.root.bind("<End>", self._on_end_key)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _on_wrap_label(self, event: tk.Event) -> None:
        width = max(260, event.width - 6)
        try:
            current = int(event.widget.cget("wraplength"))
        except (tk.TclError, ValueError):
            current = -1
        if current != width:
            event.widget.configure(wraplength=width)

    def _on_right_resize(self, event: tk.Event) -> None:
        width = max(230, event.width - 48)
        self.result_label.configure(wraplength=width)
        self.direction_label.configure(wraplength=width)
        self.verify_detail_label.configure(wraplength=max(230, width - 22))
        self.verify_status_label.configure(wraplength=max(230, width - 22))

    def _on_left_key(self, event: tk.Event) -> str | None:
        if self._is_text_widget(event.widget):
            return None
        self.go_previous()
        return "break"

    def _on_right_key(self, event: tk.Event) -> str | None:
        if self._is_text_widget(event.widget):
            return None
        self.go_next()
        return "break"

    def _on_space_key(self, event: tk.Event) -> str | None:
        if self._is_text_widget(event.widget) or event.widget.winfo_class() == "TButton":
            return None
        self.toggle_play()
        return "break"

    def _on_home_key(self, event: tk.Event) -> str | None:
        if self._is_text_widget(event.widget):
            return None
        self.go_first()
        return "break"

    def _on_end_key(self, event: tk.Event) -> str | None:
        if self._is_text_widget(event.widget):
            return None
        self.go_last()
        return "break"

    @staticmethod
    def _is_text_widget(widget: tk.Misc) -> bool:
        return widget.winfo_class() in {
            "Entry",
            "TEntry",
            "TCombobox",
            "TSpinbox",
            "Spinbox",
            "Text",
        }

    def _on_setting_change(self, _event: tk.Event | None = None) -> None:
        if self._ready:
            self.convert_now()

    def _on_spin_return(self, _event: tk.Event | None = None) -> None:
        if self._ready and self.input_var.get().strip():
            self.convert_now()

    # --------------------------------------------------------------- commands
    def convert_now(self) -> bool:
        raw = self.input_var.get()
        try:
            source_base = parse_base_label(self.source_var.get())
            target_base = parse_base_label(self.target_var.get())
        except (ValueError, IndexError):
            return self.run_conversion(raw, 10, 2, self.precision_var.get())
        return self.run_conversion(
            raw, source_base, target_base, self.precision_var.get()
        )

    def run_conversion(
        self,
        raw: str,
        source_base: int,
        target_base: int,
        max_precision: object = DEFAULT_PRECISION,
    ) -> bool:
        self._stop_playback()
        self.input_var.set(raw)
        if isinstance(source_base, int) and 2 <= source_base <= 16:
            self.source_var.set(base_label(source_base))
        if isinstance(target_base, int) and 2 <= target_base <= 16:
            self.target_var.set(base_label(target_base))
        self.precision_var.set(str(max_precision))

        precision_arg = _coerce_precision(max_precision)
        try:
            result = convert(raw, source_base, target_base, precision_arg)
        except ConversionError as error:
            self._show_error(error)
            return False

        self.current_result = result
        self.last_error = None
        self.state = StepState(len(result.steps))
        self.error_var.set("")
        self.error_frame.pack_forget()
        self._show_scope()
        self._populate_result_summary(result)
        self._refresh_step_view()
        return True

    def load_example(self, key: str) -> None:
        _label, raw, source_base, target_base, precision = EXAMPLES[key]
        self.run_conversion(raw, source_base, target_base, precision)

    def clear_input(self) -> None:
        self._stop_playback()
        self.input_var.set("")
        self.current_result = None
        self.state = None
        self.last_error = None
        self.error_var.set("")
        self.error_frame.pack_forget()
        self._show_scope()
        self._reset_display(
            headline="等待输入",
            expression="输入一个数，点击“开始演示”",
            explanation="支持整数、小数、负数，以及含 A–F 的 11–16 进制数字。",
        )
        self.input_entry.focus_set()

    def go_next(self) -> bool:
        if self.state is None:
            return False
        self._stop_playback()
        moved = self.state.next()
        if moved:
            self._refresh_step_view()
        return moved

    def go_previous(self) -> bool:
        if self.state is None:
            return False
        self._stop_playback()
        moved = self.state.previous()
        if moved:
            self._refresh_step_view()
        return moved

    def go_first(self) -> bool:
        if self.state is None:
            return False
        self._stop_playback()
        moved = not self.state.is_first
        self.state.reset()
        if moved:
            self._refresh_step_view()
        return moved

    def go_last(self) -> bool:
        if self.state is None:
            return False
        self._stop_playback()
        moved = not self.state.is_last
        self.state.go_to(self.state.total_steps - 1)
        if moved:
            self._refresh_step_view()
        return moved

    def reset_steps(self) -> bool:
        if self.state is None:
            return False
        self._stop_playback()
        moved = not self.state.is_first
        self.state.reset()
        if moved:
            self._refresh_step_view()
        return moved

    def toggle_play(self) -> None:
        if self.state is None:
            return
        if self.is_playing:
            self._stop_playback()
            return
        if self.state.is_last:
            self.state.reset()
            self._refresh_step_view()
        self.is_playing = True
        self.play_button_var.set("暂停")
        self._play_job = self.root.after(900, self._playback_tick)

    def close(self) -> None:
        self._stop_playback()
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    # ------------------------------------------------------------------ render
    def _populate_result_summary(self, result: ConversionResult) -> None:
        self.result_var.set(result.display_result)
        self._set_result_font(result.display_result)
        self.direction_var.set(
            f"{base_label(result.source_base)} {result.normalized_input}"
            f"   →   {base_name(result.target_base)}"
        )
        self.integer_count_var.set(str(len(result.integer_digits)))
        self.fraction_count_var.set(str(len(result.fractional_digits)))
        self.total_steps_var.set(str(len(result.steps)))

        if result.truncated:
            self.truncated_var.set(
                f"≈ 近似结果：小数位达到上限 {result.max_precision} 位"
            )
            self.truncated_label.pack(fill="x")
        else:
            self.truncated_var.set("")
            self.truncated_label.pack_forget()

        summary = result.verification_steps[-1]
        total = format_fraction(summary.meta["total"])
        magnitude = format_fraction(result.magnitude)
        if summary.meta["exact"]:
            self.verify_status_var.set("✓ 验算通过")
            detail = f"与原数精确一致：按权展开求和 = {total}，等于原数绝对值 {magnitude}。"
            if result.is_negative:
                detail += "结果已保留负号。"
            self._set_verify_palette("ok")
        else:
            difference = format_fraction(summary.meta["difference"])
            self.verify_status_var.set("≈ 近似结果")
            detail = (
                f"达到精度上限：按权展开求和 = {total}，与原数绝对值 {magnitude} "
                f"相差 {difference}。"
            )
            self._set_verify_palette("approx")
        self.verify_detail_var.set(detail)

    def _set_result_font(self, text: str) -> None:
        length = len(text)
        if length <= 8:
            size = 26
        elif length <= 11:
            size = 22
        elif length <= 15:
            size = 19
        elif length <= 22:
            size = 16
        else:
            size = 13
        self.result_label.configure(font=(self.mono, size, "bold"))

    def _show_scope(self) -> None:
        if not self.scope_frame.winfo_manager():
            self.scope_frame.pack(fill="x", padx=20, pady=(10, 12))

    def _hide_scope(self) -> None:
        if self.scope_frame.winfo_manager():
            self.scope_frame.pack_forget()

    def _set_verify_palette(self, kind: str) -> None:
        if kind == "ok":
            bg, border, accent, detail = MINT_BG, "#B9E0D3", "#0C6B61", "#34545B"
        elif kind == "approx":
            bg, border, accent, detail = AMBER_BG, "#EED3A6", AMBER, "#6C4A21"
        else:
            bg, border, accent, detail = SOFT, "#E7E1D5", MUTED, "#4E5D65"
        self.verify_panel.configure(bg=bg, highlightbackground=border)
        self.verify_title_label.configure(bg=bg)
        self.verify_status_label.configure(bg=bg, fg=accent)
        self.verify_detail_label.configure(bg=bg, fg=detail)

    def _refresh_step_view(self) -> None:
        result = self.current_result
        state = self.state
        if result is None or state is None:
            return
        steps = result.steps
        step = steps[state.index]
        self.step_counter_var.set(state.progress_text)
        self.progress_percent_var.set(f"{round(state.progress * 100)}%")
        self.progress_bar.configure(maximum=state.total_steps)
        self.progress_value.set(state.current_step_number)
        self.step_title_var.set(step.title)
        self.stage_name_var.set(STAGE_SHORT[step.stage])
        self.expression_var.set(display_expression(step.expression))
        self.explanation_var.set(step.explanation)
        self._apply_stage_palette(step.stage)
        self._update_stage_pills(result, active_stage=step.stage)

        local_index = self._local_step_index(result, state.index)
        self._render_board(result, step, local_index)
        self._refresh_controls()

    def _local_step_index(self, result: ConversionResult, index: int) -> int:
        integer_count = len(result.integer_steps)
        if index < integer_count:
            return index
        index -= integer_count
        fraction_count = len(result.fraction_steps)
        if index < fraction_count:
            return index
        return index - fraction_count

    def _apply_stage_palette(self, stage: str | None) -> None:
        palette = STAGE_STYLE.get(stage, NEUTRAL_STYLE) if stage else NEUTRAL_STYLE
        self.formula_panel.configure(
            bg=palette["bg"],
            highlightbackground=palette["border"],
            highlightcolor=palette["border"],
        )
        for widget in (
            self.formula_inner,
            self.formula_header,
            self.step_title_label,
            self.expression_label,
            self.explanation_label,
        ):
            widget.configure(bg=palette["bg"])
        self.step_title_label.configure(fg=palette["accent"])
        self.stage_badge.configure(bg=palette["accent"], fg="#FFFFFF")

    def _update_stage_pills(
        self, result: ConversionResult | None, active_stage: str | None
    ) -> None:
        titles = {
            "integer": "① 整数部分",
            "fraction": "② 小数部分",
            "verify": "③ 按权展开",
        }
        counts = {
            "integer": len(result.integer_steps) if result else None,
            "fraction": len(result.fraction_steps) if result else None,
            "verify": len(result.verification_steps) if result else None,
        }
        for stage in STAGES:
            count = counts[stage]
            subtitles = {
                "integer": "除基取余",
                "fraction": "乘基取整",
                "verify": "验算",
            }
            subtitle = subtitles[stage]
            if count is not None:
                subtitle += f" · {count} 步"
            self.stage_pills[stage].configure(
                text=f"{titles[stage]}\n{subtitle}"
            )
            if active_stage == stage:
                self.stage_pills[stage].configure(
                    bg=STAGE_STYLE[stage]["accent"], fg="#FFFFFF"
                )
            else:
                self.stage_pills[stage].configure(bg="#F5F1E8", fg="#7A858B")

    def _render_board(
        self, result: ConversionResult, step: Step, local_index: int
    ) -> None:
        for child in self.board_container.winfo_children():
            child.destroy()

        if step.stage == "integer":
            collected = [
                item.meta["digit"] for item in result.integer_steps[: local_index + 1]
            ]
            self._board_title(
                f"{step.title}  ·  余数暂存（从低到高）",
                STAGE_STYLE["integer"]["accent"],
            )
            self._build_digit_chips(
                collected,
                STAGE_STYLE["integer"]["accent"],
                STAGE_STYLE["integer"]["bg"],
            )
            tail = "从下往上读取：全部除完后，把余数从右向左逆序排列。"
            if local_index == len(result.integer_steps) - 1:
                tail = f"整数部分读取完成：{''.join(result.integer_digits)}"
            tk.Label(
                self.board_container,
                text=tail,
                font=(self.sans, 9, "bold" if "完成" in tail else "normal"),
                fg=STAGE_STYLE["integer"]["accent"] if "完成" in tail else MUTED,
                bg=CARD,
                justify="left",
                anchor="w",
                wraplength=500,
            ).pack(fill="x", pady=(5, 0))
            return

        if step.stage == "fraction":
            collected = [
                item.meta["digit"] for item in result.fraction_steps[: local_index + 1]
            ]
            self._board_title(
                f"{step.title}  ·  小数位暂存（从左到右）",
                STAGE_STYLE["fraction"]["accent"],
            )
            self._build_digit_chips(
                collected,
                STAGE_STYLE["fraction"]["accent"],
                STAGE_STYLE["fraction"]["bg"],
            )
            tail = "按产生顺序从左向右排列；每一位都是上一步乘积的整数部分。"
            if local_index == len(result.fraction_steps) - 1:
                if result.truncated:
                    tail = "已达精度上限：小数位到此截断，因此最终结果只是近似值。"
                else:
                    tail = "余下小数部分为 0：小数部分读取完成，结果为精确值。"
            tk.Label(
                self.board_container,
                text=tail,
                font=(self.sans, 9),
                fg=MUTED,
                bg=CARD,
                justify="left",
                anchor="w",
                wraplength=500,
            ).pack(fill="x", pady=(5, 0))
            return

        # verify stage
        self._board_title("按权展开  ·  位权项累计", STAGE_STYLE["verify"]["accent"])
        if step.kind == "verify_sum":
            label_text = "最终合计"
            value_text = format_fraction(step.meta["total"])
            hint = (
                "各位贡献相加的结果就是验算值；它应与原数的绝对值一致。"
                if not step.meta["truncated"]
                else "各位贡献相加得到当前结果的按权展开值；截断近似时它与原数会有差值。"
            )
        else:
            label_text = f"累计到“{step.title}”"
            value_text = format_fraction(step.meta["accumulated"])
            hint = f"当前项：{step.expression}"
        self._build_total_chip(label_text, value_text)
        tk.Label(
            self.board_container,
            text=hint,
            font=(self.sans, 9),
            fg=MUTED,
            bg=CARD,
            justify="left",
            anchor="w",
            wraplength=500,
        ).pack(fill="x", pady=(5, 0))

    def _board_title(self, text: str, accent: str) -> None:
        row = tk.Frame(self.board_container, bg=CARD)
        row.pack(fill="x", pady=(4, 6))
        tk.Label(row, text="  ", bg=accent).pack(side="left", ipadx=3, ipady=6)
        tk.Label(
            row,
            text=text,
            font=(self.sans, 9, "bold"),
            fg="#42545E",
            bg=CARD,
        ).pack(side="left", padx=(8, 0))

    def _build_digit_chips(self, digits: list[str], accent: str, tint: str) -> None:
        grid = tk.Frame(self.board_container, bg=CARD)
        grid.pack(anchor="w")
        for index, digit in enumerate(digits):
            row, col = divmod(index, 14)
            active = index == len(digits) - 1
            chip = tk.Label(
                grid,
                text=digit,
                font=(self.mono, 15, "bold"),
                width=2,
                bg=accent if active else tint,
                fg="#FFFFFF" if active else INK,
                padx=3,
                pady=5,
            )
            chip.grid(row=row, column=col, padx=3, pady=3)

    def _build_total_chip(self, label_text: str, value_text: str) -> None:
        box = tk.Frame(
            self.board_container,
            bg=STAGE_STYLE["verify"]["bg"],
            highlightbackground=STAGE_STYLE["verify"]["border"],
            highlightthickness=1,
        )
        box.pack(anchor="w", fill="x")
        tk.Label(
            box,
            text=label_text,
            font=(self.sans, 9, "bold"),
            fg=VIOLET,
            bg=STAGE_STYLE["verify"]["bg"],
        ).pack(anchor="w", padx=14, pady=(9, 0))
        tk.Label(
            box,
            text=value_text,
            font=(self.mono, 21, "bold"),
            fg=INK,
            bg=STAGE_STYLE["verify"]["bg"],
            justify="left",
            anchor="w",
            wraplength=470,
        ).pack(anchor="w", padx=14, pady=(0, 11))

    def _refresh_controls(self) -> None:
        result = self.current_result
        state = self.state
        if result is None or state is None:
            for button in (
                self.go_previous_button,
                self.go_next_button,
                self.play_button,
                self.reset_button,
            ):
                button.state(["disabled"])
            return
        self.go_previous_button.state(["disabled"] if state.is_first else ["!disabled"])
        self.go_next_button.state(["disabled"] if state.is_last else ["!disabled"])
        self.play_button.state(["!disabled"])
        self.reset_button.state(["!disabled"])

    def _show_error(self, error: ConversionError) -> None:
        self.current_result = None
        self.state = None
        self.last_error = error
        self.error_var.set(error.message)
        self.error_frame.pack(fill="x", pady=(8, 0))
        self._hide_scope()
        self._reset_display(
            headline="请修正左侧输入",
            expression="输入校验未通过",
            explanation=error.message,
            stage_badge="输入有误",
        )

    def _reset_display(
        self,
        headline: str,
        expression: str,
        explanation: str,
        stage_badge: str = "步骤演示",
    ) -> None:
        self._apply_stage_palette(None)
        self._update_stage_pills(None, active_stage=None)
        self.stage_name_var.set(stage_badge)
        self.step_counter_var.set("等待输入")
        self.progress_percent_var.set("0%")
        self.progress_bar.configure(maximum=1)
        self.progress_value.set(0)
        self.step_title_var.set(headline)
        self.expression_var.set(expression)
        self.explanation_var.set(explanation)
        self.result_var.set("—")
        self.result_label.configure(font=(self.mono, 26, "bold"))
        self.truncated_var.set("")
        self.truncated_label.pack_forget()
        self.direction_var.set("—")
        self.integer_count_var.set("—")
        self.fraction_count_var.set("—")
        self.total_steps_var.set("—")
        self.verify_status_var.set("等待有效转换")
        self.verify_detail_var.set("输入通过校验后，这里会显示按权展开的验算结论。")
        self._set_verify_palette("idle")
        for child in self.board_container.winfo_children():
            child.destroy()
        empty = tk.Frame(
            self.board_container,
            bg=SOFT,
            highlightbackground="#E7E1D5",
            highlightthickness=1,
        )
        empty.pack(fill="both", expand=True)
        tk.Label(
            empty,
            text="演示轨迹会显示在这里",
            font=(self.sans, 11, "bold"),
            fg="#51636C",
            bg=SOFT,
        ).pack(anchor="w", padx=14, pady=(14, 3))
        tk.Label(
            empty,
            text="余数收集、小数位提取和位权累计会随步骤展开。",
            font=(self.sans, 9),
            fg=MUTED,
            bg=SOFT,
            justify="left",
            wraplength=450,
        ).pack(anchor="w", padx=14, pady=(0, 12))
        self._refresh_controls()

    # ------------------------------------------------------------------ timer
    def _playback_tick(self) -> None:
        self._play_job = None
        if not self.is_playing or self.state is None:
            return
        moved = self.state.next()
        if moved:
            self._refresh_step_view()
        if self.state.is_last:
            self._stop_playback()
            return
        self._play_job = self.root.after(950, self._playback_tick)

    def _stop_playback(self) -> None:
        if self._play_job is not None:
            try:
                self.root.after_cancel(self._play_job)
            except tk.TclError:
                pass
            self._play_job = None
        self.is_playing = False
        if hasattr(self, "play_button_var"):
            self.play_button_var.set("自动播放")
