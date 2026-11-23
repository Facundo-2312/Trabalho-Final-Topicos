"""Interface grafica inicial do LivreMente."""

import tkinter as tk

from livremente.config import ALTURA_JANELA, LARGURA_JANELA, NOME_APLICACAO


def iniciar_interface():
    """Cria e inicia a janela principal."""
    janela = tk.Tk()
    janela.title(NOME_APLICACAO)
    janela.geometry(f"{LARGURA_JANELA}x{ALTURA_JANELA}")
    janela.protocol("WM_DELETE_WINDOW", janela.destroy)

    titulo = tk.Label(
        janela,
        text=NOME_APLICACAO,
        font=("Arial", 32, "bold"),
    )
    titulo.pack(expand=True)

    janela.mainloop()
