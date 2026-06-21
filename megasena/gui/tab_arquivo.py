"""Aba 'Arquivo / Carga': localizar a planilha no host, lembrar o último
caminho navegado, e carregar os resultados para o SQLite."""
from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .. import config, database, loader


class TabArquivo(ttk.Frame):
    def __init__(self, master: tk.Misc, on_data_changed=None):
        super().__init__(master, padding=16)
        self.on_data_changed = on_data_changed
        self.file_path_var = tk.StringVar(value=config.get_last_file_path())
        self.status_var = tk.StringVar(value="Nenhuma carga realizada ainda nesta sessão.")
        self.count_var = tk.StringVar()
        self._build()
        self._refresh_count()

    def _build(self) -> None:
        ttk.Label(
            self, text="1. Localizar planilha de resultados da Mega-Sena", font=("", 11, "bold")
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        ttk.Button(self, text="Procurar arquivo...", command=self._procurar_arquivo).grid(
            row=1, column=0, sticky="w"
        )
        ttk.Entry(self, textvariable=self.file_path_var, width=70, state="readonly").grid(
            row=1, column=1, columnspan=2, sticky="we", padx=(8, 0)
        )

        ttk.Separator(self, orient="horizontal").grid(
            row=2, column=0, columnspan=3, sticky="we", pady=12
        )

        ttk.Label(
            self, text="2. Carregar resultados da planilha para o banco", font=("", 11, "bold")
        ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(0, 8))

        ttk.Button(self, text="Carregar para o banco", command=self._carregar).grid(
            row=4, column=0, sticky="w"
        )
        ttk.Label(self, textvariable=self.status_var, foreground="#1a6f1a").grid(
            row=4, column=1, columnspan=2, sticky="w", padx=(8, 0)
        )

        ttk.Separator(self, orient="horizontal").grid(
            row=5, column=0, columnspan=3, sticky="we", pady=12
        )
        ttk.Label(self, textvariable=self.count_var, font=("", 10, "italic")).grid(
            row=6, column=0, columnspan=3, sticky="w"
        )

        self.columnconfigure(1, weight=1)

    def _procurar_arquivo(self) -> None:
        caminho = filedialog.askopenfilename(
            title="Selecione a planilha de resultados da Mega-Sena",
            initialdir=config.get_initial_dir(),
            filetypes=[("Planilhas Excel", "*.xlsx *.xls"), ("Todos os arquivos", "*.*")],
        )
        if not caminho:
            return
        self.file_path_var.set(caminho)
        config.set_last_file(caminho)
        self.status_var.set("Arquivo selecionado. Pronto para carregar.")

    def _carregar(self) -> None:
        caminho = self.file_path_var.get().strip()
        if not caminho:
            messagebox.showwarning("Atenção", "Selecione primeiro o arquivo de resultados.")
            return
        try:
            inseridos, total_planilha, avisos = loader.load_excel_to_db(caminho)
        except loader.PlanilhaInvalidaError as e:
            messagebox.showerror("Planilha inválida", str(e))
            return
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Erro ao carregar", f"Falha ao processar a planilha:\n{e}")
            return

        self.status_var.set(
            f"{inseridos} concurso(s) novo(s) incluído(s) "
            f"(planilha continha {total_planilha} linha(s) no total)."
        )

        if avisos:
            primeiros = avisos[:10]
            sufixo = f"\n... e mais {len(avisos) - 10} linha(s)." if len(avisos) > 10 else ""
            messagebox.showwarning(
                "Linhas ignoradas na carga",
                f"{len(avisos)} linha(s) foram ignoradas por dados inválidos:\n\n"
                + "\n".join(primeiros)
                + sufixo,
            )

        self._refresh_count()
        if self.on_data_changed:
            self.on_data_changed()

    def _refresh_count(self) -> None:
        total = database.count_concursos()
        cmin, cmax = database.get_min_max_concurso()
        if total == 0:
            self.count_var.set("Banco de dados vazio.")
        else:
            self.count_var.set(
                f"Banco de dados possui {total} concurso(s), do concurso {cmin} ao {cmax}."
            )
