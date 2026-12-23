"""A escrita em `log.tb005_uso_tutorial` (T054 da spec 015).

Uma operação só, e ela é um **upsert** (`INSERT ... ON CONFLICT DO UPDATE`): cria a
linha, ou junta o que chegou ao que já estava. O app manda a mesma linha mais de uma
vez (ela sobe com o tutorial aberto e sobe de novo quando ele acaba), a rede repete
e troca a ordem dos pedidos, e o resultado tem de ser um só (RF-TUT-065, 084).

⚠️ **O SQL mora em constantes do módulo**, e não dentro do método. É o que deixa:

* o teste rodá-lo de verdade num SQLite de memória, com as trocas do que o SQLite
  escreve de outro jeito num lugar só (`banco_de_aparelho_sqlite.py`);
* o `scripts/conferir_uso_do_tutorial.py` rodar as MESMAS expressões do reenvio
  contra o Postgres do `des`, num `SELECT` com valores escritos, sem precisar da
  tabela e sem gravar nada.
"""
from __future__ import annotations

import json
from typing import Any, Mapping, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# ═══════════════════════════════════════════════════════════════════════════
# O que muda quando a linha já existe
# ═══════════════════════════════════════════════════════════════════════════
#
# Dentro do `DO UPDATE`, `t` é a linha que está no banco e `EXCLUDED` é a que
# chegou e bateu na chave (o nome é do Postgres).

#: O passo máximo que fica: o maior dos dois, sem passar do total GRAVADO. O
#: `LEAST` existe porque `qt_passos` não muda no reenvio: um pedido com outro total
#: estouraria o `ck004`.
_PASSO_MAXIMO = (
    "GREATEST(t.nu_passo_maximo, LEAST(EXCLUDED.nu_passo_maximo, t.qt_passos))"
)

#: O maior tempo de cada passo. `jsonb_each_text` abre um JSON em linhas
#: `(key, value)`; os dois se empilham, `GROUP BY` junta os do mesmo passo, e
#: `jsonb_object_agg` fecha tudo num JSON de novo. O `COALESCE` é para dois JSON
#: vazios: sem linha nenhuma, a agregação daria NULL, que a coluna recusa.
_TEMPOS = """(
            SELECT COALESCE(jsonb_object_agg(p.passo, p.ms), '{}'::jsonb)
              FROM (SELECT j.key AS passo, MAX(CAST(j.value AS BIGINT)) AS ms
                      FROM (SELECT key, value FROM jsonb_each_text(t.js_tempo_passos)
                            UNION ALL
                            SELECT key, value FROM jsonb_each_text(EXCLUDED.js_tempo_passos)
                           ) j
                     GROUP BY j.key
                   ) p
           )"""

#: Cada coluna que o reenvio muda, com a expressão. ⚠️ **As que não estão aqui
#: ficam como na primeira vez**, e a que mais importa é `id_usuario`: só o INSERT
#: escreve a pessoa. Com ela aqui, o reenvio de uma linha de convidado depois do
#: login lhe daria dono, e um reenvio atrasado traria de volta a pessoa que a
#: exclusão de conta apagou (RF-TUT-067, 116).
REENVIO: Mapping[str, str] = {
    # Preenche se estava vazia, e depois não muda. O `CASE` protege o `ck003`: a
    # origem gravada não muda, e a linha aberta pelo botão nunca tem resposta.
    "co_resposta_convite": (
        "CASE WHEN t.co_origem = 'convite' "
        "THEN COALESCE(t.co_resposta_convite, EXCLUDED.co_resposta_convite) END"
    ),
    "nu_passo_maximo": _PASSO_MAXIMO,
    # Recalculado do passo que FICOU, e não copiado do que chegou.
    "ic_concluido": f"({_PASSO_MAXIMO} = t.qt_passos)",
    "js_tempo_passos": _TEMPOS,
    "dh_fim": "GREATEST(t.dh_fim, EXCLUDED.dh_fim)",
}

#: As colunas que o INSERT escreve: todas menos `dh_registro`, que é do banco.
COLUNAS = (
    "id_uso_tutorial",
    "id_aparelho",
    "id_usuario",
    "co_jogo",
    "co_variante",
    "nu_versao_tutorial",
    "co_personagem",
    "co_origem",
    "co_modo",
    "co_resposta_convite",
    "qt_passos",
    "nu_passo_maximo",
    "ic_concluido",
    "js_tempo_passos",
    "dh_inicio",
    "dh_fim",
    "nu_offset_minuto",
    "co_versao_app",
    "co_idioma",
)

#: O upsert inteiro. ⚠️ O `WHERE` do fim é a trava do aparelho (RF-TUT-117): a
#: linha de outro aparelho bate na chave, não casa, e o `RETURNING` volta vazio, sem
#: erro. A lista de parâmetros sai de [COLUNAS], e nenhum valor entra no texto.
SQL_GRAVAR_USO = (
    f"INSERT INTO log.tb005_uso_tutorial AS t ({', '.join(COLUNAS)})\n"
    "VALUES ("
    + ", ".join(
        # O JSONB viaja como texto, e o `CAST` o converte: a forma que o projeto usa.
        "CAST(:js_tempo_passos AS JSONB)" if coluna == "js_tempo_passos" else f":{coluna}"
        for coluna in COLUNAS
    )
    + ")\nON CONFLICT (id_uso_tutorial) DO UPDATE SET\n    "
    + ",\n    ".join(f"{coluna} = {expressao}" for coluna, expressao in REENVIO.items())
    + "\nWHERE t.id_aparelho = EXCLUDED.id_aparelho\nRETURNING id_uso_tutorial"
)


class RepositorioUsoTutorial:
    """Grava o uso do tutorial. Quem abre e fecha a transação é o serviço."""

    def __init__(self, sessao: AsyncSession) -> None:
        self.sessao = sessao

    async def gravar(
        self, *, id_aparelho: str, id_usuario: Optional[str], colunas: Mapping[str, Any]
    ) -> bool:
        """Cria a linha do uso, ou junta o que chegou à que já existe.

        ⚠️ **Uma linha por chamada**, e não um `INSERT` com o lote inteiro: com o
        mesmo `id` duas vezes, o Postgres recusa um `INSERT` só ("ON CONFLICT DO
        UPDATE command cannot affect row a second time"). Uma a uma, a segunda é um
        reenvio como outro qualquer.

        Args:
            id_aparelho: a instalação que mandou. A linha dela já tem de existir em
                `log.tb003_aparelho` (o serviço garante): a FK a exige.
            id_usuario: a pessoa autenticada, ou `None` para o convidado. Só conta se
                a linha nascer agora.
            colunas: o que o modelo leu do corpo (`UsoDoTutorial.colunas`).

        Returns:
            `True` se a linha foi gravada ou já estava igual; `False` se ela é de
            outro aparelho, e aí nada mudou.
        """
        resultado = await self.sessao.execute(
            text(SQL_GRAVAR_USO),
            {
                **colunas,
                "id_aparelho": id_aparelho,
                "id_usuario": id_usuario,
                "js_tempo_passos": json.dumps(colunas["js_tempo_passos"], sort_keys=True),
            },
        )
        return resultado.first() is not None
