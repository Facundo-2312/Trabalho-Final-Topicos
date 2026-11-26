import unittest
from types import SimpleNamespace

from livremente.deteccao_facial import DetectorFacial
from livremente.olhar import MapeadorOlhar, PermanenciaOlhar


class OlhosTests(unittest.TestCase):
    def pontos(self):
        pontos = [SimpleNamespace(x=0.0, y=0.0) for _ in range(478)]
        for iris, canto1, canto2, superior, inferior in (
            (468, 33, 133, 159, 145),
            (473, 362, 263, 386, 374),
        ):
            pontos[canto1] = SimpleNamespace(x=0.2, y=0.5)
            pontos[canto2] = SimpleNamespace(x=0.6, y=0.5)
            pontos[superior] = SimpleNamespace(x=0.4, y=0.4)
            pontos[inferior] = SimpleNamespace(x=0.4, y=0.6)
            pontos[iris] = SimpleNamespace(x=0.3, y=0.5)
        return pontos

    def test_normaliza_posicao_das_duas_iris(self):
        x, y = DetectorFacial.posicao_olhos(self.pontos())
        self.assertAlmostEqual(x, 0.25)
        self.assertAlmostEqual(y, 0.5)

    def test_olhos_fechados_ou_sem_landmarks_sao_rejeitados(self):
        pontos = self.pontos()
        pontos[145].y = pontos[159].y
        self.assertIsNone(DetectorFacial.posicao_olhos(pontos))
        self.assertIsNone(DetectorFacial.posicao_olhos(pontos[:468]))


class MapeadorTests(unittest.TestCase):
    def test_calibra_e_estima_ponto_da_tela(self):
        mapeador = MapeadorOlhar()
        olhos = [(x, y) for y in (0.2, 0.5, 0.8) for x in (0.2, 0.5, 0.8)]
        alvos = [(2 * x - 0.1, y + 0.1) for x, y in olhos]
        mapeador.calibrar(olhos, alvos)
        x, y = mapeador.estimar((0.4, 0.6))
        self.assertAlmostEqual(x, 0.7)
        self.assertAlmostEqual(y, 0.7)
        self.assertIsNone(mapeador.estimar(None))

    def test_rejeita_calibracao_sem_movimento_ou_incoerente(self):
        mapeador = MapeadorOlhar()
        with self.assertRaises(ValueError):
            mapeador.calibrar([(0.5, 0.5)] * 4, [(0, 0), (1, 0), (0, 1), (1, 1)])
        with self.assertRaises(ValueError):
            mapeador.calibrar([(0, 0), (1, 0), (0, 1), (1, 1)],
                               [(0, 0), (1, 0), (0, 1), (0, 0)])


class PermanenciaTests(unittest.TestCase):
    def test_confirma_uma_vez_e_exige_sair_do_alvo(self):
        controle = PermanenciaOlhar()
        self.assertEqual(controle.atualizar("agua", 0, 2), (0.0, None))
        self.assertEqual(controle.atualizar("agua", 1, 2), (0.5, None))
        self.assertEqual(controle.atualizar("agua", 2, 2), (1.0, "agua"))
        self.assertEqual(controle.atualizar("agua", 4, 2), (0.0, None))
        controle.atualizar(None, 5, 2)
        controle.atualizar("agua", 6, 2)
        self.assertEqual(controle.atualizar("agua", 8, 2), (1.0, "agua"))

    def test_perda_de_deteccao_cancela_e_nao_libera_repeticao(self):
        controle = PermanenciaOlhar()
        controle.atualizar("agua", 0, 2)
        controle.interromper()
        self.assertEqual(controle.atualizar("agua", 3, 2), (0.0, None))
        self.assertEqual(controle.atualizar("agua", 5, 2), (1.0, "agua"))
        controle.interromper()
        self.assertEqual(controle.atualizar("agua", 8, 2), (0.0, None))

    def test_mudar_de_alvo_reinicia_o_tempo(self):
        controle = PermanenciaOlhar()
        controle.atualizar("ajuda", 0, 2)
        self.assertEqual(controle.atualizar("agua", 1.9, 2), (0.0, None))
        self.assertEqual(controle.atualizar("agua", 3.9, 2), (1.0, "agua"))


if __name__ == "__main__":
    unittest.main()
