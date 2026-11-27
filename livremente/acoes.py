"""Respostas dos comandos acessíveis e integração opcional por webhook."""

import os
import json
from http.client import HTTPException
from urllib.error import URLError
from urllib.request import Request, urlopen


def executar_acao(comando):
    """Retorna uma resposta visível e envia luz opcionalmente para uma API local."""
    respostas = {
        "Preciso de ajuda": "Pedido de ajuda registrado. Avise um cuidador.",
        "Quero água": "Pedido de água registrado.",
        "Acender luz": "Comando registrado (modo de demonstração).",
    }

    if comando not in respostas:
        return "Comando não reconhecido."

    if comando == "Acender luz":
        webhook = os.environ.get("LIVEMENTE_LUZ_WEBHOOK")
        if webhook:
            try:
                requisicao = Request(
                    webhook,
                    data=json.dumps({"comando": "acender_luz"}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen(requisicao, timeout=2):
                    return "Comando enviado para o dispositivo de iluminação."
            except (HTTPException, OSError, TimeoutError, URLError, ValueError):
                return "Não foi possível comunicar com o dispositivo de iluminação."

    return respostas[comando]
