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

    def test_estado_distingue_abertura_piscada_e_dados_invalidos(self):
        pontos = self.pontos()
        self.assertEqual(DetectorFacial.estado_olhos(pontos), "aberto")
        pontos[145].y = pontos[159].y
        self.assertEqual(DetectorFacial.estado_olhos(pontos), "transição")
        pontos[374].y = pontos[386].y
        self.assertEqual(DetectorFacial.estado_olhos(pontos), "fechado")
        self.assertIsNone(DetectorFacial.estado_olhos(pontos[:468]))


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
    def test_tres_segundos_exigem_piscada_e_saida_antes_de_repetir(self):
        controle = PermanenciaOlhar()
        self.assertEqual(controle.atualizar("agua", 0, "aberto"), (0.0, None))
        controle.atualizar("agua", 1, "aberto")
        controle.atualizar("agua", 2, "aberto")
        self.assertEqual(controle.atualizar("agua", 2.99, "aberto"), (2.99 / 3, None))
        self.assertFalse(controle.esperando_piscada)
        self.assertEqual(controle.atualizar("agua", 3, "aberto"), (1.0, None))
        self.assertTrue(controle.esperando_piscada)
        self.assertEqual(controle.atualizar("agua", 3.1, "fechado"), (1.0, None))
        self.assertEqual(controle.atualizar("agua", 3.2, "aberto"), (1.0, "agua"))
        self.assertEqual(controle.atualizar("agua", 7, "aberto"), (0.0, None))
        controle.atualizar(None, 8, "aberto")
        controle.atualizar("agua", 9, "aberto")
        controle.atualizar("agua", 10, "aberto")
        controle.atualizar("agua", 11, "aberto")
        self.assertEqual(controle.atualizar("agua", 12, "aberto"), (1.0, None))

    def test_perda_de_deteccao_cancela_e_nao_libera_repeticao(self):
        controle = PermanenciaOlhar()
        controle.atualizar("agua", 0, "aberto")
        controle.atualizar("agua", 1, "aberto")
        controle.atualizar("agua", 2, "aberto")
        controle.atualizar("agua", 3, "aberto")
        controle.atualizar("agua", 3.1, "fechado")
        controle.atualizar(None, 3.15, None)
        self.assertEqual(controle.atualizar("agua", 3.2, "aberto"), (0.0, None))
        controle.atualizar("agua", 4.2, "aberto")
        controle.atualizar("agua", 5.2, "aberto")
        controle.atualizar("agua", 6.2, "aberto")
        controle.atualizar("agua", 6.3, "fechado")
        self.assertEqual(controle.atualizar("agua", 6.4, "aberto"), (1.0, "agua"))
        controle.interromper()
        self.assertEqual(controle.atualizar("agua", 8, "aberto"), (0.0, None))

    def test_mudar_de_alvo_reinicia_o_tempo(self):
        controle = PermanenciaOlhar()
        controle.atualizar("ajuda", 0, "aberto")
        controle.atualizar("ajuda", 1, "aberto")
        controle.atualizar("ajuda", 2, "aberto")
        controle.atualizar("ajuda", 3, "aberto")
        controle.atualizar("ajuda", 3.1, "fechado")
        self.assertEqual(controle.atualizar("agua", 3.2, "aberto"), (0.0, None))
        self.assertFalse(controle.esperando_piscada)

    def test_piscada_antes_do_aviso_pausa_tempo_sem_confirmar(self):
        controle = PermanenciaOlhar()
        controle.atualizar("agua", 0, "aberto")
        controle.atualizar("agua", 1, "transição")
        controle.atualizar("agua", 1.1, "fechado")
        self.assertEqual(controle.atualizar("agua", 1.2, "aberto"), (1 / 3, None))
        self.assertFalse(controle.esperando_piscada)
        controle.atualizar("agua", 2.2, "aberto")
        self.assertEqual(controle.atualizar("agua", 3.2, "aberto"), (1.0, None))

    def test_fechamento_longo_cancela_confirmacao(self):
        controle = PermanenciaOlhar()
        controle.atualizar("agua", 0, "aberto")
        controle.atualizar("agua", 1, "aberto")
        controle.atualizar("agua", 2, "aberto")
        controle.atualizar("agua", 3, "aberto")
        controle.atualizar("agua", 3.1, "fechado")
        self.assertEqual(controle.atualizar("agua", 4, "fechado"), (0.0, None))
        self.assertEqual(controle.atualizar("agua", 4.1, "aberto"), (0.0, None))

    def test_interrupcao_longa_sem_fotogramas_cancela_confirmacao(self):
        controle = PermanenciaOlhar()
        controle.atualizar("agua", 0, "aberto")
        controle.atualizar("agua", 1, "aberto")
        controle.atualizar("agua", 2, "aberto")
        controle.atualizar("agua", 3, "aberto")
        controle.atualizar("agua", 3.1, "fechado")
        self.assertEqual(controle.atualizar("agua", 4, "aberto"), (0.0, None))
        self.assertFalse(controle.esperando_piscada)

    def test_intervalo_sem_fotogramas_nao_conta_como_permanencia(self):
        controle = PermanenciaOlhar()
        controle.atualizar("agua", 0, "aberto")
        self.assertEqual(controle.atualizar("agua", 3, "aberto"), (0.0, None))
        self.assertFalse(controle.esperando_piscada)


if __name__ == "__main__":
    unittest.main()
