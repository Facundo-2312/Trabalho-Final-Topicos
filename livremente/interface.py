"""Interface acessível controlada pela cabeça ou pelo teclado."""

import tkinter as tk
from tkinter import ttk

from livremente.acoes import executar_acao
from livremente.config import (
    ALTURA_JANELA,
    LARGURA_JANELA,
    LIMIAR_MOVIMENTO,
    LIMIAR_ZONA_NEUTRA,
    NOME_APLICACAO,
    TEMPO_ATIVACAO_MS,
)
from livremente.navegacao import indice_seguinte, interpretar_movimento


FUNDO = "#F1F5F2"
TINTA = "#17231D"
SECUNDARIO = "#53645A"
VERDE = "#176B55"
BORDA = "#D6E1D9"


def iniciar_interface():
    janela = tk.Tk()
    janela.title(f"{NOME_APLICACAO} | Acessibilidade por movimentos da cabeça")
    janela.geometry(f"{LARGURA_JANELA}x{ALTURA_JANELA}")
    janela.minsize(940, 660)
    janela.configure(bg=FUNDO)

    camera = None
    detector = None
    imagem_tk = None
    ciclo_camera_id = None
    temporizador_id = None
    temporizador_progresso_id = None
    instante_inicio = None
    movimento_armado = True
    posicao_central = None
    calibrar_ao_detectar = False
    botoes = []

    mensagem = tk.StringVar(value="Centralize a cabeça e calibre a posição neutra.")
    estado_camera = tk.StringVar(value="Preparando câmera...")
    texto_calibracao = tk.StringVar(value="Sem calibração")
    progresso = tk.DoubleVar(value=0)

    def cancelar_ativacao():
        nonlocal temporizador_id, temporizador_progresso_id
        if temporizador_id is not None:
            janela.after_cancel(temporizador_id)
            temporizador_id = None
        if temporizador_progresso_id is not None:
            janela.after_cancel(temporizador_progresso_id)
            temporizador_progresso_id = None
        progresso.set(0)

    def encerrar():
        if ciclo_camera_id is not None:
            janela.after_cancel(ciclo_camera_id)
        cancelar_ativacao()
        if detector is not None:
            detector.fechar()
        if camera is not None:
            camera.fechar()
        janela.destroy()

    def ativar_acao(comando):
        cancelar_ativacao()
        mensagem.set(executar_acao(comando))

    def atualizar_progresso(botao, comando):
        nonlocal temporizador_progresso_id
        if janela.focus_get() is not botao or instante_inicio is None:
            return
        decorrido = int(janela.tk.call("clock", "milliseconds")) - instante_inicio
        progresso.set(min(100, decorrido * 100 / TEMPO_ATIVACAO_MS))
        temporizador_progresso_id = janela.after(
            50, lambda: atualizar_progresso(botao, comando)
        )

    def ativar_se_em_foco(botao, comando):
        nonlocal temporizador_id
        temporizador_id = None
        if janela.focus_get() is botao:
            ativar_acao(comando)

    def iniciar_ativacao(botao, comando):
        nonlocal temporizador_id, instante_inicio
        cancelar_ativacao()
        instante_inicio = int(janela.tk.call("clock", "milliseconds"))
        mensagem.set(f"{comando}: mantenha a posição para confirmar.")
        temporizador_id = janela.after(
            TEMPO_ATIVACAO_MS,
            lambda: ativar_se_em_foco(botao, comando),
        )
        atualizar_progresso(botao, comando)

    def solicitar_calibracao():
        nonlocal calibrar_ao_detectar
        calibrar_ao_detectar = True
        texto_calibracao.set("Calibração pendente: centralize a cabeça e aguarde.")

    def mover_selecao(direcao):
        foco = janela.focus_get()
        indice = botoes.index(foco) if foco in botoes else -1
        proximo = indice_seguinte(indice, len(botoes), direcao)
        if proximo is None:
            return "break"
        botoes[proximo].focus_set()
        return "break"

    def tratar_movimento(direcao):
        nonlocal movimento_armado
        if direcao is None:
            movimento_armado = True
            return
        if movimento_armado:
            movimento_armado = False
            mover_selecao(direcao)

    def atualizar_camera():
        nonlocal imagem_tk, ciclo_camera_id, posicao_central, calibrar_ao_detectar
        if camera is None or detector is None:
            return

        sucesso, fotograma = camera.ler()
        if not sucesso:
            estado_camera.set("Câmera conectada, aguardando imagem...")
            ciclo_camera_id = janela.after(100, atualizar_camera)
            return

        rgb = camera.cv2.cvtColor(fotograma, camera.cv2.COLOR_BGR2RGB)
        posicao = detector.detectar_posicao(rgb)
        if posicao is None:
            estado_camera.set("Rosto não detectado. Ajuste a iluminação e a posição.")
            tratar_movimento(None)
        else:
            estado_camera.set("Rosto detectado. Movimente a cabeça e retorne ao centro.")
            if calibrar_ao_detectar or posicao_central is None:
                posicao_central = posicao
                calibrar_ao_detectar = False
                texto_calibracao.set("Posição neutra calibrada.")
                tratar_movimento(None)
            else:
                deslocamento_x = posicao[0] - posicao_central[0]
                deslocamento_y = posicao[1] - posicao_central[1]
                if max(abs(deslocamento_x), abs(deslocamento_y)) < LIMIAR_ZONA_NEUTRA:
                    tratar_movimento(None)
                else:
                    tratar_movimento(
                        interpretar_movimento(
                            deslocamento_x,
                            deslocamento_y,
                            LIMIAR_MOVIMENTO,
                        )
                    )

        from PIL import Image, ImageTk

        imagem = Image.fromarray(rgb)
        imagem.thumbnail((620, 430), Image.Resampling.LANCZOS)
        imagem_tk = ImageTk.PhotoImage(imagem)
        vista_camera.configure(image=imagem_tk, text="", width=0, height=0)
        ciclo_camera_id = janela.after(30, atualizar_camera)

    cabecalho = tk.Frame(janela, bg=FUNDO)
    cabecalho.pack(fill="x", padx=28, pady=(22, 16))
    tk.Label(
        cabecalho,
        text=NOME_APLICACAO,
        font=("Segoe UI", 28, "bold"),
        fg=TINTA,
        bg=FUNDO,
    ).pack(anchor="w")
    tk.Label(
        cabecalho,
        text="Acessibilidade por movimentos da cabeça",
        font=("Segoe UI", 12),
        fg=SECUNDARIO,
        bg=FUNDO,
    ).pack(anchor="w", pady=(2, 0))

    conteudo = tk.Frame(janela, bg=FUNDO)
    conteudo.pack(fill="both", expand=True, padx=28, pady=(0, 16))
    conteudo.grid_columnconfigure(0, weight=6, uniform="colunas")
    conteudo.grid_columnconfigure(1, weight=5, uniform="colunas")
    conteudo.grid_rowconfigure(0, weight=1)

    painel_video = tk.Frame(
        conteudo, bg="white", highlightbackground=BORDA, highlightthickness=1
    )
    painel_video.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
    tk.Label(
        painel_video,
        text="VISÃO AO VIVO",
        font=("Segoe UI", 10, "bold"),
        fg=SECUNDARIO,
        bg="white",
    ).pack(anchor="w", padx=18, pady=(16, 8))
    vista_camera = tk.Label(
        painel_video,
        text="Aguardando imagem da câmera",
        font=("Segoe UI", 14),
        fg=SECUNDARIO,
        bg="#E9EFEB",
        width=52,
        height=17,
    )
    vista_camera.pack(fill="both", expand=True, padx=16, pady=(0, 12))
    tk.Label(
        painel_video,
        textvariable=estado_camera,
        font=("Segoe UI", 11),
        fg=SECUNDARIO,
        bg="white",
        anchor="w",
    ).pack(fill="x", padx=18, pady=(0, 6))
    tk.Label(
        painel_video,
        textvariable=texto_calibracao,
        font=("Segoe UI", 10),
        fg=VERDE,
        bg="white",
        anchor="w",
    ).pack(fill="x", padx=18, pady=(0, 16))

    painel_acoes = tk.Frame(
        conteudo, bg="white", highlightbackground=BORDA, highlightthickness=1
    )
    painel_acoes.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
    tk.Label(
        painel_acoes,
        text="COMO POSSO AJUDAR?",
        font=("Segoe UI", 10, "bold"),
        fg=SECUNDARIO,
        bg="white",
    ).pack(anchor="w", padx=20, pady=(18, 8))

    opcoes = (
        ("Preciso de ajuda", "Preciso de ajuda"),
        ("Quero água", "Quero água"),
        ("Acender luz", "Acender luz"),
    )
    for etiqueta, comando in opcoes:
        botao = tk.Button(
            painel_acoes,
            text=etiqueta,
            font=("Segoe UI", 18, "bold"),
            fg=TINTA,
            bg="#F5F8F6",
            activebackground="#DCEBE3",
            relief="flat",
            bd=0,
            height=2,
            takefocus=True,
            highlightthickness=2,
            highlightbackground=BORDA,
            highlightcolor=VERDE,
            command=lambda c=comando: ativar_acao(c),
        )
        botao.pack(fill="x", padx=20, pady=7)
        botao.bind(
            "<FocusIn>",
            lambda evento, b=botao, c=comando: iniciar_ativacao(b, c),
        )
        botao.bind("<FocusOut>", lambda evento: cancelar_ativacao())
        botoes.append(botao)

    ttk.Progressbar(
        painel_acoes,
        variable=progresso,
        maximum=100,
        mode="determinate",
        length=300,
    ).pack(fill="x", padx=20, pady=(10, 12))
    tk.Label(
        painel_acoes,
        textvariable=mensagem,
        font=("Segoe UI", 12),
        fg=TINTA,
        bg="white",
        justify="left",
        wraplength=360,
        height=3,
        anchor="nw",
    ).pack(fill="x", padx=20, pady=(0, 8))
    tk.Label(
        painel_acoes,
        text="As ações são demonstrativas e não acionam dispositivos físicos.",
        font=("Segoe UI", 9),
        fg=SECUNDARIO,
        bg="white",
        justify="left",
        wraplength=360,
    ).pack(fill="x", padx=20, pady=(0, 18))

    barra = tk.Frame(janela, bg=FUNDO)
    barra.pack(fill="x", padx=28, pady=(0, 22))
    tk.Button(
        barra,
        text="Calibrar posição neutra",
        font=("Segoe UI", 11, "bold"),
        fg="white",
        bg=VERDE,
        activebackground="#105743",
        activeforeground="white",
        relief="flat",
        padx=18,
        pady=9,
        command=solicitar_calibracao,
    ).pack(side="left")
    tk.Label(
        barra,
        text="Setas: navegar   Enter: confirmar   C: calibrar   Esc: sair",
        font=("Segoe UI", 10),
        fg=SECUNDARIO,
        bg=FUNDO,
    ).pack(side="left", padx=18)
    tk.Button(
        barra,
        text="Sair",
        font=("Segoe UI", 10),
        fg=TINTA,
        bg="#E2E9E4",
        activebackground="#D2DDD5",
        relief="flat",
        padx=16,
        pady=8,
        command=encerrar,
    ).pack(side="right")

    def ativar_foco():
        foco = janela.focus_get()
        if foco in botoes:
            ativar_acao(opcoes[botoes.index(foco)][1])
        return "break"

    atalhos = (
        ("<Right>", lambda evento: mover_selecao(1)),
        ("<Down>", lambda evento: mover_selecao(1)),
        ("<Left>", lambda evento: mover_selecao(-1)),
        ("<Up>", lambda evento: mover_selecao(-1)),
        ("<Return>", lambda evento: ativar_foco()),
        ("<space>", lambda evento: ativar_foco()),
        ("<Escape>", lambda evento: encerrar()),
        ("c", lambda evento: solicitar_calibracao()),
    )
    for sequencia, callback in atalhos:
        janela.bind(sequencia, callback)
    janela.protocol("WM_DELETE_WINDOW", encerrar)
    botoes[0].focus_set()

    try:
        from livremente.camera import CapturaCamera
        from livremente.deteccao_facial import DetectorFacial

        camera = CapturaCamera()
        detector = DetectorFacial()
        estado_camera.set("Câmera ativa. Calibre a posição neutra para começar.")
        ciclo_camera_id = janela.after(0, atualizar_camera)
    except Exception as erro:
        if camera is not None:
            camera.fechar()
            camera = None
        estado_camera.set(f"Modo teclado: câmera indisponível ({erro})")
        vista_camera.configure(text="Câmera indisponível\nUse as setas para navegar.")

    janela.mainloop()