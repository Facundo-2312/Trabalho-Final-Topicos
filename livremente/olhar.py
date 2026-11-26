"""Calibração e seleção por permanência para o controle pelo olhar."""

import numpy as np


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
        self.alvo = None
        self.inicio = None
        self.bloqueado = None

    def resetar(self):
        self.alvo = None
        self.inicio = None
        self.bloqueado = None

    def interromper(self):
        self.alvo = None
        self.inicio = None

    def atualizar(self, alvo, agora, duracao):
        """Retorna progresso e alvo ativado; exige sair do alvo antes de repetir."""
        if alvo != self.bloqueado:
            self.bloqueado = None
        if alvo is None or alvo == self.bloqueado:
            self.alvo = None
            self.inicio = None
            return 0.0, None
        if alvo != self.alvo:
            self.alvo = alvo
            self.inicio = agora
        progresso = min(1.0, max(0.0, (agora - self.inicio) / duracao))
        if progresso >= 1.0:
            self.bloqueado = alvo
            self.alvo = None
            self.inicio = None
            return 1.0, alvo
        return progresso, None
