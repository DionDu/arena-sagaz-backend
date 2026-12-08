"""Schema `jogo_gamao` - a extensao de PARTIDA, de JOGADA e de RECUSA do 6o jogo.

CONTEXTO
--------
O Gamao (spec 014 do frontend, versao 1.7.0) e o sexto jogo da Arena Sagaz. Como
os anteriores, ele grava a partida e a jogada GENERICAS em `partida.tb001_partida`
/ `partida.tb002_jogada`, e o que e so dele num schema proprio. Esta migracao cria
esse schema, no molde do `jogo_xadrez` (0039), exatamente como
`specs/014-jogo-gamao/data-model.md` §2 (validado pelo dono em 08/12/2026, T003,
DECISOES §8zzzz104).

NOTA DE ACENTUACAO: este arquivo nao usa acentos, seguindo a convencao local das
migracoes (0009 em diante). O resto do projeto e acentuado normalmente.

O QUE ELA FAZ, E SO ISSO
------------------------
`CREATE SCHEMA`, `CREATE TABLE`, `INSERT` nas dimensoes, `CREATE INDEX` e
`CREATE VIEW`. Nenhuma tabela, coluna ou view existente e tocada (RF-GAM-263): a
1.6.1 em campo nao ve nada disto.

A PARTIDA SE REPRODUZ VEZ A VEZ, TAMBEM NO PADRAO INTERNACIONAL (§2.0)
---------------------------------------------------------------------
O pedido do dono na T003: a partida tem de ser reproduzivel inteira, vez a vez, e
onde houver padrao internacional ele e seguido. Ao lado do nosso texto (a lingua do
motor, `co_posicao_*` e `co_movimentos`) entram as formas padrao, escritas pelo
MESMO motor na mesma chamada (operacao `padrao`, motor 0.7.0):

- o GNU Backgammon ID (`Position ID:Match ID`, 14 + 1 + 12 = 27 caracteres): a
  posicao inicial na partida e a situacao de cada vez (as pedras, quem joga e os
  dados que cairam);
- a notacao padrao da jogada (`8/5* 6/5`, `bar/22`, `6/off`), sem abreviar;
- as roladas de abertura do "Sorte", inclusive os empates (`44,26`);
- a recusa no vocabulario padrao: o lugar na numeracao de quem tocou, com `bar`
  e `off`.

AS SETE DIMENSOES
-----------------
O mesmo numero diz a mesma coisa que no `jogo_xadrez`: `tb901` a regra da recusa,
`tb902` o motivo de parada da busca (os MESMOS numeros), `tb903` a regra x
modalidade, `tb904` o inicio, `tb905` o motivo do fim, `tb906` a acao da CPU. A
`tb907` (a situacao da vez) e nova: no gamao a vez pode passar sem escolha. Seis
tem o sentinela `9999` (a licao da 0011: sem ele, um app MAIS NOVO que o backend
estoura a FK e o evento fica preso na fila do aparelho para sempre); a `tb903` e
de relacionamento e nao o tem.
"""

from typing import Sequence, Union

from alembic import op

