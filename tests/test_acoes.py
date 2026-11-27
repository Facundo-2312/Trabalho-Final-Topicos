import unittest
import os
from unittest.mock import patch
from urllib.error import URLError

from livremente.acoes import executar_acao


class ExecutarAcaoTests(unittest.TestCase):
    def test_respostas_dos_comandos_da_demonstracao(self):
        self.assertEqual(
            executar_acao("Preciso de ajuda"),
            "Pedido de ajuda registrado. Avise um cuidador.",
        )
        self.assertEqual(executar_acao("Quero água"), "Pedido de água registrado.")
        self.assertEqual(
            executar_acao("Acender luz"),
            "Comando registrado (modo de demonstração).",
        )

    def test_comando_desconhecido_tem_resposta_em_portugues(self):
        self.assertEqual(executar_acao("desconhecido"), "Comando não reconhecido.")

    def test_integracao_de_luz_sem_webhook_permanece_na_demonstracao(self):
        os.environ.pop("LIVEMENTE_LUZ_WEBHOOK", None)
        self.assertEqual(
            executar_acao("Acender luz"),
            "Comando registrado (modo de demonstração).",
        )

    def test_falha_do_webhook_informa_que_a_luz_nao_foi_acionada(self):
        with patch.dict(os.environ, {"LIVEMENTE_LUZ_WEBHOOK": "http://localhost/luz"}):
            with patch("livremente.acoes.urlopen", side_effect=URLError("offline")):
                self.assertEqual(
                    executar_acao("Acender luz"),
                    "Não foi possível comunicar com o dispositivo de iluminação.",
                )


if __name__ == "__main__":
    unittest.main()