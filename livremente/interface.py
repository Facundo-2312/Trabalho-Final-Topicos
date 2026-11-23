"""Interface gráfica inicial do LivreMente."""

import tkinter as tk

from livremente.config import (
    ALTURA_JANELA,
    LARGURA_JANELA,
    NOME_APLICACAO,
    TEMPO_ATIVACAO_MS,
)


def iniciar_interface():
    """Cria a interface e permite testar a navegação pelo teclado."""
    janela = tk.Tk()
    janela.title(NOME_APLICACAO)
    janela.geometry(f"{LARGURA_JANELA}x{ALTURA_JANELA}")
    janela.minsize(LARGURA_JANELA, ALTURA_JANELA)
    janela.protocol("WM_DELETE_WINDOW", janela.destroy)

    titulo = tk.Label(
        janela,
        text=NOME_APLICACAO,
        font=("Arial", 32, "bold"),
    )
    titulo.pack(pady=(24, 8))

    instrucao = tk.Label(
        janela,
        text=(
            "Use as setas para navegar. Mantenha o foco por 1,5 segundo "
            "para ativar."
        ),
        font=("Arial", 14),
        wraplength=700,
    )
    instrucao.pack(pady=(0, 16))

    mensagem = tk.StringVar(value="Selecione uma opção para começar.")
    botoes = []
    temporizador_id = None

    def cancelar_ativacao():
        nonlocal temporizador_id
        if temporizador_id is not None:
            janela.after_cancel(temporizador_id)
            temporizador_id = None

    def mostrar_mensagem():
        mensagem.set("Olá! Esta é a interface do LivreMente.")

    def limpar_mensagem():
        mensagem.set("A mensagem foi limpa.")

    def encerrar():
        janela.destroy()

    def ativar(botao, acao):
        cancelar_ativacao()
        if janela.focus_get() is botao:
            acao()

    def iniciar_ativacao(botao, nome, acao):
        nonlocal temporizador_id
        cancelar_ativacao()
        mensagem.set(f"Selecionado: {nome}. Ativando em 1,5 segundo...")
        temporizador_id = janela.after(
            TEMPO_ATIVACAO_MS,
            lambda: ativar(botao, acao),
        )

    opcoes = (
        ("Mostrar mensagem", mostrar_mensagem),
        ("Limpar mensagem", limpar_mensagem),
        ("Sair", encerrar),
    )

    for nome, acao in opcoes:
        botao = tk.Button(
            janela,
            text=nome,
            font=("Arial", 20, "bold"),
            height=2,
            width=24,
            takefocus=True,
            highlightthickness=3,
            highlightbackground="#526174",
            highlightcolor="#174ea6",
        )
        botao.configure(command=lambda b=botao, a=acao: ativar(b, a))
        botao.bind(
            "<FocusIn>",
            lambda evento, b=botao, n=nome, a=acao: iniciar_ativacao(b, n, a),
        )
        botao.bind("<FocusOut>", lambda evento: cancelar_ativacao())
        botao.pack(pady=6)
        botoes.append(botao)

    estado = tk.Label(
        janela,
        textvariable=mensagem,
        font=("Arial", 14),
        wraplength=700,
    )
    estado.pack(pady=(12, 8))

    def mover_foco(evento, direcao):
        foco_atual = janela.focus_get()
        indice_atual = (
            botoes.index(foco_atual)
            if foco_atual in botoes
            else (-1 if direcao > 0 else 0)
        )
        botoes[(indice_atual + direcao) % len(botoes)].focus_set()
        return "break"

    janela.bind("<Right>", lambda evento: mover_foco(evento, 1))
    janela.bind("<Down>", lambda evento: mover_foco(evento, 1))
    janela.bind("<Left>", lambda evento: mover_foco(evento, -1))
    janela.bind("<Up>", lambda evento: mover_foco(evento, -1))
    janela.bind("<Escape>", lambda evento: encerrar())
    janela.after_idle(janela.focus_set)
    janela.mainloop()
