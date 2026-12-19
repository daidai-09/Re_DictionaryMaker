# -*- coding: utf-8 -*-
"""[リンク] にマウスを乗せたときの、小さなプレビュー表示。"""
import tkinter as tk


class HoverPreview:
    DELAY_MS = 350
    MAX_WIDTH = 360

    def __init__(self, root, get_colors, get_font):
        self.root = root
        self.get_colors = get_colors
        self.get_font = get_font
        self._job = None
        self._tip = None

    def schedule(self, x_root, y_root, builder):
        """builder() は (見出し, 本文) か None を返す。表示までの待ち時間の後に呼ばれる。"""
        self.cancel()
        self._job = self.root.after(self.DELAY_MS, lambda: self._show(x_root, y_root, builder))

    def cancel(self):
        if self._job is not None:
            try:
                self.root.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        self.hide()

    hide_all = cancel

    def hide(self):
        if self._tip is not None:
            try:
                self._tip.destroy()
            except tk.TclError:
                pass
            self._tip = None

    def _show(self, x_root, y_root, builder):
        self._job = None
        content = builder()
        if not content:
            return
        title, body = content
        c = self.get_colors()
        tip = tk.Toplevel(self.root)
        tip.overrideredirect(True)
        tip.attributes("-topmost", True)
        frame = tk.Frame(tip, bg=c["accent"], padx=1, pady=1)
        frame.pack()
        inner = tk.Frame(frame, bg=c["input_bg"], padx=8, pady=6)
        inner.pack()
        tk.Label(inner, text=title, bg=c["input_bg"], fg=c["fg"], font=self.get_font(11, True),
                 anchor="w", justify="left", wraplength=self.MAX_WIDTH).pack(anchor="w")
        if body:
            tk.Label(inner, text=body, bg=c["input_bg"], fg=c["input_fg"], font=self.get_font(10),
                     anchor="w", justify="left", wraplength=self.MAX_WIDTH).pack(anchor="w", pady=(4, 0))
        tip.update_idletasks()
        # 画面の外にはみ出さないように位置を調整 (マウスの少し右下)
        x, y = x_root + 14, y_root + 18
        x = min(x, max(0, self.root.winfo_screenwidth() - tip.winfo_reqwidth() - 8))
        y = min(y, max(0, self.root.winfo_screenheight() - tip.winfo_reqheight() - 8))
        tip.geometry(f"+{x}+{y}")
        self._tip = tip
