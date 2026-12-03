"""Calibração e confirmação por permanência e piscada."""

import numpy as np

from livremente.config import TEMPO_OLHAR_MS


class MapeadorOlhar:
    def __init__(self):
        self._coeficientes = None

    def calibrar(self, olhos, alvos):
        if len(olhos) != len(alvos) or len(olhos) < 3:
            raise ValueError("A calibração precisa de pelo menos três pontos.")
        olhos = np.asarray(olhos, dtype=float)
        alvos = np.asarray(alvos, dtype=float)
        if (olhos.shape != (len(olhos), 2) or alvos.shape != olhos.shape
                or not np.isfinite(olhos).all() or not np.isfinite(alvos).all()):
            raise ValueError("Amostras de calibração inválidas.")
        if np.min(np.std(olhos, axis=0)) < 0.002:
            raise ValueError("Não foi detectado movimento suficiente dos olhos.")
        matriz = np.column_stack((olhos, np.ones(len(olhos))))
        coeficientes, _, posto, _ = np.linalg.lstsq(matriz, alvos, rcond=None)
        erro = np.sqrt(np.mean(np.sum((matriz @ coeficientes - alvos) ** 2, axis=1)))
        if posto < 3 or erro > 0.25:
            raise ValueError("Calibração imprecisa. Tente novamente.")
        self._coeficientes = coeficientes

    def estimar(self, olhos):
        if self._coeficientes is None or olhos is None:
            return None
        ponto = np.asarray((*olhos, 1.0), dtype=float) @ self._coeficientes
        if not np.isfinite(ponto).all():
            return None
        return float(ponto[0]), float(ponto[1])


class PermanenciaOlhar:
    def __init__(self):
        self.bloqueado = None
        self.interromper()

    def resetar(self):
        self.bloqueado = None
        self.interromper()

    def interromper(self):
        self.alvo = None
        self.inicio = None
        self.esperando_piscada = False
        self.pausa_inicio = None
        self.fechamento_inicio = None
        self.ultimo_instante = None

    def atualizar(self, alvo, agora, estado_olhos, duracao=TEMPO_OLHAR_MS / 1000):
        """Retorna progresso e alvo confirmado após uma piscada deliberada."""
        if estado_olhos not in ("aberto", "fechado", "transição"):
            self.interromper()
            return 0.0, None
        if self.alvo is not None:
            if agora - self.ultimo_instante > 1.0 + 1e-9:
                self.interromper()
            else:
                self.ultimo_instante = agora
        if estado_olhos != "aberto":
            if self.alvo is None:
                return 0.0, None
            if self.pausa_inicio is None:
                self.pausa_inicio = agora
            if estado_olhos == "fechado" and self.fechamento_inicio is None:
                self.fechamento_inicio = agora
            if agora - self.pausa_inicio > 0.8:
                self.interromper()
                return 0.0, None
            return min(1.0, max(0.0, (self.pausa_inicio - self.inicio) / duracao)), None

        if alvo != self.bloqueado:
            self.bloqueado = None
        if alvo is None or alvo == self.bloqueado:
            self.interromper()
            return 0.0, None
        if alvo != self.alvo:
            self.interromper()
            self.alvo = alvo
            self.inicio = agora
            self.ultimo_instante = agora
        elif self.pausa_inicio is not None:
            if agora - self.pausa_inicio > 0.8:
                self.interromper()
                self.alvo = alvo
                self.inicio = agora
                self.ultimo_instante = agora
                return 0.0, None
            fechamento = self.fechamento_inicio
            confirmou = (self.esperando_piscada and fechamento is not None
                         and 0.05 <= agora - fechamento <= 0.8
                         and agora - self.pausa_inicio <= 0.8)
            self.inicio += agora - self.pausa_inicio
            self.pausa_inicio = None
            self.fechamento_inicio = None
            if confirmou:
                self.bloqueado = alvo
                self.interromper()
                return 1.0, alvo
        progresso = min(1.0, max(0.0, (agora - self.inicio) / duracao))
        if progresso >= 1.0:
            self.esperando_piscada = True
        return progresso, None
