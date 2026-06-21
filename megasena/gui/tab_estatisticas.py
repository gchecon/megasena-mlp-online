"""Aba 'Estatísticas': tabela dos 60 números ordenados por pontuação estatística."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .. import config, database, statistics_engine

# (id_coluna, rótulo, largura_px, padrão_crescente)
_COLS: list[tuple[str, str, int, bool]] = [
    ("num",    "Nº",          50,  True),
    ("freq",   "Frequência",  90,  False),
    ("atraso", "Atraso",     100,  False),
    ("bayes",  "Bayesiano",  110,  False),
    ("nota",   "Nota Final", 110,  False),
]


class TabEstatisticas(ttk.Frame):
    def __init__(self, master: tk.Misc):
        super().__init__(master, padding=16)
        self._rows: list[tuple[int, int, int, float, float]] = []
        self._sort_col = "nota"
        self._sort_asc = False
        self._build()

    # ------------------------------------------------------------------
    def _build(self) -> None:
        # Toolbar
        toolbar = ttk.Frame(self)
        toolbar.grid(row=0, column=0, sticky="we", pady=(0, 10))
        ttk.Button(toolbar, text="Analisar", command=self._analisar).pack(side="left")
        self._status_var = tk.StringVar(
            value="Clique em 'Analisar' para computar os scores a partir do banco."
        )
        ttk.Label(toolbar, textvariable=self._status_var, font=("", 9, "italic")).pack(
            side="left", padx=(12, 0)
        )

        # Treeview + scrollbar
        tree_frame = ttk.Frame(self)
        tree_frame.grid(row=1, column=0, sticky="nsew")

        col_ids = [c[0] for c in _COLS]
        self._tree = ttk.Treeview(
            tree_frame, columns=col_ids, show="headings", selectmode="none"
        )
        for col_id, label, width, _ in _COLS:
            self._tree.heading(
                col_id, text=label, command=lambda c=col_id: self._sort_by(c)
            )
            self._tree.column(col_id, width=width, anchor="center", stretch=False)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        ttk.Label(
            self,
            text=(
                "Nota Final calculada com os pesos configurados na aba Apostas Sugeridas."
                "  |  Bayesiano: probabilidade posterior Beta-Binomial por dezena."
            ),
            font=("", 8, "italic"),
        ).grid(row=2, column=0, sticky="w", pady=(6, 0))

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

    # ------------------------------------------------------------------
    def _analisar(self) -> None:
        concursos = database.get_all_concursos()
        if not concursos:
            messagebox.showwarning(
                "Atenção", "Carregue os resultados históricos antes de analisar."
            )
            return

        n = len(concursos)
        pesos = config.get_stat_weights()
        sw = statistics_engine.StatWeights(
            atraso=float(pesos["atraso"]),
            frequencia=float(pesos["frequencia"]),
            dezena=float(pesos["dezena"]),
            bayesiano=float(pesos["bayesiano"]),
        )

        freq      = statistics_engine.compute_frequencies(concursos)
        atraso    = statistics_engine.compute_atraso(concursos)
        posterior = statistics_engine.compute_bayesian_posterior(freq, n)
        nota      = statistics_engine.compute_statistical_weights(concursos, weights=sw)

        self._rows = [
            (i + 1, int(freq[i]), int(atraso[i]), float(posterior[i]), float(nota[i]))
            for i in range(statistics_engine.N_NUMEROS)
        ]
        self._redraw()
        self._status_var.set(f"{n} concurso(s) analisado(s).")

    # ------------------------------------------------------------------
    def _sort_by(self, col: str) -> None:
        if not self._rows:
            return
        if self._sort_col == col:
            self._sort_asc = not self._sort_asc
        else:
            self._sort_col = col
            # Nº sobe por padrão; demais descem (maiores valores primeiro)
            default_asc = next(d for c, _, _, d in _COLS if c == col)
            self._sort_asc = default_asc
        self._redraw()

    def _redraw(self) -> None:
        _idx = {"num": 0, "freq": 1, "atraso": 2, "bayes": 3, "nota": 4}
        idx = _idx[self._sort_col]
        rows = sorted(self._rows, key=lambda r: r[idx], reverse=not self._sort_asc)

        for item in self._tree.get_children():
            self._tree.delete(item)

        for num, freq, atraso, bayes, nota in rows:
            self._tree.insert("", "end", values=(
                f"{num:02d}",
                str(freq),
                f"{atraso} conc.",
                f"{bayes * 100:.3f}%",
                f"{nota * 100:.3f}%",
            ))

        for col_id, label, _, _ in _COLS:
            arrow = (" ▲" if self._sort_asc else " ▼") if col_id == self._sort_col else ""
            self._tree.heading(col_id, text=label + arrow,
                               command=lambda c=col_id: self._sort_by(c))