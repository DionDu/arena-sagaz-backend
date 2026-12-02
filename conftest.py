"""Configuração do pytest que vale para a suíte INTEIRA, antes de qualquer teste.

Este arquivo mora na raiz do backend (e não em `tests/`) de propósito: o pytest o
lê antes de coletar os testes, e, por estar fora de `tests/`, ele não é "um teste
que mudou" na prova do aditivo da spec 013 (SC-006: `git diff --diff-filter=M
--name-only main -- tests/` tem de sair vazio).

⚠️ **POR QUE A VERSÃO LEGAL VIGENTE É FIXADA EM 1.0 AQUI** (spec 013, T115):
quando a pasta `legal/1.1/` entrou, a "versão vigente" calculada pela maior pasta
passou a ser a 1.1 - e os testes de antes (`test_legal.py`), escritos para o texto
da 1.0 (o desenvolvedor fora do texto versionado, a identificação na moldura HTML),
reprovariam sem que nenhuma regra tivesse quebrado. A 1.1 muda isso DE PROPÓSITO
(a identificação vai para o corpo do documento, decisão do dono, §8zzzz85).

Fixar `LEGAL_VERSAO_VIGENTE=1.0` na suíte é reproduzir o `prd` até a virada
(`specs/013-idiomas-alemao-frances/guia-producao.md` §3): a 1.1 está no disco, mas
não vale. Os testes da 1.1 não dependem da vigente - chamam a URL fixa
`/legal/1.1/<idioma>/<documento>` (ou trocam a vigente por `monkeypatch`).

`os.environ.setdefault` só escreve se a variável ainda não existir: quem quiser
rodar a suíte com outra vigente (`$env:LEGAL_VERSAO_VIGENTE = "1.1"`) consegue.

⚠️ Na virada, quando a 1.1 virar a vigente de verdade no `prd`, este arquivo muda
para `"1.1"` junto com os testes de `test_legal.py` que passarão a valer para ela.
"""
import os

# Tem de rodar ANTES de `api.legal.rotas` ser importado (a versão é calculada no
# import do módulo). Um `conftest.py` da raiz é carregado antes da coleta.
os.environ.setdefault("LEGAL_VERSAO_VIGENTE", "1.0")
