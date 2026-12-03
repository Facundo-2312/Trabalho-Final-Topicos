import csv
import os
import tempfile
import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import cv2
import numpy as np

from livremente import interface


def widgets(parent):
    for child in parent.winfo_children():
        yield child
        yield from widgets(child)


def iniciar_modo_olhar(root):
    estados = [
        root.getvar(widget.cget("textvariable"))
        for widget in widgets(root)
        if isinstance(widget, tk.Label) and widget.cget("textvariable")
    ]
    if "SISTEMA ATIVO" not in estados:
        root.after(100, lambda: iniciar_modo_olhar(root))
        return
    botao = next((
        widget for widget in widgets(root)
        if isinstance(widget, tk.Button) and widget.cget("text") == "Modo: cabeça"
    ), None)
    if botao is not None:
        botao.invoke()


@unittest.skipUnless(
    os.environ.get("LIVREMENTE_TESTAR_INTERFACE") == "1",
    "Defina LIVREMENTE_TESTAR_INTERFACE=1 para abrir a interface simulada.",
)
class InterfaceOlharTests(unittest.TestCase):
    def test_teclado_e_cabeca_apos_calibracao_valida(self):
        try:
            root = tk.Tk()
        except tk.TclError as erro:
            self.skipTest(f"Tk indisponível: {erro}")

        estado = {"tempo": 0.0, "calibrado": False, "posicao": 0.0}

        def relogio():
            estado["tempo"] += 0.125
            return estado["tempo"]

        class Camera:
            cv2 = cv2

            def ler(self):
                return True, np.zeros((24, 32, 3), dtype=np.uint8)

            def fechar(self):
                pass

        class Detector:
            def detectar_pontos(self, imagem):
                return [True]

            def posicao_cabeca(self, pontos):
                return (0.0, 0.0, 0.5 + estado["posicao"] * 0.4, 0.5, 0.4, 0.5)

            def posicao_olhos(self, pontos):
                telas = [
                    widget for widget in widgets(root)
                    if isinstance(widget, tk.Canvas) and widget.winfo_ismapped()
                ]
                if not telas:
                    return None
                tela = telas[0]
                oval = next(item for item in tela.find_all() if tela.type(item) == "oval")
                x1, y1, x2, y2 = tela.coords(oval)
                return (
                    0.2 + 0.6 * (x1 + x2) / 2 / root.winfo_width(),
                    0.2 + 0.6 * (y1 + y2) / 2 / root.winfo_height(),
                )

            def estado_olhos(self, pontos):
                return "aberto"

            def fechar(self):
                pass

        def verificar():
            textos = [
                root.getvar(widget.cget("textvariable"))
                for widget in widgets(root)
                if isinstance(widget, tk.Label) and widget.cget("textvariable")
            ]
            if "Olhar calibrado" not in textos:
                root.after(50, verificar)
                return
            estado["calibrado"] = True
            foco = root.focus_get()
            estado["foco_apos_calibracao"] = str(foco)
            estado["grab"] = str(root.grab_current())
            estado["calibracao_visivel"] = any(
                isinstance(widget, tk.Canvas) and widget.winfo_ismapped()
                for widget in widgets(root)
            )
            if foco is not None:
                estado["focos"] = []
                foco.event_generate("<Right>")
                root.after(50, navegar)
                return
            finalizar()

        def navegar():
            foco = root.focus_get()
            estado["focos"].append(foco.cget("text") if foco else None)
            if foco is None or len(estado["focos"]) > 7:
                finalizar()
            elif foco.cget("text") == "Quero água":
                foco.event_generate("<Return>")
                estado["mensagens_imediatas"] = mensagens()
                root.after(300, iniciar_cabeca)
            else:
                foco.event_generate("<Right>")
                root.after(50, navegar)

        def mensagens():
            return [
                root.getvar(widget.cget("textvariable"))
                for widget in widgets(root)
                if isinstance(widget, tk.Label) and widget.cget("textvariable")
            ]

        def registros():
            registro = os.path.join(pasta, ".livremente", "registro_testes.csv")
            if os.path.exists(registro):
                with open(registro, newline="", encoding="utf-8") as arquivo:
                    return list(csv.DictReader(arquivo))
            return []

        def iniciar_cabeca():
            estado["mensagens_teclado"] = mensagens()
            estado["registros_teclado"] = registros()
            estado["areas_teclado"] = {
                root.getvar(widget.cget("textvariable")): (
                    str(widget.master), widget.winfo_ismapped()
                )
                for widget in widgets(root)
                if isinstance(widget, tk.Label) and widget.cget("textvariable")
            }
            foco = root.focus_get()
            if foco is None:
                finalizar()
                return
            foco.event_generate("<KeyPress-m>")
            estado["modo_cabeca"] = any(
                isinstance(widget, tk.Button) and widget.cget("text") == "Modo: cabeça"
                for widget in widgets(root)
            )
            root.after(50, aguardar_cabeca)

        def aguardar_cabeca():
            if "Posição neutra calibrada" not in mensagens():
                root.after(50, aguardar_cabeca)
                return
            estado["cabeca_calibrada"] = True
            estado["posicao"] = -0.3
            root.after(300, centralizar)

        def centralizar():
            foco = root.focus_get()
            estado["foco_cabeca"] = foco.cget("text") if foco else None
            estado["posicao"] = 0.0
            root.after(250, avancar)

        def avancar():
            estado["posicao"] = 0.3
            root.after(1200, finalizar)

        def finalizar():
            estado["mensagens_cabeca"] = mensagens()
            estado["registros"] = registros()
            next(
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Preciso de ajuda"
            ).invoke()
            estado["mensagens_acao_posterior"] = mensagens()
            root.after_cancel(tempo_limite)
            next(
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Sair"
            ).invoke()

        with tempfile.TemporaryDirectory() as pasta:
            perfil = os.path.join(pasta, ".livremente")
            os.makedirs(perfil)
            with open(os.path.join(perfil, "perfil.json"), "w", encoding="utf-8") as arquivo:
                arquivo.write('{"tempo_confirmacao_ms": 800}')
            with patch.object(interface.tk, "Tk", return_value=root), \
                 patch.object(interface, "time", SimpleNamespace(monotonic=relogio)), \
                 patch.object(interface, "mover_cursor_olhar"), \
                 patch("livremente.camera.CapturaCamera", Camera), \
                 patch("livremente.deteccao_facial.DetectorFacial", Detector), \
                 patch.object(interface.os.path, "expanduser", return_value=pasta):
                tempo_limite = root.after(60000, root.destroy)
                root.after(50, root.focus_force)
                root.after(100, verificar)
                interface.iniciar_interface()

        self.assertTrue(estado["calibrado"], estado)
        self.assertFalse(estado["calibracao_visivel"], estado)
        self.assertIn("Quero água", estado["focos"], estado)
        self.assertTrue(estado["modo_cabeca"], estado)
        self.assertTrue(estado["cabeca_calibrada"], estado)
        self.assertEqual(estado["foco_cabeca"], "Preciso de ajuda", estado)
        self.assertEqual(
            [(r["comando"], r["origem"]) for r in estado["registros"]],
            [("Quero água", "teclado"), ("Quero água", "dwell")],
            estado,
        )
        self.assertIn("Pedido de água registrado.", estado["mensagens_teclado"], estado)
        aviso = "Olhos não detectados. Ajuste a câmera e tente novamente."
        self.assertIn(aviso, estado["mensagens_teclado"], estado)
        area_resposta, resposta_visivel = estado["areas_teclado"]["Pedido de água registrado."]
        area_aviso, aviso_visivel = estado["areas_teclado"][aviso]
        self.assertTrue(resposta_visivel and aviso_visivel, estado)
        self.assertNotEqual(area_resposta, area_aviso, estado)
        self.assertIn("Pedido de água registrado.", estado["mensagens_cabeca"], estado)
        self.assertIn("Pedido de ajuda registrado. Avise um cuidador.",
                      estado["mensagens_acao_posterior"], estado)
        self.assertNotIn("Pedido de água registrado.", estado["mensagens_acao_posterior"], estado)

    def test_cabeca_calibra_navega_e_interrompe_permanencia_sem_rosto(self):
        try:
            root = tk.Tk()
        except tk.TclError as erro:
            self.skipTest(f"Tk indisponível: {erro}")

        estado = {"posicao": (0.0, 0.0), "rosto": True}

        class Camera:
            cv2 = cv2

            def ler(self):
                return True, np.zeros((24, 32, 3), dtype=np.uint8)

            def fechar(self):
                pass

        class Detector:
            def detectar_pontos(self, imagem):
                return [True] if estado["rosto"] else None

            def posicao_cabeca(self, pontos):
                x, y = estado["posicao"]
                return (0.0, 0.0, 0.5 + x * 0.4, 0.5 + y * 0.5, 0.4, 0.5)

            def posicao_olhos(self, pontos):
                return None

            def estado_olhos(self, pontos):
                return None

            def fechar(self):
                pass

        def respostas():
            return [
                root.getvar(widget.cget("textvariable"))
                for widget in widgets(root)
                if isinstance(widget, tk.Label) and widget.cget("textvariable")
            ]

        def preparar():
            if "Calibrando olhar" not in respostas():
                root.after(100, preparar)
                return
            next(
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Modo: olhar"
            ).invoke()
            estado["modo_cabeca"] = any(
                isinstance(widget, tk.Button) and widget.cget("text") == "Modo: cabeça"
                for widget in widgets(root)
            )
            root.focus_force()
            primeiro = next(
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Preciso de ajuda"
            )
            primeiro.focus_set()
            root.after(100, aguardar_calibracao)

        def aguardar_calibracao():
            if "Posição neutra calibrada" not in respostas():
                root.after(100, aguardar_calibracao)
                return
            root.after(1000, iniciar_movimento)

        def iniciar_movimento():
            estado["sem_ativacao_inicial"] = not os.path.exists(registro)
            estado["posicao"] = (0.3, 0.0)
            root.after(300, perder_rosto)

        def perder_rosto():
            estado["rosto"] = False
            root.after(1000, retomar)

        def retomar():
            estado["cancelou"] = not os.path.exists(registro)
            estado["rosto"] = True
            estado["posicao"] = (0.0, 0.0)
            root.after(200, voltar)

        def voltar():
            estado["posicao"] = (-0.3, 0.0)
            root.after(150, centralizar)

        def centralizar():
            estado["posicao"] = (0.0, 0.0)
            root.after(150, avancar)

        def avancar():
            estado["posicao"] = (0.3, 0.0)
            root.after(1200, finalizar)

        def finalizar():
            estado["agua"] = "Pedido de água registrado." in respostas()
            root.after_cancel(tempo_limite)
            next(
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Sair"
            ).invoke()

        with tempfile.TemporaryDirectory() as pasta:
            perfil = os.path.join(pasta, ".livremente")
            os.makedirs(perfil)
            with open(os.path.join(perfil, "perfil.json"), "w", encoding="utf-8") as arquivo:
                arquivo.write('{"tempo_confirmacao_ms": 800}')
            registro = os.path.join(perfil, "registro_testes.csv")
            with patch.object(interface.tk, "Tk", return_value=root), \
                 patch("livremente.camera.CapturaCamera", Camera), \
                 patch("livremente.deteccao_facial.DetectorFacial", Detector), \
                 patch.object(interface.os.path, "expanduser", return_value=pasta):
                tempo_limite = root.after(10000, root.destroy)
                root.after(300, preparar)
                interface.iniciar_interface()

        self.assertTrue(estado.get("modo_cabeca"), estado)
        self.assertTrue(estado.get("sem_ativacao_inicial"), estado)
        self.assertTrue(estado.get("cancelou"), estado)
        self.assertTrue(estado.get("agua"), estado)

    def test_calibracao_pode_ser_saltada_para_usar_o_teclado(self):
        try:
            root = tk.Tk()
        except tk.TclError as erro:
            self.skipTest(f"Tk indisponível: {erro}")

        estado = {"botao_visivel": False, "painel_restaurado": False}

        class Camera:
            cv2 = cv2

            def ler(self):
                return True, np.zeros((24, 32, 3), dtype=np.uint8)

            def fechar(self):
                pass

        class Detector:
            def detectar_pontos(self, imagem):
                return [True]

            def posicao_cabeca(self, pontos):
                return (0.0, 0.0, 0.5, 0.5, 0.4, 0.5)

            def posicao_olhos(self, pontos):
                return None

            def estado_olhos(self, pontos):
                return None

            def fechar(self):
                pass

        def verificar_calibracao():
            botoes = [
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button)
                and widget.cget("text") == "Usar teclado"
                and widget.winfo_ismapped()
            ]
            if not botoes:
                root.after(100, verificar_calibracao)
                return
            estado["botao_visivel"] = True
            botoes[0].invoke()
            root.after(100, verificar_painel)

        def verificar_painel():
            calibracao = [
                widget for widget in widgets(root)
                if isinstance(widget, tk.Canvas) and widget.winfo_ismapped()
            ]
            acoes = [
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button)
                and widget.cget("text") == "Preciso de ajuda"
                and widget.winfo_ismapped()
            ]
            estado["painel_restaurado"] = not calibracao and bool(acoes)
            root.after_cancel(tempo_limite)
            next(
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Sair"
            ).invoke()

        with tempfile.TemporaryDirectory() as pasta:
            with patch.object(interface.tk, "Tk", return_value=root), \
                 patch("livremente.camera.CapturaCamera", Camera), \
                 patch("livremente.deteccao_facial.DetectorFacial", Detector), \
                 patch.object(interface.os.path, "expanduser", return_value=pasta):
                tempo_limite = root.after(5000, root.destroy)
                root.after(100, lambda: iniciar_modo_olhar(root))
                root.after(800, verificar_calibracao)
                interface.iniciar_interface()

        self.assertTrue(estado["botao_visivel"], "A calibração não mostrou a opção de teclado.")
        self.assertTrue(estado["painel_restaurado"], "O painel não voltou após saltar a calibração.")

    def test_teclado_navega_entre_controles_e_funciona_sem_camera(self):
        try:
            root = tk.Tk()
        except tk.TclError as erro:
            self.skipTest(f"Tk indisponível: {erro}")

        estado = {"configuracoes": False, "acao": False}

        class Camera:
            def __init__(self):
                raise RuntimeError("Câmera de teste indisponível")

        def testar_teclado():
            botoes = [
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Preciso de ajuda"
            ]
            botoes[0].focus_force()
            root.update()
            foco = root.focus_get()
            if foco is None:
                root.destroy()
                return
            foco.event_generate("<Left>")
            root.update()
            foco = root.focus_get()
            if foco is None:
                root.destroy()
                return
            foco.event_generate("<Left>")
            root.update()
            foco = root.focus_get()
            if foco is None:
                root.destroy()
                return
            estado["controles"] = foco.cget("text") == "Configurações"
            foco.event_generate("<Return>")
            root.after(100, verificar_configuracoes)

        def verificar_configuracoes():
            modais = [widget for widget in widgets(root) if isinstance(widget, tk.Toplevel)]
            estado["configuracoes"] = bool(modais)
            if modais:
                foco = modais[0].focus_get() or modais[0]
                foco.event_generate("<Escape>")
            root.after(100, ativar_acao)

        def ativar_acao():
            botoes = [
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Preciso de ajuda"
            ]
            botoes[0].focus_force()
            root.update()
            botoes[0].event_generate("<Return>")
            root.after(100, finalizar)

        def finalizar():
            respostas = [
                root.getvar(widget.cget("textvariable"))
                for widget in widgets(root)
                if isinstance(widget, tk.Label) and widget.cget("textvariable")
            ]
            estado["respostas"] = respostas
            estado["acao"] = any(
                resposta.startswith("Pedido de ajuda registrado.")
                for resposta in respostas
            )
            root.after_cancel(tempo_limite)
            root.destroy()

        with tempfile.TemporaryDirectory() as pasta:
            with patch.object(interface.tk, "Tk", return_value=root), \
                 patch("livremente.camera.CapturaCamera", Camera), \
                 patch.object(interface.os.path, "expanduser", return_value=pasta):
                tempo_limite = root.after(5000, root.destroy)
                root.after(300, testar_teclado)
                interface.iniciar_interface()

        self.assertTrue(estado.get("controles"), "As setas não alcançaram Configurações.")
        self.assertTrue(estado["configuracoes"], "Enter não abriu Configurações.")
        self.assertTrue(estado["acao"], f"Enter não ativou a ação pelo teclado: {estado}")

    def test_calibracao_e_controle_da_interface_com_olhar_simulado(self):
        try:
            root = tk.Tk()
        except tk.TclError as erro:
            self.skipTest(f"Tk indisponível: {erro}")

        estado = {"tempo": 0.0, "modal": False, "ajustou": False,
                  "guardou": False, "agua": False, "encerrou": False,
                  "fechado": False, "aguardou_piscada": False,
                  "calibracao_fechada": False, "agua_destacada": False,
                  "progresso_agua": False, "quadros_apos_agua": 0,
                  "resposta_persistente": False}

        def relogio():
            estado["tempo"] += 0.125
            return estado["tempo"]

        class Camera:
            cv2 = cv2

            def ler(self):
                return True, np.zeros((24, 32, 3), dtype=np.uint8)

            def fechar(self):
                estado["encerrou"] = True
                root.after_cancel(tempo_limite)

        class Detector:
            def detectar_pontos(self, imagem):
                return [True]

            def posicao_cabeca(self, pontos):
                return (0.0, 0.0, 0.5, 0.5, 0.4, 0.5)

            def estado_olhos(self, pontos):
                textos = [
                    root.getvar(widget.cget("textvariable"))
                    for widget in widgets(root)
                    if isinstance(widget, tk.Label) and widget.cget("textvariable")
                ]
                if any("Quero água: pisque para confirmar." == texto for texto in textos):
                    estado["aguardou_piscada"] = not any(
                        "Pedido de água registrado." in texto for texto in textos
                    )
                if any("pisque para confirmar." in texto for texto in textos):
                    estado["fechado"] = not estado["fechado"]
                    return "fechado" if estado["fechado"] else "aberto"
                estado["fechado"] = False
                return "aberto"

            def posicao_olhos(self, pontos):
                elementos = list(widgets(root))
                telas = [w for w in elementos if isinstance(w, tk.Canvas) and w.winfo_ismapped()]
                if telas:
                    tela = telas[0]
                    estado["calibracao"] = tela.itemcget(tela.find_all()[0], "text")
                    oval = next(item for item in tela.find_all() if tela.type(item) == "oval")
                    x1, y1, x2, y2 = tela.coords(oval)
                    x = (x1 + x2) / 2 / root.winfo_width()
                    y = (y1 + y2) / 2 / root.winfo_height()
                else:
                    textos_status = [
                        root.getvar(w.cget("textvariable"))
                        for w in elementos
                        if isinstance(w, tk.Label) and w.cget("textvariable")
                    ]
                    if "Olhar calibrado" in textos_status:
                        estado["calibracao_fechada"] = True
                    modais = [w for w in elementos if isinstance(w, tk.Toplevel)]
                    if modais:
                        estado["modal"] = True
                        escalas = [w for w in widgets(modais[0]) if isinstance(w, tk.Scale)]
                        if escalas and int(escalas[0].get()) > 1800:
                            estado["ajustou"] = True
                        alvo = "Guardar" if estado["ajustou"] else "+ 0,5 s"
                    elif not estado["guardou"] and estado["modal"]:
                        estado["guardou"] = True
                        alvo = "Quero água"
                    elif not estado["guardou"]:
                        alvo = "Configurações"
                    else:
                        respostas = [w.cget("textvariable") for w in elementos
                                     if isinstance(w, tk.Label) and w.cget("textvariable")]
                        resposta_agua = any(
                            root.getvar(var).endswith("Pedido de água registrado.")
                            for var in respostas
                        )
                        if resposta_agua:
                            estado["agua"] = True
                        if estado["agua"]:
                            estado["quadros_apos_agua"] += 1
                            if estado["quadros_apos_agua"] >= 5:
                                estado["resposta_persistente"] = resposta_agua
                        alvo = "Sair" if estado["quadros_apos_agua"] >= 5 else "Quero água"
                    botoes = [w for w in elementos if isinstance(w, tk.Button)
                              and w.cget("text") == alvo and w.winfo_ismapped()]
                    if not botoes:
                        estado["sem_botao"] = alvo
                        return None
                    botao = botoes[0]
                    if alvo == "Quero água":
                        if int(botao.cget("highlightthickness")) == 3:
                            estado["agua_destacada"] = True
                        barras = [
                            w for w in elementos
                            if isinstance(w, interface.ttk.Progressbar) and w.winfo_ismapped()
                        ]
                        if barras and float(root.getvar(barras[0].cget("variable"))) > 0:
                            estado["progresso_agua"] = True
                    x = (botao.winfo_rootx() + botao.winfo_width() / 2 - root.winfo_rootx()) / root.winfo_width()
                    y = (botao.winfo_rooty() + botao.winfo_height() / 2 - root.winfo_rooty()) / root.winfo_height()
                return 0.2 + 0.6 * x, 0.2 + 0.6 * y

            def fechar(self):
                pass

        tempo_limite = root.after(30000, lambda: root.destroy())
        with tempfile.TemporaryDirectory() as pasta:
            with patch.object(interface.tk, "Tk", return_value=root), \
                 patch.object(interface, "time", SimpleNamespace(monotonic=relogio)), \
                 patch.object(interface, "mover_cursor_olhar") as cursor, \
                 patch("livremente.camera.CapturaCamera", Camera), \
                 patch("livremente.deteccao_facial.DetectorFacial", Detector), \
                 patch.object(interface.os.path, "expanduser", return_value=pasta):
                root.after(100, root.focus_force)
                root.after(100, lambda: iniciar_modo_olhar(root))
                interface.iniciar_interface()
                self.assertTrue(cursor.called, f"O olhar não movimentou o cursor: {estado}")
            registro = os.path.join(pasta, ".livremente", "registro_testes.csv")
            self.assertTrue(os.path.exists(registro), f"A ação não foi registrada: {estado}")
            with open(registro, newline="", encoding="utf-8") as arquivo:
                registros = list(csv.DictReader(arquivo))
            self.assertEqual(registros[-1]["origem"], "piscada")
            self.assertEqual(registros[-1]["tempo_confirmacao_ms"], "3000")

        self.assertTrue(estado["modal"], "O olhar não abriu as configurações.")
        self.assertTrue(estado["ajustou"], "O olhar não ajustou o tempo.")
        self.assertTrue(estado["guardou"], "O olhar não fechou as configurações.")
        self.assertTrue(estado["aguardou_piscada"], "A ação não aguardou uma piscada.")
        self.assertTrue(estado["agua"], "O olhar não ativou Quero água.")
        self.assertTrue(estado["calibracao_fechada"], "A calibração válida não foi encerrada.")
        self.assertTrue(estado["agua_destacada"], estado)
        self.assertTrue(estado["progresso_agua"], estado)
        self.assertTrue(estado["resposta_persistente"], estado)
        self.assertTrue(estado["encerrou"], f"O olhar não encerrou a aplicação: {estado}")

    def test_calibracao_falha_sai_sem_reiniciar_e_timeout_permite_retentativa(self):
        try:
            root = tk.Tk()
        except tk.TclError as erro:
            self.skipTest(f"Tk indisponível: {erro}")

        estado = {
            "tempo": 0.0,
            "olhos_validos": True,
            "viu_nove": False,
            "falha_mapeamento": False,
            "sem_reinicio_automatico": False,
            "retry_agendado": False,
            "retry_manual": False,
            "retry_comecou_em_um": False,
            "falha_timeout": False,
            "teclado_disponivel": False,
        }

        def relogio():
            estado["tempo"] += 0.125
            return estado["tempo"]

        class Camera:
            cv2 = cv2

            def ler(self):
                return True, np.zeros((24, 32, 3), dtype=np.uint8)

            def fechar(self):
                pass

        class Detector:
            def detectar_pontos(self, imagem):
                return [True]

            def posicao_olhos(self, pontos):
                return (0.5, 0.5) if estado["olhos_validos"] else None

            def estado_olhos(self, pontos):
                return "aberto"

            def fechar(self):
                pass

        def elementos_calibracao():
            return [
                widget for widget in widgets(root)
                if isinstance(widget, tk.Canvas) and widget.winfo_ismapped()
            ]

        def texto_interface():
            return [
                root.getvar(widget.cget("textvariable"))
                for widget in widgets(root)
                if isinstance(widget, tk.Label) and widget.cget("textvariable")
            ]

        def monitorar():
            telas = elementos_calibracao()
            if telas:
                textos_tela = [
                    telas[0].itemcget(item, "text")
                    for item in telas[0].find_all()
                    if telas[0].type(item) == "text"
                ]
                if any("9/9" in texto for texto in textos_tela):
                    estado["viu_nove"] = True
                if estado["retry_manual"] and any("1/9" in texto for texto in textos_tela):
                    estado["retry_comecou_em_um"] = True

            textos = texto_interface()
            estado["ultimos_textos"] = textos
            if any("Falha na calibração do olhar:" in texto for texto in textos):
                estado["falha_mapeamento"] = True
                if not estado["retry_agendado"]:
                    estado["retry_agendado"] = True
                    root.after(300, tentar_novamente)
            if any("Tempo de calibração do olhar esgotado." in texto for texto in textos):
                estado["falha_timeout"] = True
                estado["teclado_disponivel"] = (
                    not telas
                    and any(
                        isinstance(widget, tk.Button)
                        and widget.cget("text") == "Preciso de ajuda"
                        and widget.winfo_ismapped()
                        for widget in widgets(root)
                    )
                )
                next(
                    widget for widget in widgets(root)
                    if isinstance(widget, tk.Button) and widget.cget("text") == "Sair"
                ).invoke()
                return
            root.after(50, monitorar)

        def tentar_novamente():
            estado["sem_reinicio_automatico"] = not elementos_calibracao()
            estado["olhos_validos"] = False
            estado["retry_manual"] = True
            next(
                widget for widget in widgets(root)
                if isinstance(widget, tk.Button) and widget.cget("text") == "Calibrar"
            ).invoke()

        with tempfile.TemporaryDirectory() as pasta:
            with patch.object(interface.tk, "Tk", return_value=root), \
                 patch.object(interface, "time", SimpleNamespace(monotonic=relogio)), \
                 patch("livremente.camera.CapturaCamera", Camera), \
                 patch("livremente.deteccao_facial.DetectorFacial", Detector), \
                 patch.object(interface.os.path, "expanduser", return_value=pasta):
                root.after(60000, root.destroy)
                root.after(100, monitorar)
                interface.iniciar_interface()

        self.assertTrue(estado["viu_nove"], estado)
        self.assertTrue(estado["falha_mapeamento"], estado)
        self.assertTrue(estado["sem_reinicio_automatico"], estado)
        self.assertTrue(estado["retry_comecou_em_um"], estado)
        self.assertTrue(estado["falha_timeout"], estado)
        self.assertTrue(estado["teclado_disponivel"], estado)


if __name__ == "__main__":
    unittest.main()
