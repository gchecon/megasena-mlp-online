"""Aba 'Verificação': checa se existem concursos faltantes na sequência
min..max gravada no banco e permite incluir os resultados faltantes, um a
um, manualmente."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .. import database


class TabVerificacao(ttk.Frame):
    def __init__(self, master: tk.Misc, on_data_changed=None):
        super().__init__(master, padding=16)
        self.on_data_changed = on_data_changed
        self.faltantes: list[int] = []
        self._build()

    def _build(self) -> None:
        ttk.Button(
            self, text="Verificar sequência de concursos", command=self._verificar
        ).grid(row=0, column=0, sticky="w")

        self.resumo_var = tk.StringVar(value="Clique em 'Verificar' para checar o banco.")
        ttk.Label(self, textvariable=self.resumo_var).grid(
            row=0, column=1, sticky="w", padx=(8, 0)
        )

        ttk.Label(self, text="Concursos faltantes:").grid(row=1, column=0, sticky="nw", pady=(12, 0))

        list_frame = ttk.Frame(self)
        list_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=(4, 12))
        self.listbox = tk.Listbox(list_frame, height=10, width=20, exportselection=False)
        self.listbox.pack(side="left", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.listbox.yview)
        scroll.pack(side="left", fill="y")
        self.listbox.config(yscrollcommand=scroll.set)

        form = ttk.LabelFrame(self, text="Incluir resultado do concurso faltante", padding=12)
        form.grid(row=2, column=2, sticky="new", padx=(16, 0))

        ttk.Label(form, text="Concurso:").grid(row=0, column=0, sticky="w")
        self.concurso_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.concurso_var, width=10, state="readonly").grid(
            row=0, column=1, sticky="w"
        )

        ttk.Label(form, text="Data do sorteio (DD/MM/AAAA):").grid(
            row=1, column=0, sticky="w", pady=(6, 0)
        )
        self.data_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.data_var, width=15).grid(
            row=1, column=1, sticky="w", pady=(6, 0)
        )

        ttk.Label(form, text="Dezenas sorteadas (1-60):").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(10, 2)
        )
        self.dezena_vars = [tk.StringVar() for _ in range(6)]
        dezenas_frame = ttk.Frame(form)
        dezenas_frame.grid(row=3, column=0, columnspan=2, sticky="w")
        for i, var in enumerate(self.dezena_vars):
            ttk.Entry(dezenas_frame, textvariable=var, width=4).grid(
                row=0, column=i, padx=2
            )

        ttk.Button(form, text="Salvar resultado", command=self._salvar_resultado).grid(
            row=4, column=0, columnspan=2, pady=(12, 0)
        )

        self.columnconfigure(2, minsize=260)

    def _verificar(self) -> None:
        self.faltantes = database.get_missing_concursos()
        self.listbox.delete(0, tk.END)
        for c in self.faltantes:
            self.listbox.insert(tk.END, str(c))

        if database.count_concursos() == 0:
            self.resumo_var.set("Banco vazio - carregue a planilha primeiro na aba Arquivo.")
        elif not self.faltantes:
            self.resumo_var.set("Sequência completa: nenhum concurso faltando.")
        else:
            self.resumo_var.set(f"{len(self.faltantes)} concurso(s) faltando.")

    def _on_select(self, _event=None) -> None:
        sel = self.listbox.curselection()
        if not sel:
            return
        concurso = self.listbox.get(sel[0])
        self.concurso_var.set(concurso)
        self.data_var.set("")
        for var in self.dezena_vars:
            var.set("")

    def _salvar_resultado(self) -> None:
        concurso_str = self.concurso_var.get().strip()
        if not concurso_str:
            messagebox.showwarning("Atenção", "Selecione um concurso faltante na lista.")
            return

        data_sorteio = self.data_var.get().strip()
        if not data_sorteio:
            messagebox.showwarning("Atenção", "Informe a data do sorteio.")
            return

        try:
            dezenas = tuple(int(v.get().strip()) for v in self.dezena_vars)
        except ValueError:
            messagebox.showerror("Erro", "Todas as 6 dezenas devem ser números inteiros.")
            return

        if len(set(dezenas)) != 6 or any(not (1 <= d <= 60) for d in dezenas):
            messagebox.showerror(
                "Erro", "Informe 6 dezenas distintas, cada uma entre 1 e 60."
            )
            return

        concurso_obj = database.Concurso(int(concurso_str), data_sorteio, dezenas)
        database.insert_single_concurso(concurso_obj)
        messagebox.showinfo("Sucesso", f"Concurso {concurso_str} salvo com sucesso.")

        if self.on_data_changed:
            self.on_data_changed()
        self._verificar()
