"""O uso do tutorial: uma linha por convite mostrado ou tutorial aberto.

Revision ID: 0044_uso_tutorial
Revises: 0043_desafio_gamao
Create Date: 2026-12-23

═══════════════════════════════════════════════════════════════════════════
O QUE ESTA MIGRACAO FAZ
═══════════════════════════════════════════════════════════════════════════

Cria, no schema `log`, a tabela do `data-model.md` §1 da spec 015, validado pelo
dono na folha de aval do Momento 1 (23/12/2026, §8zzzz146):

- `log.tb005_uso_tutorial`: uma linha por convite mostrado ou tutorial aberto,
  nos seis jogos;
- tres indices (o da FK, o da exclusao de conta e o da consulta do painel);
- `log.vw005_uso_tutorial`, com as vinte colunas LISTADAS (a licao da 0017: uma
  view com `SELECT *` congela as colunas do dia em que nasceu).

Ela responde a uma pergunta so: o tutorial funciona? Quantos aceitam o convite,
ate que passo vao, em que passo param e quanto tempo cada passo toma.

═══════════════════════════════════════════════════════════════════════════
DE QUEM E A LINHA
═══════════════════════════════════════════════════════════════════════════

⚠️ **Do APARELHO que a criou, e nao da pessoa.** O convidado tambem ve o
tutorial, e e dele a resposta que mais interessa. Por isso:

- `id_aparelho` tem FK para `log.tb003_aparelho`, com `ON DELETE CASCADE`, como
  na `tb004`. Quem grava garante antes a linha do aparelho;
- `id_usuario` nao tem FK (o precedente da 0016) e e `NULL` no convidado. ⚠️ A
  consequencia: a exclusao de conta nao o esvazia em cascata nenhuma. Quem o
  esvazia e `api/conta/repositorio.py::remover_dados_vinculados`, e por isso
  esta migracao vem ANTES do deploy da API que tem esse `UPDATE`.

A chave (`id_uso_tutorial`) e gerada pelo app ao abrir: e ela que faz o reenvio
cair na mesma linha. O upsert mora em `api/tutoriais/repositorio.py`.

═══════════════════════════════════════════════════════════════════════════
ADITIVA, COMO MANDA A REGRA DESDE A 0011
═══════════════════════════════════════════════════════════════════════════

So `CREATE TABLE`, `CREATE INDEX`, `CREATE VIEW` e `COMMENT`: nada existente e
tocado, nenhuma linha e lida. `test_migracoes_aditivas.py` recusa qualquer
`DROP` no `upgrade()`, e `test_migracao_uso_tutorial_bate_com_data_model.py`
confere cada coluna contra o documento que o dono validou.

⚠️ **Aplicada pelo dono** (escrita no banco e comando dele): no `des` no
Momento 2 e no `prd` no Momento 3, depois do backup e antes do deploy
(`specs/015-tutoriais-e-historico/guia-producao.md`, no frontend).
"""

from typing import Sequence, Union

from alembic import op

