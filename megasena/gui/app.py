"""Janela principal do aplicativo (Notebook com as 3 abas)."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import database
from .tab_apostas import TabApostas
from .tab_arquivo import TabArquivo
from .tab_estatisticas import TabEstatisticas
from .tab_verificacao import TabVerificacao


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sugestão de Apostas - Mega-Sena")
        self.geometry("900x600")
        self.minsize(820, 540)

        database.init_db()

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_verificacao = TabVerificacao(notebook, on_data_changed=self._on_data_changed)
        self.tab_arquivo = TabArquivo(notebook, on_data_changed=self._on_data_changed)

        notebook.add(self.tab_arquivo, text="Arquivo / Carga")
        notebook.add(self.tab_verificacao, text="Verificação")
        notebook.add(TabEstatisticas(notebook), text="Estatísticas")
        notebook.add(TabApostas(notebook), text="Apostas Sugeridas")

    def _on_data_changed(self) -> None:
        self.tab_arquivo._refresh_count()


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
