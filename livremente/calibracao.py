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
        eixo_x = sum(amostra[0] for amostra in self._amostras) / self.quantidade
        eixo_y = sum(amostra[1] for amostra in self._amostras) / self.quantidade
        self._amostras = []
        return round(eixo_x, 6), round(eixo_y, 6)
