"""O Desafio do Dia do gamao: os cinco tipos e as seis medidas.

Revision ID: 0043_desafio_gamao
Revises: 0042_schema_jogo_gamao
Create Date: 2026-12-08

═══════════════════════════════════════════════════════════════════════════
O QUE ESTA MIGRACAO FAZ
═══════════════════════════════════════════════════════════════════════════

So INSERT em duas dimensoes que ja existem (`data-model.md` §3 da spec 014,
validado pelo dono na folha de aval de 08/12/2026, T003, §8zzzz104):

- `desafio.tb901_tipo_desafio`: os tipos 80 a 84, todos do jogo `gamao`. A faixa
  80 deixa livres os numeros dos jogos que ja existem (40-51 o Quatro, 60-71 o
  xadrez, o maior em uso, da 0041). Conferida livre contra o head no dia em que
  esta migracao foi escrita (08/12/2026, depois da 0041 e da 0042).
- `desafio.tb902_catalogo_feito`: as medidas 80 a 85 (10 o Pontinhos, 20 a velha,
  30 as damas, 40 as de sessao, 50 o Quatro, 60-79 o xadrez).

⚠️ **"Jogadas usadas" nao e medida nova**: e o feito comum `lances_do_jogador`,
porque no gamao um lance da fita e a vez inteira (research R-29).

⚠️ **Tipo no banco nao e tipo no ar.** O INSERT dos cinco entra de uma vez; cada
tipo so ganha receita no job depois de calibrar (as 60 partidas, R-30), e o que
nao calibrar fica sem receita, como os tipos 7 e 10 das damas.

⚠️ **As seis medidas nascem nos DOIS lados na mesma resposta** (T910): aqui e em
`arena-sagaz-frontend/lib/core/feitos/catalogo_feitos.dart`, com o manifesto
`contratos/catalogo_feitos.json` regerado (cadeado 4,
`tests/unitarios/test_catalogo_feito_paridade.py`).

⚠️ **As escolhas da T003 que NAO viram DDL aqui**: o desafio do gamao grava a
posicao em `co_formato_posicao = 'fen'`, no sentido que o xadrez ja usou ("o
texto de posicao do proprio jogo", item 14), e os ajustes de P e J ate calibrar
ficam no log do job e num diario da maquina do dono, sem tabela (item 15).

⚠️ **Aplicada pelo dono** (escrita no banco e comando dele): no `des` na fase 2,
antes de o job gerar o 1o desafio de gamao, junto com a 0042; no `prd` na fase 6,
depois do backup. O app antigo nunca manda estes numeros, e o job so os usa com as
receitas prontas.
"""

from typing import Sequence, Union

from alembic import op

# A revisao tem 18 caracteres; o limite do `alembic_version.version_num` e 32.
revision: str = "0043_desafio_gamao"
down_revision: Union[str, None] = "0042_schema_jogo_gamao"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Acrescenta os cinco tipos e as seis medidas do gamao."""
    op.execute(
        """
        INSERT INTO desafio.tb901_tipo_desafio
            (nu_tipo_desafio, co_tipo_desafio, no_tipo_desafio, co_jogo) VALUES
            (  80, 'gamao_comer',   'Coma pedras do adversario', 'gamao'),
            (  81, 'gamao_trancar', 'Pilhas na sua reta final',  'gamao'),
            (  82, 'gamao_tirar',   'Tire pedras do tabuleiro',  'gamao'),
            (  83, 'gamao_escapar', 'Deixe as marcadas a salvo', 'gamao'),
            (  84, 'gamao_pilha',   'Monte uma pilha',           'gamao')
        """
    )
    # A direcao e a leitura natural (a regra 2 do catalogo): mais pedras comidas,
    # tiradas, trancadas, empilhadas ou a salvo e melhor. As do adversario em jogo
    # tambem sao `maior_melhor` como MEDIDA de quanto ele ainda tem a fazer; quem
    # le "quanto maior a vitoria" e o XP, que a usa so na vitoria.
    op.execute(
        """
        INSERT INTO desafio.tb902_catalogo_feito
            (nu_feito, co_feito, no_feito, co_unidade, co_direcao,
             co_procedencia, co_jogo) VALUES
            (  80, 'pedras_comidas',               'Pedras comidas',
                'contagem', 'maior_melhor', 'tabuleiro', 'gamao'),
            (  81, 'pedras_tiradas',               'Pedras tiradas',
                'contagem', 'maior_melhor', 'tabuleiro', 'gamao'),
            (  82, 'pilhas_na_reta_final',         'Pilhas na reta final',
                'contagem', 'maior_melhor', 'tabuleiro', 'gamao'),
            (  83, 'maior_pilha',                  'Maior pilha',
                'contagem', 'maior_melhor', 'tabuleiro', 'gamao'),
            (  84, 'marcadas_a_salvo',             'Marcadas a salvo',
                'contagem', 'maior_melhor', 'tabuleiro', 'gamao'),
            (  85, 'pedras_do_adversario_em_jogo', 'Pedras do adversario em jogo',
                'contagem', 'maior_melhor', 'tabuleiro', 'gamao')
        """
    )


def downgrade() -> None:
    """Tira as linhas.

    ⚠️ Um desafio publicado aponta para o tipo, e o extrato de XP para a medida
    (chave estrangeira): o `DELETE` recusaria. O downgrade so cabe antes de o job
    gerar o primeiro desafio do gamao.
    """
    op.execute(
        "DELETE FROM desafio.tb902_catalogo_feito WHERE nu_feito BETWEEN 80 AND 85"
    )
    op.execute(
        "DELETE FROM desafio.tb901_tipo_desafio WHERE nu_tipo_desafio BETWEEN 80 AND 84"
    )