# A revisao tem 22 caracteres; o limite do `alembic_version.version_num` e 32.
# ⚠️ O numero e o proximo livre na `main` do dia em que foi escrito (08/12/2026,
# depois da 0041). Se outra migracao entrar antes do merge, ele anda.
revision: str = "0042_schema_jogo_gamao"
down_revision: Union[str, None] = "0041_desafio_xadrez_duas_espias"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Cria o schema `jogo_gamao`: sete dimensoes, tres fatos, um indice, onze views."""
    op.execute("CREATE SCHEMA IF NOT EXISTS jogo_gamao")

    # ══ DIMENSOES ══════════════════════════════════════════════════════════

    # ── tb901: por que o movimento nao foi aceito ───────────────────────────
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb901_regra_recusa (
            nu_regra SMALLINT    PRIMARY KEY,
            co_regra VARCHAR(30) NOT NULL UNIQUE,
            no_regra VARCHAR(60) NOT NULL
        )
        """
    )

    # Os 10 codigos que o MOTOR emite (`src/recusa.rs`, `CODIGOS`, na mesma
    # ordem), mais o sentinela. ⚠️ A lista e a do motor, e nao a de um documento:
    # `test_regras_recusa_gamao.py` le o fonte e pede cada regra ao executavel.
    #
    # ⚠️ Um `nu_regra` NUNCA muda de significado depois de gravado. Acrescentar e
    # migracao nova; reescrever o sentido de um existente falsifica o historico.
    op.execute(
        """
        INSERT INTO jogo_gamao.tb901_regra_recusa (nu_regra, co_regra, no_regra) VALUES
            (1,    'nao_e_sua_pedra',             'A pedra e do adversario'),
            (2,    'pedra_do_meio_primeiro',      'Primeiro a pedra do meio'),
            (3,    'sem_destino_com_esses_dados', 'Sem destino com esses dados'),
            (4,    'triangulo_trancado',          'Triangulo trancado'),
            (5,    'ainda_nao_pode_tirar',        'Ainda nao pode tirar'),
            (6,    'tirar_so_a_mais_longe',       'So a pedra mais longe sai'),
            (7,    'precisa_usar_os_dois',        'Um dado ficaria sem uso'),
            (8,    'precisa_usar_o_maior',        'Tem de usar o dado maior'),
            (9,    'dados_usados',                'Os dados ja foram usados'),
            (10,   'nao_e_sua_vez',               'Nao e a sua vez'),
            (9999, 'desconhecido',                'Desconhecido')
        """
    )

    # ── tb902: por que a busca parou (os MESMOS numeros do xadrez) ──────────
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb902_motivo_parada_busca (
            nu_motivo_parada_busca SMALLINT    PRIMARY KEY,
            co_motivo_parada_busca VARCHAR(20) NOT NULL UNIQUE,
            no_motivo_parada_busca VARCHAR(60) NOT NULL
        )
        """
    )

    # A busca do gamao e de tamanho fixo (RF-GAM-060): so tres motivos acontecem.
    # O 2 (`nos`), o 3 (`tempo`) e o 6 (`base_finais`) ficam RESERVADOS com o
    # mesmo sentido do xadrez e das damas, para nunca dizerem outra coisa aqui.
    # (A tabela da retirada e parte da avaliacao, e nao "base de finais".)
    op.execute(
        """
        INSERT INTO jogo_gamao.tb902_motivo_parada_busca
            (nu_motivo_parada_busca, co_motivo_parada_busca, no_motivo_parada_busca) VALUES
            (1,    'profundidade', 'Terminou a profundidade'),
            (4,    'decidido',     'Vitoria na cara'),
            (5,    'lance_unico',  'Jogada unica: nao houve busca'),
            (9999, 'desconhecido', 'Desconhecido')
        """
    )

    # ── tb903: em quais modalidades cada regra recusa ───────────────────────
    #
    # A modalidade numa tabela de relacionamento, e nunca como sufixo do codigo
    # (V-9 das damas). Hoje sao as dez regras x a unica modalidade.
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb903_regra_modalidade (
            nu_regra      SMALLINT    NOT NULL
                REFERENCES jogo_gamao.tb901_regra_recusa(nu_regra),
            co_modalidade VARCHAR(30) NOT NULL,
            PRIMARY KEY (nu_regra, co_modalidade)
        )
        """
    )
    op.execute(
        """
        INSERT INTO jogo_gamao.tb903_regra_modalidade (nu_regra, co_modalidade) VALUES
            (1,  'tradicional'),
            (2,  'tradicional'),
            (3,  'tradicional'),
            (4,  'tradicional'),
            (5,  'tradicional'),
            (6,  'tradicional'),
            (7,  'tradicional'),
            (8,  'tradicional'),
            (9,  'tradicional'),
            (10, 'tradicional')
        """
    )

    # ── tb904: de onde a partida comecou (os MESMOS numeros do xadrez) ──────
    #
    # O gamao tem um inicio so (RF-GAM-153): o 2 (`adiantado`) fica RESERVADO.
    # ⚠️ O `tradicional` DAQUI (a montagem inicial) e o `tradicional` da `tb903`
    # (a modalidade) sao palavras iguais para coisas diferentes. O cadeado do
    # literal da modalidade (R-19) olha o codigo do app, do motor e do job; isto
    # e dado do banco.
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb904_inicio_partida (
            nu_inicio SMALLINT    PRIMARY KEY,
            co_inicio VARCHAR(20) NOT NULL UNIQUE,
            no_inicio VARCHAR(60) NOT NULL
        )
        """
    )
    op.execute(
        """
        INSERT INTO jogo_gamao.tb904_inicio_partida (nu_inicio, co_inicio, no_inicio) VALUES
            (1,    'tradicional',  'Montagem inicial'),
            (3,    'desafio',      'Posicao publicada do desafio'),
            (9999, 'desconhecido', 'Desconhecido')
        """
    )

    # ── tb905: como a partida terminou ──────────────────────────────────────
    #
    # A partida comum acaba quando alguem tira as 15 pedras; a do desafio, ao
    # cumprir a meta ou ao fim das J jogadas (RF-GAM-211, 240). "Quantas
    # tentativas pararam por falta de jogada" e a pergunta da curadoria.
    # `NULL` na partida = nao terminou pelo tabuleiro (abandonada ou expirada).
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb905_motivo_fim (
            nu_motivo_fim SMALLINT    PRIMARY KEY,
            co_motivo_fim VARCHAR(30) NOT NULL UNIQUE,
            no_motivo_fim VARCHAR(60) NOT NULL
        )
        """
    )
    op.execute(
        """
        INSERT INTO jogo_gamao.tb905_motivo_fim (nu_motivo_fim, co_motivo_fim, no_motivo_fim) VALUES
            (1,    'tirou_as_15',       'Tirou as 15 pedras'),
            (2,    'meta_cumprida',     'Desafio: meta cumprida'),
            (3,    'jogadas_esgotadas', 'Desafio: acabaram as jogadas'),
            (9999, 'desconhecido',      'Desconhecido')
        """
    )

    # ── tb906: por que a CPU escolheu aquela jogada ─────────────────────────
    #
    # Os MESMOS numeros do xadrez no que e igual. O 4 e o "mate em um" com o
    # sentido do gamao: tirar a ultima pedra, o golpe final que nenhum nivel
    # deixa passar (RF-GAM-072). `NULL` na jogada = vez da pessoa.
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb906_jogada_acao (
            nu_acao SMALLINT    PRIMARY KEY,
            co_acao VARCHAR(30) NOT NULL UNIQUE,
            no_acao VARCHAR(60) NOT NULL
        )
        """
    )
    op.execute(
        """
        INSERT INTO jogo_gamao.tb906_jogada_acao (nu_acao, co_acao, no_acao) VALUES
            (1,    'busca_melhor',    'Busca - melhor jogada'),
            (2,    'erro_sorteado',   'Erro sorteado entre as plausiveis'),
            (3,    'cegueira',        'Nao viu a pedra sozinha (cegueira)'),
            (4,    'vitoria_na_cara', 'Filtro: tirou a ultima pedra'),
            (5,    'jogada_unica',    'So havia uma jogada'),
            (9999, 'desconhecido',    'Desconhecido')
        """
    )

    # ── tb907: a vez teve escolha? (sem precedente no xadrez) ───────────────
    #
    # No gamao a vez pode passar sem escolha (RF-GAM-131), e o PRD pede o motivo
    # no log (RF-GAM-261). ⚠️ O `timeout_auto` NAO entra aqui: ele e a ORIGEM da
    # decisao e mora em `partida.tb901_jogada_origem_decisao`. A situacao e o que
    # a vez permitia; as duas colunas sao independentes.
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb907_situacao_vez (
            nu_situacao_vez SMALLINT    PRIMARY KEY,
            co_situacao_vez VARCHAR(20) NOT NULL UNIQUE,
            no_situacao_vez VARCHAR(60) NOT NULL
        )
        """
    )
    op.execute(
        """
        INSERT INTO jogo_gamao.tb907_situacao_vez (nu_situacao_vez, co_situacao_vez, no_situacao_vez) VALUES
            (1,    'escolheu',     'Havia escolha'),
            (2,    'sem_escolha',  'So havia um jeito de jogar'),
            (3,    'sem_jogada',   'Sem jogada possivel: a vez passou'),
            (9999, 'desconhecido', 'Desconhecido')
        """
    )

    # ══ FATOS ══════════════════════════════════════════════════════════════

    # ── tb001: a extensao 1:1 da partida ────────────────────────────────────
    #
    # · `co_versao_motor` no formato composto da 0014: `rust_0.7.0` hoje.
    # · `co_posicao_inicial`: a montagem inicial (partida comum) ou a posicao
    #   publicada (desafio), no texto canonico do motor (research R-03). Com
    #   `nu_semente_partida`, `nu_roladas_abertura` e as vezes, reconstroi a
    #   partida inteira, COM OS DADOS (RF-GAM-041).
    # · `co_gnubg_id_inicial`: a mesma posicao no padrao, com a vez do
    #   `co_jogador_inicial` e os dados ainda por rolar.
    # · `co_quem_comeca` + `nu_roladas_abertura` + `co_jogador_inicial`: com
    #   "Sorte", quantas roladas de abertura houve CONTANDO a que decidiu (1 =
    #   decidiu na 1a), e quem ganhou; com `j1`/`j2`, `0` e o lado escolhido. No
    #   desafio, `j1` e `0` (a pessoa sempre comeca).
    # · `co_dados_abertura`: as roladas de abertura em texto, dois digitos cada
    #   (o dado do J1 e o do J2), INCLUSIVE os empates: `44,26`. Redundante com a
    #   semente DE PROPOSITO (§2.0). Cabem 53 roladas em 160 caracteres; 53 empates
    #   seguidos tem chance de 1 em 6^52.
    # · `nu_semente_partida` OBRIGATORIA (no xadrez e anulavel): sem ela nao ha
    #   dados (RF-GAM-041).
    # · Sem `co_cor_j1`: no gamao o J1 e sempre azul e o tabuleiro nunca gira.
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb001_partida (
            id_partida          UUID PRIMARY KEY
                REFERENCES partida.tb001_partida(id_partida) ON DELETE CASCADE,
            co_versao_motor     VARCHAR(60)  NOT NULL,
            co_versao_contrato  VARCHAR(20)  NOT NULL,
            nu_inicio           SMALLINT     NOT NULL
                REFERENCES jogo_gamao.tb904_inicio_partida(nu_inicio),
            co_posicao_inicial  VARCHAR(160) NOT NULL,
            co_gnubg_id_inicial VARCHAR(27)  NOT NULL,
            co_quem_comeca      VARCHAR(10)  NOT NULL,
            nu_roladas_abertura SMALLINT     NOT NULL DEFAULT 0,
            co_dados_abertura   VARCHAR(160),
            co_jogador_inicial  SMALLINT     NOT NULL,
            nu_motivo_fim       SMALLINT
                REFERENCES jogo_gamao.tb905_motivo_fim(nu_motivo_fim),
            nu_semente_partida  BIGINT       NOT NULL,
            js_extra            JSONB,
            -- O GNU Backgammon ID: 14 caracteres do Position ID, dois-pontos e 12
            -- do Match ID, do alfabeto do base64 (sem o `=` de enchimento). ⚠️ A
            -- expressao vai escrita por extenso, e nao num f-string: os cadeados
            -- leem o SQL pela arvore do Python e perderiam o miolo dele.
            CONSTRAINT ck_gamao_gnubg_id_inicial
                CHECK (co_gnubg_id_inicial ~ '^[A-Za-z0-9+/]{14}:[A-Za-z0-9+/]{12}$'),
            CONSTRAINT ck_gamao_quem_comeca CHECK (co_quem_comeca IN ('j1', 'j2', 'sorte')),
            CONSTRAINT ck_gamao_roladas_abertura CHECK (nu_roladas_abertura >= 0),
            -- Roladas de abertura so existem com "Sorte".
            CONSTRAINT ck_gamao_roladas_so_com_sorte
                CHECK (nu_roladas_abertura = 0 OR co_quem_comeca = 'sorte'),
            CONSTRAINT ck_gamao_dados_abertura
                CHECK (co_dados_abertura ~ '^[1-6][1-6](,[1-6][1-6])*$'),
            CONSTRAINT ck_gamao_abertura_so_com_sorte
                CHECK ((co_dados_abertura IS NOT NULL) = (co_quem_comeca = 'sorte')),
            -- Cada rolada sao 2 digitos e a virgula entre elas: 3 por rolada - 1.
            CONSTRAINT ck_gamao_abertura_conta
                CHECK (co_dados_abertura IS NULL
                       OR length(co_dados_abertura) = 3 * nu_roladas_abertura - 1),
            CONSTRAINT ck_gamao_jogador_inicial CHECK (co_jogador_inicial IN (1, -1))
        )
        """
    )

    # ── tb002: a extensao 1:1 da jogada (uma linha por VEZ) ─────────────────
    #
    # ⚠️ No gamao, uma linha de `partida.tb002_jogada` e uma VEZ inteira (a
    # rolada e os 0 a 4 movimentos), e nao um movimento: a unidade do relogio, do
    # "Voltar jogada", do desafio (J) e do replay (RF-GAM-210, 261).
    # · `co_posicao_antes` em TODA vez (V-3): sem arbitro em Python, o SQL e o
    #   replay leem a posicao daqui. `co_gnubg_id_antes`: a mesma situacao no
    #   padrao, com os dados que cairam; colado num programa de gamao, abre a vez
    #   como a pessoa a viu.
    # · `nu_rolada`, `nu_dado_1`, `nu_dado_2`: o numero da rolada (R-05) e os
    #   dados, redundantes com a semente DE PROPOSITO.
    # · `co_movimentos` (a lista interna, `13-8,8-5`) e `co_jogada_padrao`
    #   (`8/5* 6/5`, sem abreviar; a pior tem 31 caracteres): vazios juntos na vez
    #   sem jogada.
    # · As contagens vem dos FATOS do motor (R-13), para a gestao sem o executavel.
    # · Telemetria anulavel: `NULL` = vez da pessoa. `nu_avaliacao_j1` no
    #   referencial do J1 (V-11); `nu_semente` e a da VEZ, nao a da partida.
    # · Sem a posicao depois: ela e a `co_posicao_antes` da vez seguinte.
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb002_jogada (
            id_jogada                UUID PRIMARY KEY
                REFERENCES partida.tb002_jogada(id_jogada) ON DELETE CASCADE,
            co_jogador               SMALLINT     NOT NULL,
            co_posicao_antes         VARCHAR(160) NOT NULL,
            co_gnubg_id_antes        VARCHAR(27)  NOT NULL,
            nu_rolada                SMALLINT     NOT NULL,
            nu_dado_1                SMALLINT     NOT NULL,
            nu_dado_2                SMALLINT     NOT NULL,
            co_movimentos            VARCHAR(80)  NOT NULL,
            co_jogada_padrao         VARCHAR(40)  NOT NULL,
            qt_movimentos            SMALLINT     NOT NULL,
            nu_situacao_vez          SMALLINT     NOT NULL
                REFERENCES jogo_gamao.tb907_situacao_vez(nu_situacao_vez),
            qt_pedras_comidas        SMALLINT     NOT NULL DEFAULT 0,
            qt_entradas_do_meio      SMALLINT     NOT NULL DEFAULT 0,
            qt_pedras_tiradas        SMALLINT     NOT NULL DEFAULT 0,
            nu_acao                  SMALLINT
                REFERENCES jogo_gamao.tb906_jogada_acao(nu_acao),
            qt_posicoes_avaliadas    INTEGER,
            nu_profundidade_atingida SMALLINT,
            nu_motivo_parada_busca   SMALLINT
                REFERENCES jogo_gamao.tb902_motivo_parada_busca(nu_motivo_parada_busca),
            nu_tempo_busca_ms        INTEGER,
            nu_avaliacao_j1          INTEGER,
            nu_semente               BIGINT,
            co_motor_busca           VARCHAR(10),
            js_extra                 JSONB,
            CONSTRAINT ck_gamao_jogador CHECK (co_jogador IN (1, -1)),
            CONSTRAINT ck_gamao_gnubg_id_antes
                CHECK (co_gnubg_id_antes ~ '^[A-Za-z0-9+/]{14}:[A-Za-z0-9+/]{12}$'),
            CONSTRAINT ck_gamao_rolada CHECK (nu_rolada >= 0),
            CONSTRAINT ck_gamao_dados CHECK (nu_dado_1 BETWEEN 1 AND 6 AND nu_dado_2 BETWEEN 1 AND 6),
            CONSTRAINT ck_gamao_qt_movimentos CHECK (qt_movimentos BETWEEN 0 AND 4),
            -- O mesmo CHECK do xadrez e das damas. Hoje sempre 'rust'.
            CONSTRAINT ck_gamao_motor_busca
                CHECK (co_motor_busca IS NULL OR co_motor_busca IN ('dart', 'rust')),
            -- Na vez sem jogada nao ha movimento; com movimento, nao e "sem jogada".
            CONSTRAINT ck_gamao_sem_jogada
                CHECK ((nu_situacao_vez = 3) = (qt_movimentos = 0) OR nu_situacao_vez = 9999),
            -- A dupla tem ate 4 movimentos; a rolada comum, ate 2.
            CONSTRAINT ck_gamao_movimentos_da_rolada
                CHECK (qt_movimentos <= CASE WHEN nu_dado_1 = nu_dado_2 THEN 4 ELSE 2 END),
            -- As duas escritas da jogada ficam vazias juntas (a vez sem jogada).
            CONSTRAINT ck_gamao_jogada_padrao
                CHECK ((co_jogada_padrao = '') = (co_movimentos = '')),
            -- Vez da CPU (com posicoes avaliadas) tem de trazer a semente: sem ela,
            -- a jogada nao se reproduz no replay nem no servidor.
            CONSTRAINT ck_gamao_semente_da_cpu
                CHECK (qt_posicoes_avaliadas IS NULL OR nu_semente IS NOT NULL)
        )
        """
    )

    # ── tb003: os movimentos que a regra barrou ─────────────────────────────
    #
    # O lugar e o NUMERO DO TRIANGULO NA NUMERACAO DE QUEM TOCOU, com `bar` e
    # `off`: o vocabulario da notacao padrao (§2.0). Quem converte e o motor, na
    # resposta da `recusa` (`de_padrao`, `para_padrao`). Na numeracao de quem
    # joga, o mesmo numero quer dizer o mesmo lugar do caminho de cada lado (o
    # `6` e sempre a borda da reta final de quem tocou). Por isso `co_`.
    #
    # ⚠️ A ARMADILHA DE LEITURA e a mesma do xadrez: `nu_ordem` e a vez que ESTAVA
    # SENDO JOGADA, e que pode nunca acontecer. Por isso a FK aponta para a
    # PARTIDA, e a `vw003_recusa` usa `LEFT JOIN`. Teto de 50 recusas por partida,
    # contado pelo app. `co_destino` NULL = so tocou a pedra.
    op.execute(
        """
        CREATE TABLE jogo_gamao.tb003_recusa (
            id_recusa    UUID PRIMARY KEY,
            id_partida   UUID NOT NULL
                REFERENCES partida.tb001_partida(id_partida) ON DELETE CASCADE,
            nu_ordem     SMALLINT   NOT NULL,
            nu_sequencia SMALLINT   NOT NULL,
            co_origem    VARCHAR(4) NOT NULL,
            co_destino   VARCHAR(4),
            nu_regra     SMALLINT   NOT NULL
                REFERENCES jogo_gamao.tb901_regra_recusa(nu_regra),
            dh_recusa    TIMESTAMPTZ NOT NULL,
            CONSTRAINT ck_gamao_recusa_origem
                CHECK (co_origem ~ '^([1-9]|1[0-9]|2[0-4]|bar)$'),
            CONSTRAINT ck_gamao_recusa_destino
                CHECK (co_destino IS NULL OR co_destino ~ '^([1-9]|1[0-9]|2[0-4]|off)$'),
            CONSTRAINT uq_gamao_recusa UNIQUE (id_partida, nu_ordem, nu_sequencia)
        )
        """
    )

    # ══ INDICE ═════════════════════════════════════════════════════════════
    #
    # As tabelas 1:1 nao precisam (a PK e a coluna do JOIN). A recusa e
    # consultada POR PARTIDA, e a PK dela e o `id_recusa`.
    op.execute(
        "CREATE INDEX ix_gamao_recusa_partida "
        "ON jogo_gamao.tb003_recusa (id_partida)"
    )

    # ══ VIEWs - le-se SEMPRE pela VIEW (regra do ecossistema) ══════════════
    #
    # As das dimensoes sao `SELECT *`: dimensao nao ganha coluna. ⚠️ As de FATO
    # listam as colunas uma a uma (a licao da 0017: uma VIEW com `SELECT *`
    # congela a lista de colunas na criacao, e uma coluna nova some calada dela).
    for dimensao in (
        "tb901_regra_recusa",
        "tb902_motivo_parada_busca",
        "tb903_regra_modalidade",
        "tb904_inicio_partida",
        "tb905_motivo_fim",
        "tb906_jogada_acao",
        "tb907_situacao_vez",
    ):
        # `tb901_...` -> `vw901_...`: o mesmo numero e o mesmo nome.
        visao = "vw" + dimensao[2:]
        op.execute(
            f"CREATE VIEW jogo_gamao.{visao} AS SELECT * FROM jogo_gamao.{dimensao}"
        )

    # A partida com o inicio e o motivo do fim POR EXTENSO.
    op.execute(
        """
        CREATE VIEW jogo_gamao.vw001_partida AS
        SELECT p.id_partida,
               p.co_versao_motor,
               p.co_versao_contrato,
               p.nu_inicio,
               i.co_inicio,
               p.co_posicao_inicial,
               p.co_gnubg_id_inicial,
               p.co_quem_comeca,
               p.nu_roladas_abertura,
               p.co_dados_abertura,
               p.co_jogador_inicial,
               p.nu_motivo_fim,
               f.co_motivo_fim,
               p.nu_semente_partida,
               p.js_extra
          FROM jogo_gamao.tb001_partida p
          LEFT JOIN jogo_gamao.tb904_inicio_partida i ON i.nu_inicio = p.nu_inicio
          LEFT JOIN jogo_gamao.tb905_motivo_fim f ON f.nu_motivo_fim = p.nu_motivo_fim
        """
    )

    # A vez com a situacao, o motivo de parada e a acao POR EXTENSO.
    op.execute(
        """
        CREATE VIEW jogo_gamao.vw002_jogada AS
        SELECT j.id_jogada,
               j.co_jogador,
               j.co_posicao_antes,
               j.co_gnubg_id_antes,
               j.nu_rolada,
               j.nu_dado_1,
               j.nu_dado_2,
               j.co_movimentos,
               j.co_jogada_padrao,
               j.qt_movimentos,
               j.nu_situacao_vez,
               s.co_situacao_vez,
               j.qt_pedras_comidas,
               j.qt_entradas_do_meio,
               j.qt_pedras_tiradas,
               j.nu_acao,
               a.co_acao,
               j.qt_posicoes_avaliadas,
               j.nu_profundidade_atingida,
               j.nu_motivo_parada_busca,
               m.co_motivo_parada_busca,
               j.nu_tempo_busca_ms,
               j.nu_avaliacao_j1,
               j.nu_semente,
               j.co_motor_busca,
               j.js_extra
          FROM jogo_gamao.tb002_jogada j
          LEFT JOIN jogo_gamao.tb907_situacao_vez s ON s.nu_situacao_vez = j.nu_situacao_vez
          LEFT JOIN jogo_gamao.tb902_motivo_parada_busca m
                 ON m.nu_motivo_parada_busca = j.nu_motivo_parada_busca
          LEFT JOIN jogo_gamao.tb906_jogada_acao a ON a.nu_acao = j.nu_acao
        """
    )

    # A recusa com a regra por extenso, a modalidade, e a jogada do mesmo
    # `nu_ordem` (se aconteceu). ⚠️ `LEFT JOIN` em TODOS os lados, como no
    # xadrez: a recusa PODE SER ORFA por construcao, e um INNER apagaria
    # exatamente as que mais interessam.
    op.execute(
        """
        CREATE VIEW jogo_gamao.vw003_recusa AS
        SELECT r.id_recusa,
               r.id_partida,
               r.nu_ordem,
               r.nu_sequencia,
               r.co_origem,
               r.co_destino,
               r.nu_regra,
               g.co_regra,
               g.no_regra,
               r.dh_recusa,
               p.co_variante AS co_modalidade,
               j.id_jogada,
               -- A recusa aconteceu numa modalidade onde a regra NEM EXISTE?
               -- Se vier `true`, e defeito de tela, e nao comportamento do jogo.
               NOT EXISTS (
                   SELECT 1
                     FROM jogo_gamao.tb903_regra_modalidade m
                    WHERE m.nu_regra = r.nu_regra
                      AND m.co_modalidade = p.co_variante
               ) AS ic_regra_impossivel_na_modalidade
          FROM jogo_gamao.tb003_recusa r
          LEFT JOIN jogo_gamao.tb901_regra_recusa g ON g.nu_regra = r.nu_regra
          LEFT JOIN partida.tb001_partida p ON p.id_partida = r.id_partida
          LEFT JOIN partida.tb002_jogada j
                 ON j.id_partida = r.id_partida AND j.nu_ordem = r.nu_ordem
        """
    )

    # A leitura de campo do SC-004: as vezes da CPU com o tempo da busca, as
    # posicoes avaliadas, a partida e quem jogava. (O xadrez tem aqui a
    # `vw004_parada_por_tempo`; no gamao nao ha parada por tempo, e o que se
    # acompanha e quanto o Tex leva no aparelho.)
    op.execute(
        """
        CREATE VIEW jogo_gamao.vw004_tempo_de_busca AS
        SELECT x.id_jogada,
               g.id_partida,
               g.nu_ordem,
               g.dh_jogada,
               p.id_usuario,
               p.co_dificuldade,
               p.dh_inicio,
               x.qt_posicoes_avaliadas,
               x.nu_profundidade_atingida,
               x.nu_tempo_busca_ms,
               x.co_motor_busca
          FROM jogo_gamao.tb002_jogada x
          JOIN partida.tb002_jogada g ON g.id_jogada = x.id_jogada
          JOIN partida.tb001_partida p ON p.id_partida = g.id_partida
         WHERE x.nu_tempo_busca_ms IS NOT NULL
        """
    )


def downgrade() -> None:
    """Derruba o schema inteiro.

    ⚠️ **So para o ambiente local.** Nunca rodar em `prd` - ha usuarios reais, e
    o `CASCADE` levaria junto as partidas de gamao ja gravadas. E o unico lugar
    deste arquivo onde um `DROP` aparece, e o teste de migracao aditiva ignora o
    `downgrade()` exatamente por isso.
    """
    op.execute("DROP SCHEMA IF EXISTS jogo_gamao CASCADE")
