"""Calibração estável da posição neutra da cabeça."""


class ColetorCalibracao:
    def __init__(self, quantidade=24):
        self.quantidade = quantidade
        self._amostras = []

    def resetar(self):
        self._amostras = []

    def adicionar(self, posicao):
        if posicao is None:
            return None
        self._amostras.append(posicao)
        if len(self._amostras) < self.quantidade:
            return None
        posicao_media = tuple(
            round(sum(eixo) / self.quantidade, 6)
            for eixo in zip(*self._amostras)
        )
        self._amostras = []
        return posicao_media
