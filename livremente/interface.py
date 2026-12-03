"""Interface principal do LivreMente."""

import csv
import datetime
import json
import os
import time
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
    TEMPO_CALIBRACAO_PONTO_MS,
    TEMPO_OLHAR_MS,
)
from livremente.navegacao import deslocamento_cabeca, indice_seguinte, interpretar_movimento
from livremente.olhar import MapeadorOlhar, PermanenciaOlhar


FUNDO = "#EEF3F0"
SUPERFICIE = "#FFFFFF"
TEXTO = "#1A2E25"
SECUNDARIO = "#64756D"
VERDE = "#17715A"
VERDE_CLARO = "#DDEEE7"
BORDA = "#D6E1DB"
PERIGO = "#A04444"


def mover_cursor_olhar(janela, x, y):
    janela.event_generate("<Motion>", warp=True, x=int(x), y=int(y))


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
    falhas_leitura_camera = 0
    movimento_armado = True
    posicao_central = None
    calibrador = ColetorCalibracao()
    botoes = []
    fps_medicoes = []
    ultimo_tempo = None
    modo = "olhar"
    mapeador = MapeadorOlhar()
    permanencia = PermanenciaOlhar()
    alvos_olhar = []
    alvos_modal = []
    alvo_destacado = None
    calibracao_olhar = None
    tela_calibracao = None
    geometria_calibrada = None
    ponto_suave = None
    modal_configuracoes = None
    encerrando = False

    mensagem = tk.StringVar(value="Centralize o rosto e inicie a calibração.")
    resposta_acao = tk.StringVar(value="")
    estado_sistema = tk.StringVar(value="SISTEMA INICIALIZANDO")
    estado_rosto = tk.StringVar(value="Aguardando câmera")
    texto_calibracao = tk.StringVar(value="Olhar não calibrado")
    texto_movimento = tk.StringVar(value="Movimento: modo olhar")
    texto_fps = tk.StringVar(value="-- FPS")
    progresso = tk.DoubleVar(value=0)
    tempo_confirmacao = tk.IntVar(value=TEMPO_ATIVACAO_MS)
    sensibilidade = tk.DoubleVar(value=LIMIAR_MOVIMENTO)

    perfil_padrao = os.path.join(os.path.expanduser("~"), ".livremente")
    arquivo_perfil = os.path.join(perfil_padrao, "perfil.json")
    arquivo_testes = os.path.join(perfil_padrao, "registro_testes.csv")
    try:
        os.makedirs(perfil_padrao, exist_ok=True)
    except OSError as erro:
        mensagem.set(f"Armazenamento indisponível: {erro}")

    def carregar_perfil():
        if not os.path.exists(arquivo_perfil):
            return
        try:
            with open(arquivo_perfil, "r", encoding="utf-8") as arquivo:
                perfil = json.load(arquivo)
            tempo = max(
                800,
                min(5000, int(perfil.get("tempo_confirmacao_ms", TEMPO_ATIVACAO_MS))),
            )
            limiar = max(
                0.08,
                min(0.30, float(perfil.get("sensibilidade", LIMIAR_MOVIMENTO))),
            )
        except (OSError, TypeError, ValueError, AttributeError) as erro:
            mensagem.set(f"Preferências inválidas; usando valores padrão: {erro}")
            return
        tempo_confirmacao.set(tempo)
        sensibilidade.set(limiar)

    def salvar_perfil():
        if not os.path.isdir(perfil_padrao):
            mensagem.set("Não foi possível guardar: pasta de preferências indisponível.")
            return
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
            TEMPO_OLHAR_MS if origem == "piscada" else tempo_confirmacao.get(),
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
            return None
        except OSError as erro:
            return erro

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
        nonlocal encerrando
        encerrando = True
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
        erro_registro = registrar_teste(comando, origem)
        if erro_registro is None:
            resposta_acao.set(resposta)
        else:
            resposta_acao.set(
                f"{resposta} Aviso: não foi possível registrar a ação ({erro_registro})."
            )
        mensagem.set("Seleção concluída.")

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
            if comando is None:
                botao.invoke()
            else:
                comando()

    def iniciar_ativacao(botao, comando=None):
        nonlocal temporizador_id, instante_inicio
        if modo != "cabeça" or posicao_central is None:
            return
        cancelar_ativacao()
        instante_inicio = int(janela.tk.call("clock", "milliseconds"))
        mensagem.set(f"{botao.cget('text')} - mantenha a posição para confirmar")
        temporizador_id = janela.after(
            tempo_confirmacao.get(),
            lambda: ativar_se_em_foco(botao, comando),
        )
        atualizar_progresso(botao)

    def ligar_ativacao_por_foco(botao):
        botao.bind("<FocusOut>", lambda evento: cancelar_ativacao())

    def solicitar_calibracao():
        nonlocal posicao_central, calibracao_olhar, tela_calibracao
        nonlocal mapeador, geometria_calibrada, ponto_suave
        if modo == "olhar":
            if camera is None or detector is None:
                mensagem.set("Câmera indisponível. Use o teclado ou reconecte a câmera.")
                return
            cancelar_ativacao()
            permanencia.resetar()
            destacar_alvo(None)
            mapeador = MapeadorOlhar()
            geometria_calibrada = None
            ponto_suave = None
            if tela_calibracao is not None:
                tela_calibracao.destroy()
            janela.update_idletasks()
            tela_calibracao = tk.Canvas(janela, bg="#172D24", highlightthickness=0)
            tela_calibracao.place(x=0, y=0, relwidth=1, relheight=1)
            tk.Misc.tkraise(tela_calibracao)
            inicio_calibracao = time.monotonic()
            calibracao_olhar = {
                "alvos": [(x, y) for y in (0.16, 0.50, 0.84)
                          for x in (0.14, 0.50, 0.86)],
                "indice": 0, "inicio": inicio_calibracao,
                "inicio_prazo": inicio_calibracao, "inicio_perda": None,
                "amostras": [], "olhos": [],
                "botao_teclado": tk.Button(
                    tela_calibracao,
                    text="Usar teclado",
                    command=usar_teclado,
                    font=("Segoe UI", 12, "bold"),
                    fg="white",
                    bg=VERDE,
                    activebackground="#105B48",
                    relief="flat",
                    padx=24,
                    pady=10,
                    takefocus=True,
                ),
            }
            calibracao_olhar["botao_teclado"].focus_set()
            desenhar_calibracao()
            texto_calibracao.set("Calibrando olhar")
            return
        cancelar_ativacao()
        permanencia.resetar()
        destacar_alvo(None)
        if tela_calibracao is not None:
            tela_calibracao.destroy()
            tela_calibracao = None
        calibracao_olhar = None
        geometria_calibrada = None
        posicao_central = None
        calibrador.resetar()
        texto_movimento.set("Movimento: aguardando calibração")
        texto_calibracao.set("Calibrando: mantenha a cabeça neutra")
        mensagem.set("Calibração em andamento - não movimente a cabeça.")

    def desenhar_calibracao(aviso=None):
        if tela_calibracao is None or calibracao_olhar is None:
            return
        tela_calibracao.delete("all")
        largura = janela.winfo_width()
        altura = janela.winfo_height()
        indice = calibracao_olhar["indice"]
        x, y = calibracao_olhar["alvos"][indice]
        tela_calibracao.create_text(
            largura / 2, 35, fill="white", font=("Segoe UI", 15, "bold"),
            text=f"Olhe para o círculo e mantenha a cabeça parada  •  {indice + 1}/9",
        )
        tela_calibracao.create_text(
            largura / 2, 65, fill="#C5E5D8", font=("Segoe UI", 10),
            text=aviso or "Aguarde a mudança do ponto; pode levar alguns segundos.",
        )
        tela_calibracao.create_text(
            largura / 2, altura - 78, fill="#C5E5D8", font=("Segoe UI", 11),
            text="A calibração pode ser interrompida a qualquer momento com K ou Esc.",
        )
        tela_calibracao.create_window(
            largura / 2,
            altura - 34,
            window=calibracao_olhar["botao_teclado"],
        )
        px, py = x * largura, y * altura
        tela_calibracao.create_oval(px - 22, py - 22, px + 22, py + 22,
                                   fill="#65E5AC", outline="white", width=3)
        tela_calibracao.create_oval(px - 5, py - 5, px + 5, py + 5,
                                   fill="#173629", outline="")

    def processar_calibracao(olhos, agora):
        nonlocal calibracao_olhar, tela_calibracao, geometria_calibrada
        if calibracao_olhar is None:
            return
        decorrido = agora - calibracao_olhar["inicio"]
        prazo_esgotado = (
            agora - calibracao_olhar["inicio_prazo"]
            >= TEMPO_CALIBRACAO_PONTO_MS / 1000
        )
        if olhos is None:
            if not prazo_esgotado:
                if calibracao_olhar["inicio_perda"] is None:
                    calibracao_olhar["inicio_perda"] = agora
                elif agora - calibracao_olhar["inicio_perda"] > 1.0:
                    calibracao_olhar["inicio"] = agora
                    calibracao_olhar["amostras"] = []
                desenhar_calibracao(
                    "Olhos não detectados. Ajuste a iluminação e continue olhando."
                )
                return
        else:
            calibracao_olhar["inicio_perda"] = None
        if olhos is not None and decorrido >= 1.0:
            calibracao_olhar["amostras"].append(olhos)
        if decorrido < 2.5 and not prazo_esgotado:
            return
        amostras = calibracao_olhar["amostras"]
        if len(amostras) < 8:
            if prazo_esgotado:
                usar_teclado()
                texto_calibracao.set("Olhar não calibrado")
                mensagem.set(
                    "Tempo de calibração do olhar esgotado. "
                    "Use as setas e Enter ou pressione C para tentar novamente."
                )
                return
            desenhar_calibracao("Aguardando amostras suficientes. Continue olhando para o ponto.")
            return
        calibracao_olhar["olhos"].append(
            (sum(p[0] for p in amostras) / len(amostras),
             sum(p[1] for p in amostras) / len(amostras))
        )
        calibracao_olhar["indice"] += 1
        calibracao_olhar["inicio"] = agora
        calibracao_olhar["inicio_prazo"] = agora
        calibracao_olhar["amostras"] = []
        if calibracao_olhar["indice"] < len(calibracao_olhar["alvos"]):
            desenhar_calibracao()
            return
        if len(calibracao_olhar["olhos"]) != len(calibracao_olhar["alvos"]):
            usar_teclado()
            texto_calibracao.set("Olhar não calibrado")
            mensagem.set(
                "Calibração do olhar incompleta. "
                "Use as setas e Enter ou pressione C para tentar novamente."
            )
            return
        try:
            mapeador.calibrar(calibracao_olhar["olhos"], calibracao_olhar["alvos"])
        except ValueError as erro:
            usar_teclado()
            texto_calibracao.set("Olhar não calibrado")
            mensagem.set(
                f"Falha na calibração do olhar: {erro}. "
                "Use as setas e Enter ou pressione C para tentar novamente."
            )
            return
        else:
            geometria_calibrada = geometria_janela()
            mensagem.set("Olhe para um botão por 3 segundos e pisque para confirmar.")
            texto_calibracao.set("Olhar calibrado")
        calibracao_olhar = None
        tela_calibracao.destroy()
        tela_calibracao = None

    def geometria_janela():
        return (janela.winfo_rootx(), janela.winfo_rooty(),
                janela.winfo_width(), janela.winfo_height())

    def destacar_alvo(alvo):
        nonlocal alvo_destacado
        if alvo_destacado is not None and alvo_destacado.winfo_exists():
            alvo_destacado.configure(highlightbackground=BORDA, highlightthickness=2)
        alvo_destacado = alvo
        if alvo is not None:
            alvo.configure(highlightbackground=VERDE, highlightthickness=3)

    def atualizar_olhar(olhos, estado_olhos, agora):
        nonlocal ponto_suave
        if calibracao_olhar is not None:
            processar_calibracao(olhos, agora)
            return
        if geometria_calibrada is None:
            return
        foco = janela.focus_get()
        if (not janela.winfo_viewable() or foco is None
                or foco.winfo_toplevel() not in (janela, modal_configuracoes)):
            permanencia.interromper()
            ponto_suave = None
            destacar_alvo(None)
            progresso.set(0)
            mensagem.set("Controle pausado: volte à janela do LivreMente.")
            return
        if geometria_janela() != geometria_calibrada:
            permanencia.interromper()
            ponto_suave = None
            destacar_alvo(None)
            progresso.set(0)
            if modal_configuracoes is None:
                solicitar_calibracao()
            else:
                texto_calibracao.set("Janela alterada: feche as configurações e calibre novamente.")
            return
        if estado_olhos in ("fechado", "transição"):
            percentual, _ = permanencia.atualizar(
                permanencia.alvo, agora, estado_olhos
            )
            progresso.set(percentual * 100)
            if permanencia.alvo is None:
                destacar_alvo(None)
                mensagem.set("Olhe para um botão por 3 segundos e pisque para confirmar.")
            return
        ponto = mapeador.estimar(olhos)
        if estado_olhos != "aberto" or ponto is None:
            permanencia.interromper()
            ponto_suave = None
            destacar_alvo(None)
            progresso.set(0)
            mensagem.set("Olhos não detectados. Ajuste a câmera e tente novamente.")
            return
        if ponto_suave is None:
            ponto_suave = ponto
        else:
            ponto_suave = tuple(0.65 * anterior + 0.35 * atual
                                for anterior, atual in zip(ponto_suave, ponto))
        largura = janela.winfo_width()
        altura = janela.winfo_height()
        x_rel = ponto_suave[0] * largura
        y_rel = ponto_suave[1] * altura
        x = janela.winfo_rootx() + x_rel
        y = janela.winfo_rooty() + y_rel
        if 0 <= x_rel < largura and 0 <= y_rel < altura:
            mover_cursor_olhar(janela, x_rel, y_rel)
        candidatos = alvos_modal if modal_configuracoes is not None else alvos_olhar

        def encontrar_alvo(px, py):
            return next((widget for widget in candidatos
                         if widget.winfo_exists() and widget.winfo_ismapped()
                         and widget.winfo_rootx() <= px < widget.winfo_rootx() + widget.winfo_width()
                         and widget.winfo_rooty() <= py < widget.winfo_rooty() + widget.winfo_height()), None)

        alvo = encontrar_alvo(x, y)
        if permanencia.pausa_inicio is not None:
            x_bruto = janela.winfo_rootx() + ponto[0] * largura
            y_bruto = janela.winfo_rooty() + ponto[1] * altura
            if encontrar_alvo(x_bruto, y_bruto) is not permanencia.alvo:
                alvo = None
        if alvo is not alvo_destacado:
            destacar_alvo(alvo)
        percentual, ativado = permanencia.atualizar(alvo, agora, estado_olhos)
        progresso.set(percentual * 100)
        if ativado is not None:
            if ativado in botoes:
                comando = opcoes[botoes.index(ativado)][1]
                ativar_acao(comando, "piscada")
                mensagem.set("Piscada detectada.")
            else:
                mensagem.set(f"Piscada detectada: {ativado.cget('text')}.")
                ativado.invoke()
        elif permanencia.esperando_piscada:
            mensagem.set(f"{alvo.cget('text')}: pisque para confirmar.")
        elif alvo is not None and alvo is not permanencia.bloqueado:
            mensagem.set(f"{alvo.cget('text')}: mantenha o olhar por 3 segundos.")
        elif alvo is None:
            mensagem.set("Olhe para um botão por 3 segundos e pisque para confirmar.")

    def alternar_modo():
        nonlocal modo
        if camera is None or detector is None:
            mensagem.set("Câmera indisponível. Continue usando o teclado.")
            return
        cancelar_ativacao()
        permanencia.resetar()
        destacar_alvo(None)
        modo = "cabeça" if modo == "olhar" else "olhar"
        botao_modo.configure(text=f"Modo: {modo}")
        if modo == "olhar":
            texto_movimento.set("Movimento: modo olhar")
        solicitar_calibracao()

    def usar_teclado():
        nonlocal calibracao_olhar, tela_calibracao, geometria_calibrada, modo
        cancelar_ativacao()
        modo = "olhar"
        botao_modo.configure(text="Modo: olhar")
        texto_movimento.set("Movimento: modo teclado")
        calibracao_olhar = None
        geometria_calibrada = None
        permanencia.resetar()
        destacar_alvo(None)
        if tela_calibracao is not None:
            tela_calibracao.destroy()
            tela_calibracao = None
        progresso.set(0)
        texto_calibracao.set("Controle pelo olhar pausado.")
        mensagem.set("Modo teclado: use as setas e Enter. Pressione C para calibrar o olhar.")
        botoes[0].focus_set()
        return "break"

    def mover_selecao(direcao):
        if calibracao_olhar is not None:
            calibracao_olhar["botao_teclado"].focus_set()
            return "break"
        foco = janela.focus_get()
        if isinstance(foco, tk.Scale):
            incremento = float(foco.cget("resolution"))
            minimo = min(float(foco.cget("from")), float(foco.cget("to")))
            maximo = max(float(foco.cget("from")), float(foco.cget("to")))
            ajuste = incremento if direcao in ("direita", "baixo") else -incremento
            foco.set(max(minimo, min(maximo, float(foco.get()) + ajuste)))
            return "break"
        candidatos = alvos_modal if modal_configuracoes is not None else alvos_olhar
        indice = candidatos.index(foco) if foco in candidatos else -1
        if indice < 0:
            proximo = 0 if direcao in ("direita", "baixo") else len(candidatos) - 1
        else:
            proximo = indice_seguinte(indice, len(candidatos), direcao)
        if proximo is not None:
            candidatos[proximo].focus_set()
        return "break"

    def tratar_movimento(direcao):
        nonlocal movimento_armado
        if direcao is None:
            movimento_armado = True
            return
        if movimento_armado:
            movimento_armado = False
            mover_selecao(direcao)
            janela.after_idle(iniciar_permanencia_cabeca)

    def iniciar_permanencia_cabeca():
        if modo != "cabeça" or posicao_central is None or camera is None:
            return
        foco = janela.focus_get()
        candidatos = alvos_modal if modal_configuracoes is not None else alvos_olhar
        if foco not in candidatos:
            return
        if foco in botoes:
            comando = opcoes[botoes.index(foco)][1]
            iniciar_ativacao(foco, lambda: ativar_acao(comando, "dwell"))
        else:
            iniciar_ativacao(foco)

    def entrar_em_modo_teclado(erro):
        nonlocal camera, detector, imagem_tk, ciclo_camera_id
        nonlocal calibracao_olhar, tela_calibracao
        cancelar_ativacao()
        permanencia.interromper()
        destacar_alvo(None)
        if tela_calibracao is not None:
            tela_calibracao.destroy()
            tela_calibracao = None
        calibracao_olhar = None
        if detector is not None:
            detector.fechar()
        if camera is not None:
            camera.fechar()
        detector = None
        camera = None
        imagem_tk = None
        ciclo_camera_id = None
        estado_sistema.set("MODO TECLADO")
        estado_rosto.set("Câmera indisponível")
        texto_movimento.set("Movimento: câmera indisponível")
        vista_camera.configure(
            image="",
            text=f"Câmera indisponível\n{erro}\nUse as setas e Enter.",
        )
        mensagem.set("A câmera parou. Continue pelo teclado; reinicie o app para tentar novamente.")

    def atualizar_camera():
        if camera is None or detector is None:
            return
        try:
            processar_fotograma()
        except (OSError, RuntimeError, ValueError, camera.cv2.error) as erro:
            entrar_em_modo_teclado(erro)

    def processar_fotograma():
        nonlocal imagem_tk, ciclo_camera_id, posicao_central, ultimo_tempo
        nonlocal falhas_leitura_camera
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
            falhas_leitura_camera += 1
            if falhas_leitura_camera >= 20:
                entrar_em_modo_teclado(
                    RuntimeError("Não foi possível recuperar o sinal da câmera.")
                )
                return
            estado_rosto.set("Aguardando sinal da câmera")
            texto_movimento.set("Movimento: sem sinal da câmera")
            estado_sistema.set("CONECTANDO")
            cancelar_ativacao()
            ponto_suave = None
            if modo == "cabeça" and posicao_central is None:
                calibrador.resetar()
            permanencia.interromper()
            destacar_alvo(None)
            if modo == "olhar" and calibracao_olhar is not None:
                processar_calibracao(None, time.monotonic())
            ciclo_camera_id = janela.after(100, atualizar_camera)
            return

        falhas_leitura_camera = 0
        rgb = camera.cv2.cvtColor(fotograma, camera.cv2.COLOR_BGR2RGB)
        pontos = detector.detectar_pontos(rgb)
        if pontos is None:
            estado_rosto.set("Rosto não detectado")
            texto_movimento.set("Movimento: rosto não detectado")
            estado_sistema.set("AJUSTE A CÂMERA")
            cancelar_ativacao()
            if modo == "cabeça" and posicao_central is None:
                calibrador.resetar()
        else:
            estado_rosto.set("Rosto detectado")
            estado_sistema.set("SISTEMA ATIVO")
        if modo == "olhar":
            olhos = detector.posicao_olhos(pontos) if pontos is not None else None
            estado_olhos = detector.estado_olhos(pontos)
            if pontos is not None and olhos is None:
                estado_rosto.set("Olhos não detectados ou fechados")
            atualizar_olhar(olhos, estado_olhos, time.monotonic())
            if encerrando:
                return
        elif pontos is not None:
            posicao = detector.posicao_cabeca(pontos)
            if posicao is None:
                cancelar_ativacao()
                texto_movimento.set("Movimento: posição indisponível")
                if posicao_central is None:
                    calibrador.resetar()
            elif posicao_central is None:
                posicao_central = calibrador.adicionar(posicao)
                if posicao_central is not None:
                    texto_calibracao.set("Posição neutra calibrada")
                    mensagem.set("Calibração concluída. Agora você pode navegar.")
                    tratar_movimento(None)
            else:
                deslocamento_x, deslocamento_y = deslocamento_cabeca(posicao, posicao_central)
                texto_movimento.set(
                    f"Movimento: X {deslocamento_x:+.2f}  Y {deslocamento_y:+.2f}"
                    f"  |  Limiar: {sensibilidade.get():.2f}"
                )
                if max(abs(deslocamento_x), abs(deslocamento_y)) < LIMIAR_ZONA_NEUTRA:
                    tratar_movimento(None)
                else:
                    direcao = interpretar_movimento(
                        deslocamento_x, deslocamento_y, sensibilidade.get()
                    )
                    if direcao is not None:
                        tratar_movimento(direcao)

        imagem = Image.fromarray(rgb)
        imagem.thumbnail((640, 390), Image.Resampling.LANCZOS)
        imagem_tk = ImageTk.PhotoImage(imagem)
        vista_camera.configure(image=imagem_tk, text="")
        ciclo_camera_id = janela.after(30, atualizar_camera)

    def ativar_foco():
        foco = janela.focus_get()
        if (calibracao_olhar is not None
                and foco is calibracao_olhar["botao_teclado"]):
            foco.invoke()
        elif foco in botoes:
            ativar_acao(opcoes[botoes.index(foco)][1], "teclado")
        elif foco in alvos_modal or foco in alvos_olhar:
            foco.invoke()
        return "break"

    def tratar_escape():
        if calibracao_olhar is not None:
            usar_teclado()
            return "break"
        encerrar()
        return "break"

    def abrir_configuracoes():
        nonlocal modal_configuracoes, alvos_modal
        if modal_configuracoes is not None:
            return
        modal = tk.Toplevel(janela)
        modal_configuracoes = modal
        alvos_modal = []
        modal.title("Configurações")
        modal.geometry(f"460x520+{janela.winfo_rootx() + 80}+{janela.winfo_rooty() + 100}")
        modal.configure(bg=SUPERFICIE)
        modal.transient(janela)
        modal.grab_set()

        def fechar_modal():
            nonlocal modal_configuracoes, alvos_modal
            destacar_alvo(None)
            permanencia.resetar()
            progresso.set(0)
            alvos_modal = []
            modal_configuracoes = None
            modal.destroy()

        def botao_modal(pai, texto, comando):
            botao = tk.Button(
                pai, text=texto, command=comando, font=("Segoe UI", 10, "bold"),
                fg=TEXTO, bg=VERDE_CLARO, relief="flat", padx=12, pady=5,
                highlightbackground=BORDA, highlightcolor=VERDE,
                highlightthickness=2, takefocus=True,
            )
            alvos_modal.append(botao)
            ligar_ativacao_por_foco(botao)
            return botao

        tk.Label(
            modal, text="Preferências de controle",
            font=("Segoe UI", 16, "bold"), fg=TEXTO, bg=SUPERFICIE,
        ).pack(anchor="w", padx=24, pady=(20, 16))

        tk.Label(modal, text="Tempo de confirmação da cabeça",
                 fg=SECUNDARIO, bg=SUPERFICIE).pack(anchor="w", padx=24)
        tk.Scale(
            modal, from_=800, to=5000, resolution=100, orient="horizontal",
            variable=tempo_confirmacao, length=360,
            bg=SUPERFICIE, troughcolor=BORDA, highlightthickness=0,
        ).pack(anchor="w", padx=24)
        linha_tempo = tk.Frame(modal, bg=SUPERFICIE)
        linha_tempo.pack(fill="x", padx=24)
        botao_modal(linha_tempo, "− 0,5 s", lambda: tempo_confirmacao.set(
            max(800, tempo_confirmacao.get() - 500))).pack(side="left")
        botao_modal(linha_tempo, "+ 0,5 s", lambda: tempo_confirmacao.set(
            min(5000, tempo_confirmacao.get() + 500))).pack(side="right")

        tk.Label(modal, text="Sensibilidade do movimento",
                 fg=SECUNDARIO, bg=SUPERFICIE).pack(anchor="w", padx=24, pady=(12, 0))
        tk.Scale(
            modal, from_=0.08, to=0.30, resolution=0.01, orient="horizontal",
            variable=sensibilidade, length=360,
            bg=SUPERFICIE, troughcolor=BORDA, highlightthickness=0,
        ).pack(anchor="w", padx=24)
        linha_sensibilidade = tk.Frame(modal, bg=SUPERFICIE)
        linha_sensibilidade.pack(fill="x", padx=24)
        botao_modal(linha_sensibilidade, "− 0,02", lambda: sensibilidade.set(
            max(0.08, sensibilidade.get() - 0.02))).pack(side="left")
        botao_modal(linha_sensibilidade, "+ 0,02", lambda: sensibilidade.set(
            min(0.30, sensibilidade.get() + 0.02))).pack(side="right")

        linha_botoes = tk.Frame(modal, bg=SUPERFICIE)
        linha_botoes.pack(fill="x", padx=24, pady=12)
        botao_modal(linha_botoes, "Cancelar", fechar_modal).pack(side="left")
        botao_modal(linha_botoes, "Guardar", lambda: (salvar_perfil(), fechar_modal())).pack(side="right")
        ttk.Progressbar(
            modal, variable=progresso, maximum=100, mode="determinate",
            style="Livre.Horizontal.TProgressbar",
        ).pack(fill="x", padx=24)
        tk.Label(
            modal, textvariable=mensagem, fg=TEXTO, bg=SUPERFICIE,
            wraplength=410, justify="left",
        ).pack(fill="x", padx=24, pady=(6, 8))
        modal.protocol("WM_DELETE_WINDOW", fechar_modal)
        modal.bind("<Escape>", lambda evento: (fechar_modal(), "break")[1])
        alvos_modal[0].focus_set()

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
    botao_configuracoes = tk.Button(
        cabecalho, text="Configurações", command=abrir_configuracoes,
        font=("Segoe UI", 10, "bold"), fg=TEXTO, bg=SUPERFICIE,
        activebackground=VERDE_CLARO, relief="flat", padx=14, pady=7,
        highlightbackground=BORDA, highlightcolor=VERDE,
        highlightthickness=2, takefocus=True,
    )
    botao_configuracoes.pack(side="right")
    ligar_ativacao_por_foco(botao_configuracoes)
    alvos_olhar.append(botao_configuracoes)
    botao_modo = tk.Button(
        cabecalho, text="Modo: olhar", command=alternar_modo,
        font=("Segoe UI", 10, "bold"), fg=TEXTO, bg=SUPERFICIE,
        relief="flat", padx=14, pady=7,
        highlightbackground=BORDA, highlightcolor=VERDE,
        highlightthickness=2, takefocus=True,
    )
    botao_modo.pack(side="right", padx=8)
    ligar_ativacao_por_foco(botao_modo)
    alvos_olhar.append(botao_modo)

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
    tk.Label(
        painel_video, textvariable=texto_movimento,
        font=("Segoe UI", 9), fg=SECUNDARIO, bg=SUPERFICIE,
    ).pack(anchor="w", padx=18, pady=(0, 10))
    tk.Label(
        painel_video, textvariable=mensagem,
        font=("Segoe UI", 11), fg=TEXTO, bg=SUPERFICIE,
        justify="left", wraplength=390, height=3, anchor="nw",
    ).pack(fill="x", padx=18)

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
        ligar_ativacao_por_foco(botao)
        botoes.append(botao)
        alvos_olhar.append(botao)

    ttk.Progressbar(
        painel_acoes, variable=progresso, maximum=100, mode="determinate",
        style="Livre.Horizontal.TProgressbar",
    ).pack(fill="x", padx=20, pady=(10, 8))
    tk.Label(
        painel_acoes, textvariable=resposta_acao,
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
    botao_calibrar = tk.Button(
        rodape, text="Calibrar", command=solicitar_calibracao,
        font=("Segoe UI", 10, "bold"), fg="white", bg=VERDE,
        activebackground="#105B48", activeforeground="white",
        relief="flat", padx=16, pady=8, highlightbackground=BORDA,
        highlightcolor=VERDE, highlightthickness=2, takefocus=True,
    )
    botao_calibrar.pack(side="left")
    ligar_ativacao_por_foco(botao_calibrar)
    alvos_olhar.append(botao_calibrar)
    tk.Label(
        rodape, textvariable=estado_sistema,
        font=("Segoe UI", 9, "bold"), fg=VERDE, bg=VERDE_CLARO,
        padx=10, pady=6,
    ).pack(side="left", padx=10)
    tk.Label(
        rodape,
        text=(
            "Setas navegar/ajustar  ·  Enter confirmar  ·  S ajustes  ·  "
            "M modo  ·  C calibrar  ·  K teclado  ·  Esc voltar/sair"
        ),
        font=("Segoe UI", 9), fg=SECUNDARIO, bg=FUNDO,
    ).pack(side="left", padx=8)
    botao_sair = tk.Button(
        rodape, text="Sair", command=encerrar,
        font=("Segoe UI", 9, "bold"), fg=TEXTO, bg=BORDA,
        relief="flat", padx=14, pady=8, highlightbackground=BORDA,
        highlightcolor=VERDE, highlightthickness=2, takefocus=True,
    )
    botao_sair.pack(side="right")
    ligar_ativacao_por_foco(botao_sair)
    alvos_olhar.append(botao_sair)

    atalhos = (
        ("<Right>", lambda evento: mover_selecao("direita")),
        ("<Down>", lambda evento: mover_selecao("baixo")),
        ("<Left>", lambda evento: mover_selecao("esquerda")),
        ("<Up>", lambda evento: mover_selecao("cima")),
        ("<Return>", lambda evento: ativar_foco()),
        ("<space>", lambda evento: ativar_foco()),
        ("<Escape>", lambda evento: tratar_escape()),
        ("M", lambda evento: alternar_modo()),
        ("m", lambda evento: alternar_modo()),
        ("S", lambda evento: abrir_configuracoes()),
        ("s", lambda evento: abrir_configuracoes()),
        ("C", lambda evento: solicitar_calibracao()),
        ("c", lambda evento: solicitar_calibracao()),
        ("K", lambda evento: usar_teclado()),
        ("k", lambda evento: usar_teclado()),
    )
    for sequencia, callback in atalhos:
        janela.bind(sequencia, callback)
    janela.protocol("WM_DELETE_WINDOW", encerrar)
    botoes[0].focus_set()

    def iniciar_dispositivos():
        nonlocal camera, detector, ciclo_camera_id
        try:
            import cv2

            from livremente.camera import CapturaCamera
            from livremente.deteccao_facial import DetectorFacial
        except ImportError as erro:
            entrar_em_modo_teclado(erro)
            return
        try:
            camera = CapturaCamera()
            detector = DetectorFacial()
        except (OSError, RuntimeError, ValueError, cv2.error) as erro:
            entrar_em_modo_teclado(erro)
            return
        estado_sistema.set("SISTEMA ATIVO")
        solicitar_calibracao()
        ciclo_camera_id = janela.after(0, atualizar_camera)

    janela.after(100, iniciar_dispositivos)
    janela.mainloop()
