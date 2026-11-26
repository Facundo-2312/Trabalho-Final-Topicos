import unittest

from livremente.navegacao import interpretar_movimento


class InterpretarMovimentoTests(unittest.TestCase):
    def test_deslocamento_dentro_do_limiar_nao_define_direcao(self):
        self.assertIsNone(interpretar_movimento(0.1, -0.12))

    def test_reconhece_os_quatro_movimentos(self):
        self.assertEqual(interpretar_movimento(0.3, 0.05), "direita")
        self.assertEqual(interpretar_movimento(-0.3, 0.05), "esquerda")
        self.assertEqual(interpretar_movimento(0.03, -0.3), "cima")
        self.assertEqual(interpretar_movimento(0.03, 0.3), "baixo")

    def test_prioriza_o_eixo_com_maior_deslocamento(self):
        self.assertEqual(interpretar_movimento(0.2, -0.4), "cima")


if __name__ == "__main__":
    unittest.main()