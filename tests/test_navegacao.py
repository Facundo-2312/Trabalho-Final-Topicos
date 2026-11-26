import unittest

from livremente.navegacao import indice_seguinte, interpretar_movimento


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