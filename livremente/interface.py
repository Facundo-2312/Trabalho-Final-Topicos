"""Interface principal do LivreMente."""

import csv
import datetime
import json
import os
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

from livremente.acoes import executar_acao
from livremente.calibracao import ColetorCalibracao
from livremente.config import (
    ALTURA_JANELA,
    LARGURA_JANELA,
    LIMIAR_MOVIMENTO,
    LIMIAR_ZONA_NEUTRA,
    NOME_APLICACAO,
    TEMPO_ATIVACAO_MS,
)
from livremente.navegacao import indice_seguinte, interpretar_movimento


FUNDO = "#EEF3F0"
SUPERFICIE = "#FFFFFF"
TEXTO = "#1A2E25"
SECUNDARIO = "#64756D"
VERDE = "#17715A"
VERDE_CLARO = "#DDEEE7"
BORDA = "#D6E1DB"
PERIGO = "#A04444"


def iniciar_interface():
    janela = tk.Tk()
    janela.title(f"{NOME_APLICACAO} - Controle Assistivo")
    janela.geometry(f"{LARGURA_JANELA}x{ALTURA_JANELA}")
    janela.minsize(980, 680)
    janela.configure(bg=FUNDO)

    estilo = ttk.Style(janela)
    estilo.theme_use("clam")
    estilo.configure("Livre.Horizontal.TProgressbar",
                     thickness=8,
                     troughcolor=BORDA,
                     background=VERDE,
                     bordercolor=SUPERFICIE)

    camera = None
    detector = None
    imagem_tk = None
    ciclo_camera_id = None
    temporizador_id = None
    temporizador_progresso_id = None
    instante_inicio = None
    movimento_armado = True
    posicao_central = None
    calibrador = ColetorCalibracao()
    botoes = []
    fps_medicoes = []
    ultimo_tempo = None

    mensagem = tk.StringVar(value="Centralize o rosto e inicie a calibração.")
    estado_sistema = tk.StringVar(value="SISTEMA INICIALIZANDO")
    estado_rosto = tk.StringVar(value="Aguardando câmera")
    texto_calibracao = tk.StringVar(value="Neutro não calibrado")
    texto_fps = tk.StringVar(value="-- FPS")
    progresso = tk.DoubleVar(value=0)
    tempo_confirmacao = tk.IntVar(value=TEMPO_ATIVACAO_MS)
    sensibilidade = tk.DoubleVar(value=LIMIAR_MOVIMENTO)

    perfil_padrao = os.path.join(os.path.expanduser("~"), ".livremente")
    os.makedirs(perfil_padrao, exist_ok=True)
    arquivo_perfil = os.path.join(perfil_padrao, "perfil.json")
    arquivo_testes = os.path.join(perfil_padrao, "registro_testes.csv")

    def carregar_perfil():
        if not os.path.exists(arquivo_perfil):
            return
        try:
            with open(arquivo_perfil, "r", encoding="utf-8") as arquivo:
                perfil = json.load(arquivo)
            tempo_confirmacao.set(
                max(800, min(5000, int(perfil.get("tempo_confirmacao_ms", TEMPO_ATIVACAO_MS))))
            )
            sensibilidade.set(
                max(0.08, min(0.30, float(perfil.get("sensibilidade", LIMIAR_MOVIMENTO))))
            )
        except (OSError, ValueError, json.JSONDecodeError):
            pass

    def salvar_perfil():
        perfil = {
            "tempo_confirmacao_ms": tempo_confirmacao.get(),
            "sensibilidade": sensibilidade.get(),
        }
        try:
            with open(arquivo_perfil, "w", encoding="utf-8") as arquivo:
                json.dump(perfil, arquivo, ensure_ascii=False, indent=2)
            mensagem.set("Preferências guardadas com sucesso.")
        except OSError as erro:
            mensagem.set(f"Não foi possível guardar o perfil: {erro}")

    def registrar_teste(comando, origem="dwell"):
        linha = [
            datetime.datetime.now().isoformat(timespec="seconds"),
            comando,
            origem,
            tempo_confirmacao.get(),
            sensibilidade.get(),
        ]
        novo = not os.path.exists(arquivo_testes)
        try:
            with open(arquivo_testes, "a", newline="", encoding="utf-8") as arquivo:
                escritor = csv.writer(arquivo)
                if novo:
                    escritor.writerow([
                        "data_hora", "comando", "origem",
                        "tempo_confirmacao_ms", "sensibilidade",
                    ])
                escritor.writerow(linha)
        except OSError:
            pass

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

    def ativar_acao(comando, origem="dwell"):
        cancelar_ativacao()
        resposta = executar_acao(comando)
        mensagem.set(resposta)
        registrar_teste(comando, origem)

    def atualizar_progresso(botao):
        nonlocal temporizador_progresso_id
        if janela.focus_get() is not botao or instante_inicio is None:
            return
        decorrido = int(janela.tk.call("clock", "milliseconds")) - instante_inicio
        progresso.set(min(100, decorrido * 100 / tempo_confirmacao.get()))
        temporizador_progresso_id = janela.after(
            50, lambda: atualizar_progresso(botao)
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
        mensagem.set(f"{comando} - mantenha a posição para confirmar")
        temporizador_id = janela.after(
            tempo_confirmacao.get(),
            lambda: ativar_se_em_foco(botao, comando),
        )
        atualizar_progresso(botao)

    def solicitar_calibracao():
        nonlocal posicao_central
        posicao_central = None
        calibrador.resetar()
        texto_calibracao.set("Calibrando: mantenha a cabeça neutra")
        mensagem.set("Calibração em andamento - não movimente a cabeça.")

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
        nonlocal imagem_tk, ciclo_camera_id, posicao_central, ultimo_tempo
        if camera is None or detector is None:
            return

        sucesso, fotograma = camera.ler()
        agora = int(janela.tk.call("clock", "milliseconds"))
        if ultimo_tempo is not None:
            intervalo = agora - ultimo_tempo
            if intervalo > 0:
                fps_medicoes.append(1000 / intervalo)
                if len(fps_medicoes) > 20:
                    fps_medicoes.pop(0)
                texto_fps.set(f"{sum(fps_medicoes) / len(fps_medicoes):.0f} FPS")
        ultimo_tempo = agora

        if not sucesso:
            estado_rosto.set("Aguardando sinal da câmera")
            estado_sistema.set("CONECTANDO")
            ciclo_camera_id = janela.after(100, atualizar_camera)
            return

        rgb = camera.cv2.cvtColor(fotograma, camera.cv2.COLOR_BGR2RGB)
        posicao = detector.detectar_posicao(rgb)
        if posicao is None:
            estado_rosto.set("Rosto não detectado")
            estado_sistema.set("AJUSTE A CÂMERA")
            tratar_movimento(None)
        else:
            estado_rosto.set("Rosto detectado")
            estado_sistema.set("SISTEMA ATIVO")
            if posicao_central is None:
                posicao_central = calibrador.adicionar(posicao)
                if posicao_central is not None:
                    texto_calibracao.set("Posição neutra calibrada")
                    mensagem.set("Calibração concluída. Agora você pode navegar.")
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
                            sensibilidade.get(),
                        )
                    )

        imagem = Image.fromarray(rgb)
        imagem.thumbnail((640, 390), Image.Resampling.LANCZOS)
        imagem_tk = ImageTk.PhotoImage(imagem)
        vista_camera.configure(image=imagem_tk, text="")
        ciclo_camera_id = janela.after(30, atualizar_camera)

    def ativar_foco():
        foco = janela.focus_get()
        if foco in botoes:
            ativar_acao(opcoes[botoes.index(foco)][1], "teclado")
        return "break"

    def abrir_configuracoes():
        modal = tk.Toplevel(janela)
        modal.title("Configurações")
        modal.geometry("420x300")
        modal.configure(bg=SUPERFICIE)
        modal.transient(janela)
        modal.grab_set()

        tk.Label(
            modal, text="Preferências de controle",
            font=("Segoe UI", 16, "bold"), fg=TEXTO, bg=SUPERFICIE,
        ).pack(anchor="w", padx=24, pady=(20, 16))

        tk.Label(modal, text="Tempo de confirmação",
                 fg=SECUNDARIO, bg=SUPERFICIE).pack(anchor="w", padx=24)
        tk.Scale(
            modal, from_=800, to=5000, resolution=100, orient="horizontal",
            variable=tempo_confirmacao, length=360,
            bg=SUPERFICIE, troughcolor=BORDA, highlightthickness=0,
        ).pack(anchor="w", padx=24)

        tk.Label(modal, text="Sensibilidade do movimento",
                 fg=SECUNDARIO, bg=SUPERFICIE).pack(anchor="w", padx=24, pady=(12, 0))
        tk.Scale(
            modal, from_=0.08, to=0.30, resolution=0.01, orient="horizontal",
            variable=sensibilidade, length=360,
            bg=SUPERFICIE, troughcolor=BORDA, highlightthickness=0,
        ).pack(anchor="w", padx=24)

        tk.Button(
            modal, text="Guardar preferências", command=lambda: (salvar_perfil(), modal.destroy()),
            font=("Segoe UI", 11, "bold"), fg="white", bg=VERDE,
            activebackground="#105B48", activeforeground="white",
            relief="flat", padx=16, pady=8,
        ).pack(anchor="e", padx=24, pady=20)

    carregar_perfil()

    cabecalho = tk.Frame(janela, bg=FUNDO)
    cabecalho.pack(fill="x", padx=26, pady=(18, 12))

    tk.Label(
        cabecalho, text=NOME_APLICACAO,
        font=("Segoe UI", 24, "bold"), fg=TEXTO, bg=FUNDO,
    ).pack(side="left")
    tk.Label(
        cabecalho, text="  /  Painel de comunicação",
        font=("Segoe UI", 11), fg=SECUNDARIO, bg=FUNDO,
    ).pack(side="left", pady=(5, 0))

    tk.Label(
        cabecalho, textvariable=texto_fps,
        font=("Segoe UI", 9, "bold"), fg=SECUNDARIO, bg=BORDA,
        padx=10, pady=5,
    ).pack(side="right", padx=(8, 0))
    tk.Button(
        cabecalho, text="Configurações", command=abrir_configuracoes,
        font=("Segoe UI", 10, "bold"), fg=TEXTO, bg=SUPERFICIE,
        activebackground=VERDE_CLARO, relief="flat", padx=14, pady=7,
    ).pack(side="right")

    conteudo = tk.Frame(janela, bg=FUNDO)
    conteudo.pack(fill="both", expand=True, padx=26, pady=(0, 14))
    conteudo.grid_columnconfigure(0, weight=6)
    conteudo.grid_columnconfigure(1, weight=5)
    conteudo.grid_rowconfigure(0, weight=1)

    painel_video = tk.Frame(
        conteudo, bg=SUPERFICIE,
        highlightbackground=BORDA, highlightthickness=1,
    )
    painel_video.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
    tk.Label(
        painel_video, text="VISÃO AO VIVO",
        font=("Segoe UI", 10, "bold"), fg=SECUNDARIO, bg=SUPERFICIE,
    ).pack(anchor="w", padx=18, pady=(16, 10))

    vista_camera = tk.Label(
        painel_video, text="Preparando a câmera",
        font=("Segoe UI", 13), fg=SECUNDARIO, bg="#DDE6E1",
        height=18,
    )
    vista_camera.pack(fill="both", expand=True, padx=16)

    barra_status = tk.Frame(painel_video, bg=SUPERFICIE)
    barra_status.pack(fill="x", padx=18, pady=12)
    tk.Label(
        barra_status, textvariable=estado_rosto,
        font=("Segoe UI", 10, "bold"), fg=VERDE, bg=SUPERFICIE,
    ).pack(side="left")
    tk.Label(
        barra_status, textvariable=texto_calibracao,
        font=("Segoe UI", 9), fg=SECUNDARIO, bg=SUPERFICIE,
    ).pack(side="right")

    painel_acoes = tk.Frame(
        conteudo, bg=SUPERFICIE,
        highlightbackground=BORDA, highlightthickness=1,
    )
    painel_acoes.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
    tk.Label(
        painel_acoes, text="COMO POSSO AJUDAR?",
        font=("Segoe UI", 10, "bold"), fg=SECUNDARIO, bg=SUPERFICIE,
    ).pack(anchor="w", padx=20, pady=(16, 10))

    opcoes = (
        ("Preciso de ajuda", "Preciso de ajuda"),
        ("Quero água", "Quero água"),
        ("Acender luz", "Acender luz"),
    )
    for etiqueta, comando in opcoes:
        botao = tk.Button(
            painel_acoes, text=etiqueta,
            font=("Segoe UI", 17, "bold"),
            fg=TEXTO, bg="#F5F8F6",
            activebackground=VERDE_CLARO,
            relief="flat", bd=0, height=2, takefocus=True,
            highlightthickness=2, highlightbackground=BORDA,
            highlightcolor=VERDE,
            command=lambda c=comando: ativar_acao(c, "botao"),
        )
        botao.pack(fill="x", padx=20, pady=6)
        botao.bind("<FocusIn>", lambda evento, b=botao, c=comando: iniciar_ativacao(b, c))
        botao.bind("<FocusOut>", lambda evento: cancelar_ativacao())
        botoes.append(botao)

    ttk.Progressbar(
        painel_acoes, variable=progresso, maximum=100, mode="determinate",
        style="Livre.Horizontal.TProgressbar",
    ).pack(fill="x", padx=20, pady=(10, 8))
    tk.Label(
        painel_acoes, textvariable=mensagem,
        font=("Segoe UI", 11), fg=TEXTO, bg=SUPERFICIE,
        justify="left", wraplength=390, height=3, anchor="nw",
    ).pack(fill="x", padx=20)
    tk.Label(
        painel_acoes,
        text="Demonstração acadêmica - ações não controlam hardware físico.",
        font=("Segoe UI", 8), fg=SECUNDARIO, bg=SUPERFICIE,
        wraplength=390,
    ).pack(fill="x", padx=20, pady=(4, 12))

    rodape = tk.Frame(janela, bg=FUNDO)
    rodape.pack(fill="x", padx=26, pady=(0, 18))
    tk.Button(
        rodape, text="Calibrar posição neutra", command=solicitar_calibracao,
        font=("Segoe UI", 10, "bold"), fg="white", bg=VERDE,
        activebackground="#105B48", activeforeground="white",
        relief="flat", padx=16, pady=8,
    ).pack(side="left")
    tk.Label(
        rodape, textvariable=estado_sistema,
        font=("Segoe UI", 9, "bold"), fg=VERDE, bg=VERDE_CLARO,
        padx=10, pady=6,
    ).pack(side="left", padx=10)
    tk.Label(
        rodape, text="← → navegar  ·  Enter confirmar  ·  C calibrar  ·  Esc sair",
        font=("Segoe UI", 9), fg=SECUNDARIO, bg=FUNDO,
    ).pack(side="left", padx=8)
    tk.Button(
        rodape, text="Sair", command=encerrar,
        font=("Segoe UI", 9, "bold"), fg=TEXTO, bg=BORDA,
        relief="flat", padx=14, pady=8,
    ).pack(side="right")

    atalhos = (
        ("<Right>", lambda evento: mover_selecao("direita")),
        ("<Down>", lambda evento: mover_selecao("baixo")),
        ("<Left>", lambda evento: mover_selecao("esquerda")),
        ("<Up>", lambda evento: mover_selecao("cima")),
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
        estado_sistema.set("SISTEMA ATIVO")
        ciclo_camera_id = janela.after(0, atualizar_camera)
    except Exception as erro:
        if camera is not None:
            camera.fechar()
            camera = None
        estado_sistema.set("MODO TECLADO")
        estado_rosto.set("Câmera indisponível")
        vista_camera.configure(
            text=f"Câmera indisponível\n{erro}\nUse as setas para navegar.",
        )

    janela.mainloop()
