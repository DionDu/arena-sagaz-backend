"""A `legal/1.0/` não muda (spec 013, B9; SC-005).

A versão 1.0 é o texto que todos os jogadores aceitaram até a virada para a 1.1, e
é servida com `Cache-Control: immutable`. O resumo SHA-256 dos nove arquivos de
01/12/2026 fica escrito aqui. A 1.1 nasce numa pasta nova.

As quebras de linha são normalizadas antes da conta: o Git entrega os arquivos com
CRLF no Windows e LF no resto.
"""
import hashlib
from pathlib import Path

import pytest

PASTA = Path(__file__).resolve().parents[2] / "legal" / "1.0"

RESUMOS = {
    "en/exclusao-conta.md": "884fbf2e570a8fee242dab911b42532dd434f10b0030c1ebc9c4ec336002433b",
    "en/privacidade.md": "e590d5345aa40aca76cbe3d4b3a19f1767224436a841ac30df419cce73fcc946",
    "en/termos.md": "8d27080a9f9ef3f1a64a327168457da155b974b85c09641693716a436bc2cda7",
    "es/exclusao-conta.md": "abe020286d77c1875f4a40d96effff2ce7963696384b2cb1180ee575c67ca066",
    "es/privacidade.md": "ace67d16f71ed0d96aea9d3709e88f737cd86d7a31e92f4deeacc0b6314465b0",
    "es/termos.md": "9fadd488ca64c0a90335f2f26691b8e6d7b449fb5f1e70c77de3fa55005c1632",
    "pt/exclusao-conta.md": "be7e6be2f6f544b86ec73b3940408b3dcb90acbab20eee22aa1806d3ec6fe127",
    "pt/privacidade.md": "a575b913c9b0c5816ff604a8088886129ba8181059150e609e64473c4b33a18c",
    "pt/termos.md": "f4087115bc56fee7de61a09c04414516e50bbbec4ccaf8f381ce7385f2deaffe",
}


def test_os_arquivos_sao_os_nove():
    achados = {
        p.relative_to(PASTA).as_posix() for p in PASTA.rglob("*") if p.is_file()
    }
    assert achados == set(RESUMOS)


@pytest.mark.parametrize("caminho", sorted(RESUMOS))
def test_o_texto_nao_mudou(caminho: str):
    dados = (PASTA / caminho).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(dados).hexdigest() == RESUMOS[caminho]
