import unittest
from types import SimpleNamespace

from livremente.deteccao_facial import DetectorFacial
from livremente.navegacao import deslocamento_cabeca, indice_seguinte, interpretar_movimento


class InterpretarMovimentoTests(unittest.TestCase):
    def test_deslocamento_do_rosto_altera_posicao_da_cabeca(self):
        pontos = [SimpleNamespace(x=0.5, y=0.5) for _ in range(455)]
        for indice, x, y in (
            (1, 0.5, 0.5), (234, 0.3, 0.5), (454, 0.7, 0.5),
            (10, 0.5, 0.25), (152, 0.5, 0.75),
        ):
            pontos[indice] = SimpleNamespace(x=x, y=y)
        inicial = DetectorFacial.posicao_cabeca(pontos)
        for ponto in pontos:
            ponto.x += 0.08
        deslocada = DetectorFacial.posicao_cabeca(pontos)
        self.assertNotEqual(inicial, deslocada)
        x, y = deslocamento_cabeca(deslocada, inicial)
        self.assertAlmostEqual(x, 0.2)
        self.assertAlmostEqual(y, 0)
        self.assertEqual(interpretar_movimento(x, y), "direita")

    def test_rotacao_sem_deslocar_o_rosto_continua_detectada(self):
        centro = (0.0, 0.0, 0.5, 0.5, 0.4, 0.5)
        posicao = (-0.2, 0.0, 0.5, 0.5, 0.4, 0.5)
        x, y = deslocamento_cabeca(posicao, centro)
        self.assertEqual(interpretar_movimento(x, y), "esquerda")

    def test_rosto_pequeno_demais_nao_permite_normalizacao(self):
        pontos = [SimpleNamespace(x=0.5, y=0.5) for _ in range(455)]
        self.assertIsNone(DetectorFacial.posicao_cabeca(pontos))

    def test_deslocamento_dentro_do_limiar_nao_define_direcao(self):
        self.assertIsNone(interpretar_movimento(0.1, -0.12))

    def test_reconhece_os_quatro_movimentos(self):
        self.assertEqual(interpretar_movimento(0.3, 0.05), "direita")
        self.assertEqual(interpretar_movimento(-0.3, 0.05), "esquerda")
        self.assertEqual(interpretar_movimento(0.03, -0.3), "cima")
        self.assertEqual(interpretar_movimento(0.03, 0.3), "baixo")

    def test_prioriza_o_eixo_com_maior_deslocamento(self):
        self.assertEqual(interpretar_movimento(0.2, -0.4), "cima")

    def test_navegacao_circular_avanca_e_retorna(self):
        self.assertEqual(indice_seguinte(0, 3, "direita"), 1)
        self.assertEqual(indice_seguinte(2, 3, "direita"), 0)
        self.assertEqual(indice_seguinte(0, 3, "esquerda"), 2)
        self.assertEqual(indice_seguinte(2, 3, "esquerda"), 1)
        self.assertEqual(indice_seguinte(0, 3, 1), 1)
        self.assertEqual(indice_seguinte(0, 3, -1), 2)

    def test_navegacao_circular_sem_opcoes(self):
        self.assertIsNone(indice_seguinte(0, 0, "direita"))


if __name__ == "__main__":
    unittest.main()