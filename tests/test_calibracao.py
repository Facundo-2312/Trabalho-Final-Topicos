import unittest

from livremente.calibracao import ColetorCalibracao


class ColetorCalibracaoTests(unittest.TestCase):
    def test_precisa_completar_a_quantidade_de_amostras(self):
        coletor = ColetorCalibracao(quantidade=3)
        self.assertIsNone(coletor.adicionar((0.1, 0.2)))
        self.assertIsNone(coletor.adicionar((0.2, 0.3)))
        posicao = coletor.adicionar((0.3, 0.4))
        self.assertEqual(posicao, (0.2, 0.3))

    def test_resetar_descarta_amostras(self):
        coletor = ColetorCalibracao(quantidade=3)
        coletor.adicionar((1.0, 1.0))
        coletor.resetar()
        self.assertIsNone(coletor.adicionar((0.1, 0.1)))

    def test_calibra_tambem_posicao_e_dimensoes_do_rosto(self):
        coletor = ColetorCalibracao(quantidade=2)
        coletor.adicionar((0.1, 0.2, 0.4, 0.5, 0.3, 0.4))
        posicao = coletor.adicionar((0.3, 0.4, 0.6, 0.7, 0.5, 0.6))
        self.assertEqual(posicao, (0.2, 0.3, 0.5, 0.6, 0.4, 0.5))


if __name__ == "__main__":
    unittest.main()