# A revisao tem 17 caracteres; o limite do `alembic_version.version_num` e 32.
revision: str = "0044_uso_tutorial"
down_revision: Union[str, None] = "0043_desafio_gamao"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Cria a tabela do uso do tutorial, os tres indices e a view."""
    op.execute(
        """
        CREATE TABLE log.tb005_uso_tutorial (
            -- A CHAVE, gerada pelo app ao abrir: o reenvio cai na mesma linha.
            id_uso_tutorial      UUID         PRIMARY KEY,
            -- O dono da linha: so ele a atualiza (RF-TUT-117).
            id_aparelho          UUID         NOT NULL
                REFERENCES log.tb003_aparelho(id_aparelho) ON DELETE CASCADE,
            -- Quem estava logado ao abrir. NULL = convidado. Sem FK, como na
            -- tb004, e por isso a exclusao de conta o esvazia a mao.
            id_usuario           UUID,

            -- O QUE FOI ENSINADO, E POR QUEM.
            -- ⚠️ `co_jogo` nao tem CHECK com a lista de jogos: o 7o jogo pediria
            -- um ALTER. Quem recusa codigo desconhecido e a API, como em
            -- `partida.tb001_partida`.
            co_jogo              VARCHAR(30)  NOT NULL,
            -- O codigo que o log da partida ja usa (a Velha e `3x3`).
            co_variante          VARCHAR(30)  NOT NULL,
            -- Sobe quando muda a lista de passos ou o que um passo ensina: e o
            -- que impede a consulta de somar dois roteiros diferentes.
            nu_versao_tutorial   SMALLINT     NOT NULL,
            co_personagem        VARCHAR(10)  NOT NULL,

            -- COMO A PESSOA CHEGOU.
            co_origem            VARCHAR(15)  NOT NULL,
            -- NULL na tela de escolha, onde ainda nao ha partida.
            co_modo              VARCHAR(20),
            -- NULL pelo botao, ou se o app fechou com o convite na tela.
            co_resposta_convite  VARCHAR(10),

            -- ATE ONDE ELA FOI. A chegada e o passo 1 e entra no total; passo
            -- maximo 0 quer dizer uma coisa so: nenhum passo apareceu.
            qt_passos            SMALLINT     NOT NULL,
            nu_passo_maximo      SMALLINT     NOT NULL DEFAULT 0,
            -- Quem calcula e o servidor; o ck005 o amarra ao passo maximo.
            ic_concluido         BOOLEAN      NOT NULL DEFAULT FALSE,
            -- {"objetivo": 5100, ...}: milissegundos por passo, pelo
            -- identificador do passo, so com o app na frente.
            js_tempo_passos      JSONB        NOT NULL DEFAULT '{}'::jsonb,

            -- QUANDO, no relogio do aparelho, com o fuso da pessoa.
            dh_inicio            TIMESTAMPTZ  NOT NULL,
            dh_fim               TIMESTAMPTZ  NOT NULL,
            nu_offset_minuto     SMALLINT,
            -- A versao e o idioma de quando o tutorial foi VISTO, e nao os de
            -- quando a linha subiu: ela pode esperar dias por rede.
            co_versao_app        VARCHAR(20)  NOT NULL,
            co_idioma            VARCHAR(5),
            -- A 1a vez que o SERVIDOR viu a linha (`now()` daqui).
            dh_registro          TIMESTAMPTZ  NOT NULL DEFAULT now(),

            CONSTRAINT ck001_origem
                CHECK (co_origem IN ('convite', 'botao_partida', 'botao_escolha')),
            CONSTRAINT ck002_modo
                CHECK (co_modo IS NULL OR co_modo IN ('vs_cpu', 'pvp_local', 'desafio')),
            CONSTRAINT ck003_resposta
                CHECK (co_resposta_convite IS NULL
                       OR (co_origem = 'convite'
                           AND co_resposta_convite IN ('aceito', 'recusado'))),
            CONSTRAINT ck004_passos
                CHECK (qt_passos > 0 AND nu_passo_maximo BETWEEN 0 AND qt_passos),
            CONSTRAINT ck005_concluido
                CHECK (ic_concluido = (nu_passo_maximo = qt_passos))
        )
        """
    )

    # ── Os indices, e cada um responde a uma pergunta que se vai fazer ───────
    #
    # 1. "as linhas deste aparelho" - a FK. O Postgres nao indexa sozinho o lado
    #    que aponta, e a cascata varreria a tabela.
    op.execute("CREATE INDEX ix_uso_tutorial_aparelho ON log.tb005_uso_tutorial (id_aparelho)")
    # 2. "as linhas desta pessoa" - a exclusao de conta.
    op.execute("CREATE INDEX ix_uso_tutorial_usuario ON log.tb005_uso_tutorial (id_usuario)")
    # 3. "este jogo, nesta versao do tutorial" - a consulta do painel.
    op.execute(
        "CREATE INDEX ix_uso_tutorial_jogo "
        "ON log.tb005_uso_tutorial (co_jogo, nu_versao_tutorial)"
    )

    # Convencao do projeto: servicos LEEM pela VIEW e ESCREVEM na tabela.
    # ⚠️ Colunas LISTADAS, na ordem da tabela: o cadeado confere que sao todas.
    op.execute(
        """
        CREATE VIEW log.vw005_uso_tutorial AS
        SELECT u.id_uso_tutorial,
               u.id_aparelho,
               u.id_usuario,
               u.co_jogo,
               u.co_variante,
               u.nu_versao_tutorial,
               u.co_personagem,
               u.co_origem,
               u.co_modo,
               u.co_resposta_convite,
               u.qt_passos,
               u.nu_passo_maximo,
               u.ic_concluido,
               u.js_tempo_passos,
               u.dh_inicio,
               u.dh_fim,
               u.nu_offset_minuto,
               u.co_versao_app,
               u.co_idioma,
               u.dh_registro
          FROM log.tb005_uso_tutorial u
        """
    )

    op.execute(
        """
        COMMENT ON TABLE log.tb005_uso_tutorial IS
        'Uma linha por convite mostrado ou tutorial aberto, nos seis jogos (app '
        '1.8.0 em diante). A linha e do APARELHO que a criou. id_usuario sem FK: '
        'NULL = convidado; so o INSERT o escreve, e a exclusao de conta o esvazia.'
        """
    )


def downgrade() -> None:
    # ⚠️ `DROP` aqui e legitimo: o `downgrade()` nunca roda em producao (existe
    # para o ambiente local) e o cadeado de migracao aditiva o ignora de
    # proposito. O schema `log` nao sai: ele e da 0005. A view vem antes da
    # tabela, porque depende dela; os indices saem com a tabela.
    op.execute("DROP VIEW IF EXISTS log.vw005_uso_tutorial")
    op.execute("DROP TABLE IF EXISTS log.tb005_uso_tutorial")
