"""Aba 'Apostas Sugeridas': define quantidade de jogos, posição do dial
(estatístico <-> aleatório) e gera os prognósticos; permite salvar em .txt."""
from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .. import database, generator, statistics_engine


class TabApostas(ttk.Frame):
    def __init__(self, master: tk.Misc):
        super().__init__(master, padding=16)
        self._rng = generator.make_rng()
        self._ultimas_apostas: list[list[int]] = []
        self._build()

    def _build(self) -> None:
        ttk.Label(
            self, text="Quantidade de jogos (aposta mínima, 6 dezenas cada):"
        ).grid(row=0, column=0, sticky="w")
        self.qtd_var = tk.IntVar(value=5)
        ttk.Spinbox(self, from_=1, to=200, textvariable=self.qtd_var, width=6).grid(
            row=0, column=1, sticky="w", padx=(8, 0)
        )

        ttk.Label(self, text="Estatístico").grid(row=1, column=0, sticky="e", pady=(16, 0))
        self.dial_var = tk.DoubleVar(value=0.0)
        self.dial_scale = ttk.Scale(
            self,
            from_=0.0,
            to=1.0,
            orient="horizontal",
            variable=self.dial_var,
            command=self._on_dial_change,
            length=260,
        )
        self.dial_scale.grid(row=1, column=1, sticky="we", pady=(16, 0))
        ttk.Label(self, text="Aleatório").grid(row=1, column=2, sticky="w", pady=(16, 0))

        self.dial_label_var = tk.StringVar()
        self._on_dial_change(None)
        ttk.Label(self, textvariable=self.dial_label_var, font=("", 9, "italic")).grid(
            row=2, column=0, columnspan=3, sticky="w"
        )

        ttk.Button(self, text="Gerar prognóstico", command=self._gerar).grid(
            row=3, column=0, sticky="w", pady=(16, 8)
        )
        ttk.Button(self, text="Salvar como .txt", command=self._salvar_txt).grid(
            row=3, column=1, sticky="w", pady=(16, 8)
        )

        self.resultado_text = tk.Text(self, height=18, width=70, wrap="none")
        self.resultado_text.grid(row=4, column=0, columnspan=3, sticky="nsew")
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.resultado_text.yview)
        scroll.grid(row=4, column=3, sticky="ns")
        self.resultado_text.config(yscrollcommand=scroll.set)

        self.columnconfigure(1, weight=1)
        self.rowconfigure(4, weight=1)

    def _on_dial_change(self, _event) -> None:
        valor = self.dial_var.get()
        pct_aleatorio = round(valor * 100)
        pct_estatistico = 100 - pct_aleatorio
        self.dial_label_var.set(
            f"Peso atual: {pct_estatistico}% estatístico / {pct_aleatorio}% aleatório"
        )

    def _gerar(self) -> None:
        concursos = database.get_all_concursos()
        if not concursos:
            messagebox.showwarning(
                "Atenção", "Carregue os resultados históricos antes de gerar prognósticos."
            )
            return

        try:
            quantidade = int(self.qtd_var.get())
            if quantidade < 1:
                raise ValueError
        except (tk.TclError, ValueError):
            messagebox.showerror("Erro", "Quantidade de jogos inválida.")
            return

        stat_weights = statistics_engine.compute_statistical_weights(concursos)
        dial = float(self.dial_var.get())
        apostas = generator.generate_bets(quantidade, stat_weights, dial, rng=self._rng)
        self._ultimas_apostas = apostas

        texto = generator.format_bets_as_text(apostas)
        self.resultado_text.delete("1.0", tk.END)
        self.resultado_text.insert(tk.END, texto)

    def _salvar_txt(self) -> None:
        if not self._ultimas_apostas:
            messagebox.showwarning("Atenção", "Gere um prognóstico antes de salvar.")
            return
        caminho = filedialog.asksaveasfilename(
            title="Salvar apostas sugeridas",
            defaultextension=".txt",
            filetypes=[("Arquivo de texto", "*.txt")],
            initialfile="apostas_megasena.txt",
        )
        if not caminho:
            return
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(generator.format_bets_as_text(self._ultimas_apostas))
        messagebox.showinfo("Sucesso", f"Apostas salvas em:\n{caminho}")
