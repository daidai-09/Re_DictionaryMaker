# -*- coding: utf-8 -*-
"""テーマ管理 (ウィジェットに「役割」を登録して一括適用)。"""
import tkinter as tk


class Themer:
    def __init__(self, colors):
        self.colors = colors
        self._items = []

    def register(self, widget, role):
        self._items.append((widget, role))
        self._apply(widget, role)
        return widget

    def set_colors(self, colors):
        self.colors = colors
        self.retheme()

    def retheme(self):
        alive = []
        for widget, role in self._items:
            try:
                if widget.winfo_exists():
                    self._apply(widget, role)
                    alive.append((widget, role))
            except tk.TclError:
                pass
        self._items = alive

    def _apply(self, w, role):
        c = self.colors
        if role == "frame":
            w.configure(bg=c["bg"])
        elif role == "label":
            w.configure(bg=c["bg"], fg=c["fg"])
        elif role == "dim":
            w.configure(bg=c["bg"], fg=c["fg_dim"])
        elif role == "accent_label":
            w.configure(bg=c["bg"], fg=c["accent_hover"])
        elif role == "labelframe":
            w.configure(bg=c["bg"], fg=c["fg_dim"])
        elif role == "paned":
            w.configure(bg=c["bg"])
        elif role in ("entry", "text"):
            w.configure(bg=c["input_bg"], fg=c["input_fg"], insertbackground=c["fg"])
        elif role == "detail":
            w.configure(bg=c["bg"], fg=c["fg"])
        elif role == "log":
            w.configure(bg=c["log_bg"], fg=c["fg"])
        elif role == "list":
            w.configure(bg=c["list_bg"], fg=c["list_fg"],
                        selectbackground=c["select_bg"], selectforeground=c["select_fg"])
        elif role == "button":
            w.configure(bg=c["btn_bg"], fg=c["fg"], activebackground=c["accent"],
                        activeforeground="#FFFFFF", disabledforeground=c["fg_dim"])
        elif role == "accent":
            w.configure(bg=c["accent"], fg="#FFFFFF", activebackground=c["accent_hover"],
                        activeforeground="#FFFFFF")
        elif role == "clear":
            w.configure(bg=c["clear_btn_bg"], fg=c["clear_btn_fg"])
        elif role == "danger":
            w.configure(bg="#CC0000", fg="#FFFFFF", activebackground="#EE2222",
                        activeforeground="#FFFFFF")
        elif role == "neutral":
            w.configure(bg=c["neutral_bg"], fg="#FFFFFF")
        elif role == "scale":
            w.configure(bg=c["bg"], fg=c["fg"], troughcolor=c["input_bg"], activebackground=c["accent"],
                        highlightthickness=0)
        elif role == "radio":
            w.configure(bg=c["bg"], fg=c["fg"], selectcolor=c["bg"], activebackground=c["bg"],
                        activeforeground=c["fg"], disabledforeground=c["fg_dim"])
        elif role == "menubutton":
            w.configure(bg=c["btn_bg"], fg=c["fg"], activebackground=c["accent"], activeforeground="#FFFFFF")
        elif role == "menu":
            w.configure(bg=c["input_bg"], fg=c["fg"], activebackground=c["accent"], activeforeground="#FFFFFF")
        elif role == "optionmenu":
            w.configure(bg=c["input_bg"], fg=c["fg"], activebackground=c["accent"],
                        activeforeground="#FFFFFF")
            w["menu"].configure(bg=c["input_bg"], fg=c["fg"])
        else:
            raise ValueError(f"unknown theme role: {role}")
