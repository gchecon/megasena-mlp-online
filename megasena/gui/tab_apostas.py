"""Aba 'Apostas Sugeridas': define quantidade de jogos, posição do dial
(estatístico <-> aleatório) e gera os prognósticos; permite salvar em .txt."""
from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .. import config, database, generator, statistics_engine


class TabApostas(ttk.Frame):
    def __init__(self, master: tk.Misc):
        super().__init__(master, padding=16)
        self._rng = generator.make_rng()
        self._ultimas_apostas: list[list[int]] = []
        self._freq = None
        self._atraso = None
        self._n_concursos = 0

        pesos = config.get_stat_weights()
        self._peso_atraso     = tk.IntVar(value=pesos["atraso"])
        self._peso_frequencia = tk.IntVar(value=pesos["frequencia"])
        self._peso_dezena     = tk.IntVar(value=pesos["dezena"])
        self._peso_bayesiano  = tk.IntVar(value=pesos["bayesiano"])

        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        # row 0 — quantidade
        ttk.Label(
            self, text="Quantidade de jogos (aposta mínima, 6 dezenas cada):"
        ).grid(row=0, column=0, sticky="w")
        self.qtd_var = tk.IntVar(value=5)
        ttk.Spinbox(self, from_=1, to=200, textvariable=self.qtd_var, width=6).grid(
            row=0, column=1, sticky="w", padx=(8, 0)
        )

        # row 1 — dial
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

        # row 2 — dial label
        self.dial_label_var = tk.StringVar()
        self._on_dial_change(None)
        ttk.Label(self, textvariable=self.dial_label_var, font=("", 9, "italic")).grid(
            row=2, column=0, columnspan=3, sticky="w"
        )

        # row 3 — pesos dos critérios estatísticos
        self._build_pesos_frame(row=3)

        # row 4 — botões
        ttk.Button(self, text="Gerar prognóstico", command=self._gerar).grid(
            row=4, column=0, sticky="w", pady=(12, 8)
        )
        ttk.Button(self, text="Salvar como .txt", command=self._salvar_txt).grid(
            row=4, column=1, sticky="w", pady=(12, 8)
        )

        # row 5 — área de resultado
        self.resultado_text = tk.Text(self, height=18, width=70, wrap="none")
        self.resultado_text.grid(row=5, column=0, columnspan=3, sticky="nsew")
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.resultado_text.yview)
        scroll.grid(row=5, column=3, sticky="ns")
        self.resultado_text.config(yscrollcommand=scroll.set)

        self.columnconfigure(1, weight=1)
        self.rowconfigure(5, weight=1)

    def _build_pesos_frame(self, row: int) -> None:
        frame = ttk.LabelFrame(self, text="Pesos dos critérios estatísticos", padding=8)
        frame.grid(row=row, column=0, columnspan=4, sticky="we", pady=(12, 0))

        campos = [
            ("Atraso:",      self._peso_atraso,     0, 0),
            ("Frequência:",  self._peso_frequencia, 0, 2),
            ("Dezena:",      self._peso_dezena,     1, 0),
            ("Bayesiano:",   self._peso_bayesiano,  1, 2),
        ]
        for label, var, r, c in campos:
            ttk.Label(frame, text=label).grid(row=r, column=c, sticky="e", padx=(8, 2))
            ttk.Spinbox(frame, from_=0, to=100, textvariable=var, width=5).grid(
                row=r, column=c + 1, sticky="w", padx=(0, 8)
            )

        ttk.Label(
            frame,
            text="(valores relativos — serão normalizados automaticamente)",
            font=("", 8, "italic"),
        ).grid(row=2, column=0, columnspan=3, sticky="w", padx=8, pady=(6, 0))

        ttk.Button(frame, text="Restaurar padrões", command=self._restaurar_pesos).grid(
            row=2, column=3, sticky="e", padx=8, pady=(6, 0)
        )

    # ------------------------------------------------------------------
    def _on_dial_change(self, _event) -> None:
        valor = self.dial_var.get()
        pct_aleatorio = round(valor * 100)
        pct_estatistico = 100 - pct_aleatorio
        self.dial_label_var.set(
            f"Peso atual: {pct_estatistico}% estatístico / {pct_aleatorio}% aleatório"
        )

    def _restaurar_pesos(self) -> None:
        defaults = config._STAT_WEIGHTS_DEFAULTS
        self._peso_atraso.set(defaults["atraso"])
        self._peso_frequencia.set(defaults["frequencia"])
        self._peso_dezena.set(defaults["dezena"])
        self._peso_bayesiano.set(defaults["bayesiano"])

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

        sw = statistics_engine.StatWeights(
            atraso=float(self._peso_atraso.get()),
            frequencia=float(self._peso_frequencia.get()),
            dezena=float(self._peso_dezena.get()),
            bayesiano=float(self._peso_bayesiano.get()),
        )
        config.save_stat_weights({
            "atraso":     self._peso_atraso.get(),
            "frequencia": self._peso_frequencia.get(),
            "dezena":     self._peso_dezena.get(),
            "bayesiano":  self._peso_bayesiano.get(),
        })

        stat_weights = statistics_engine.compute_statistical_weights(concursos, weights=sw)
        freq = statistics_engine.compute_frequencies(concursos)
        atraso = statistics_engine.compute_atraso(concursos)
        self._freq = freq
        self._atraso = atraso
        self._n_concursos = len(concursos)

        dial = float(self.dial_var.get())
        apostas = generator.generate_bets(quantidade, stat_weights, dial, rng=self._rng)
        self._ultimas_apostas = apostas

        texto = generator.format_bets_with_stats(apostas, freq, atraso, len(concursos))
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
            if self._freq is not None and self._atraso is not None:
                conteudo = generator.format_bets_with_stats(
                    self._ultimas_apostas, self._freq, self._atraso, self._n_concursos
                )
            else:
                conteudo = generator.format_bets_as_text(self._ultimas_apostas)
            f.write(conteudo)
        messagebox.showinfo("Sucesso", f"Apostas salvas em:\n{caminho}")