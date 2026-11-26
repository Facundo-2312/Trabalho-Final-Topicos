import unittest
import os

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


if __name__ == "__main__":
    unittest.main()