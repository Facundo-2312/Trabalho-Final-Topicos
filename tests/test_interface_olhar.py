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


@unittest.skipUnless(
    os.environ.get("LIVREMENTE_TESTAR_INTERFACE") == "1",
    "Defina LIVREMENTE_TESTAR_INTERFACE=1 para abrir a interface simulada.",
)
class InterfaceOlharTests(unittest.TestCase):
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

            def posicao_olhos(self, pontos):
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
            root.destroy()

        with tempfile.TemporaryDirectory() as pasta:
            with patch.object(interface.tk, "Tk", return_value=root), \
                 patch("livremente.camera.CapturaCamera", Camera), \
                 patch("livremente.deteccao_facial.DetectorFacial", Detector), \
                 patch.object(interface.os.path, "expanduser", return_value=pasta):
                tempo_limite = root.after(5000, root.destroy)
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
                  "guardou": False, "agua": False, "encerrou": False}

        def relogio():
            estado["tempo"] += 0.18
            return estado["tempo"]

        class Camera:
            cv2 = cv2

            def ler(self):
                return True, np.zeros((24, 32, 3), dtype=np.uint8)

            def fechar(self):
                estado["encerrou"] = True

        class Detector:
            def detectar_pontos(self, imagem):
                return [True]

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
                        if any(root.getvar(var) == "Pedido de água registrado." for var in respostas):
                            estado["agua"] = True
                        alvo = "Sair" if estado["agua"] else "Quero água"
                    botoes = [w for w in elementos if isinstance(w, tk.Button)
                              and w.cget("text") == alvo and w.winfo_ismapped()]
                    if not botoes:
                        estado["sem_botao"] = alvo
                        return None
                    botao = botoes[0]
                    x = (botao.winfo_rootx() + botao.winfo_width() / 2 - root.winfo_rootx()) / root.winfo_width()
                    y = (botao.winfo_rooty() + botao.winfo_height() / 2 - root.winfo_rooty()) / root.winfo_height()
                return 0.2 + 0.6 * x, 0.2 + 0.6 * y

            def fechar(self):
                pass

        root.after(30000, lambda: root.destroy())
        with tempfile.TemporaryDirectory() as pasta:
            with patch.object(interface.tk, "Tk", return_value=root), \
                 patch.object(interface, "time", SimpleNamespace(monotonic=relogio)), \
                 patch("livremente.camera.CapturaCamera", Camera), \
                 patch("livremente.deteccao_facial.DetectorFacial", Detector), \
                 patch.object(interface.os.path, "expanduser", return_value=pasta):
                interface.iniciar_interface()
            registro = os.path.join(pasta, ".livremente", "registro_testes.csv")
            self.assertTrue(os.path.exists(registro), f"A ação não foi registrada: {estado}")

        self.assertTrue(estado["modal"], "O olhar não abriu as configurações.")
        self.assertTrue(estado["ajustou"], "O olhar não ajustou o tempo.")
        self.assertTrue(estado["guardou"], "O olhar não fechou as configurações.")
        self.assertTrue(estado["agua"], "O olhar não ativou Quero água.")
        self.assertTrue(estado["encerrou"], "O olhar não encerrou a aplicação.")


if __name__ == "__main__":
    unittest.main()
