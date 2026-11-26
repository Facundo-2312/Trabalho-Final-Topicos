"""Respostas demonstrativas dos comandos acessíveis."""


def executar_acao(comando):
    """Retorna uma resposta visível; não controla dispositivos físicos."""
    respostas = {
        "Preciso de ajuda": "Pedido de ajuda registrado. Avise um cuidador.",
        "Quero água": "Pedido de água registrado.",
        "Acender luz": "Comando registrado (modo de demonstração).",
    }
    return respostas.get(comando, "Comando não reconhecido.")
