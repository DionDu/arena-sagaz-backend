//! A busca da jogada da CPU (T031 da spec 014; research.md R-06, R-08;
//! RF-GAM-034, RF-GAM-060).
//!
//! **Duas profundidades, as duas de tamanho fixo** (o relógio nunca decide nada,
//! R-06; o `tempo_ms` da resposta é só medido):
//!
//! - **profundidade 1** (a Cacau e a Pita): cada posição final distinta da vez
//!   ganha a nota da avaliação (`avaliacao.rs`), do ponto de vista de quem joga;
//! - **profundidade 2** (o Tex): as **N melhores** pela nota de profundidade 1 (N
//!   = `candidatas` do nível no contrato) ganham uma 2ª conta: para cada uma das
//!   21 roladas do adversário, a **melhor resposta dele** pela avaliação; a nota
//!   da candidata é a média dessas respostas, com o peso de cada rolada (2 em 36
//!   para as comuns, 1 em 36 para as duplas), **em inteiros** (R-06).
//!
//! Nesta tarefa a busca escolhe a de nota maior; o ruído dos níveis (o erro
//! sorteado e a cegueira da Cacau) é a T032, em `niveis.rs`, que usa as notas
//! daqui. A **vitória na cara** (uma jogada que tira a última pedra) vem antes de
//! qualquer conta, nos três níveis (RF-GAM-072).
//!
//! **O empate de notas** fica com a 1ª na ordem estável (as posições finais saem
//! do gerador ordenadas pelo texto canônico, R-06): o `>` estrito na escolha.
//!
//! **O que a busca nunca recebe**: a semente da partida e o número da rolada.
//! Quem garante é a fronteira (`despacho.rs`), que recusa o pedido com eles: a
//! CPU não vê dado futuro (RF-GAM-041).

use crate::avaliacao::{avaliar_com, VITORIA};
use crate::contrato::{Nivel, Pesos};
use crate::corrida::vencedor;
use crate::gerador::{jogadas, posicoes_finais, Jogada};
use crate::meta::{avanco, nota_dirigida, Meta};
use crate::posicao::{Jogador, Movimento, Posicao};
use crate::relogio::Cronometro;

/// A jogada escolhida e o que se sabe da escolha (a telemetria, R-08).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Escolha {
    /// Os movimentos (vazio = a vez não tem jogada).
    pub movimentos: Vec<Movimento>,
    /// Por que esta: `busca_melhor`, `vitoria_na_cara` ou `jogada_unica` (e, com
    /// os níveis da T032, `erro_sorteado` e `cegueira`).
    pub acao: &'static str,
    /// Quantas posições foram avaliadas (as finais da vez e, no Tex, as
    /// respostas do adversário).
    pub posicoes_avaliadas: u64,
    /// A profundidade da conta: 1, 2 ou 0 (nenhuma conta: jogada única ou
    /// vitória na cara).
    pub profundidade: u8,
    /// Por que parou: `profundidade`, `decidido` ou `lance_unico`.
    pub parada: &'static str,
    /// A nota da jogada escolhida, do ponto de vista do J1 (V-11 das damas).
    /// Com meta, é a nota dirigida (`meta.rs`: avanço × 4 000 000 + a nota).
    pub avaliacao_j1: i32,
    /// O tempo gasto, MEDIDO (não decide nada).
    pub tempo_ms: u64,
}

/// A nota de uma jogada da lista, pelo índice dela.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Nota {
    /// O índice da jogada na lista do gerador (a ordem estável).
    pub indice: usize,
    /// A nota, do ponto de vista de quem joga.
    pub nota: i32,
}

/// A média das 21 roladas com os pesos 2/36 (comuns) e 1/36 (duplas), em
/// inteiros: a soma em `i64` (não estoura: 36 × um milhão), dividida no fim com
/// o arredondamento do motor, o inteiro mais perto e o meio subindo. É a mesma
/// regra da tabela da retirada, agora para notas que podem ser negativas: a
/// `div_euclid` arredonda sempre para baixo (para −∞), também abaixo de zero,
/// onde a `/` do Rust arredondaria para zero.
pub fn media_ponderada(mut valor: impl FnMut([u8; 2]) -> i32) -> i32 {
    let mut soma = 0i64;
    for a in 1..=6u8 {
        for b in a..=6u8 {
            let peso = if a == b { 1 } else { 2 };
            soma += peso * i64::from(valor([a, b]));
        }
    }
    // O resultado volta a caber em i32: é uma média de valores i32.
    (soma + 18).div_euclid(36) as i32
}

/// A nota de profundidade 2 de uma posição `depois` (a vez é do adversário de
/// `quem`): a média, nas 21 roladas, da nota de `quem` depois da melhor resposta
/// do adversário. Soma em `contador` as posições avaliadas.
fn nota_com_resposta(depois: &Posicao, quem: Jogador, pesos: &Pesos, reta: u8, contador: &mut u64) -> i32 {
    // A partida já acabou nesta jogada: não há resposta.
    if let Some(v) = vencedor(depois) {
        return if v == quem { VITORIA } else { -VITORIA };
    }
    let adv = quem.outro();
    media_ponderada(|dados| {
        // Só as posições aonde a rolada leva (o caminho leve do gerador: sem os
        // movimentos, que a resposta do adversário não precisa).
        let respostas = posicoes_finais(depois, dados, reta);
        if respostas.is_empty() {
            // O adversário não tem jogada: a vez volta para `quem` com o mesmo
            // tabuleiro.
            let mut passou = depois.clone();
            passou.vez = quem;
            *contador += 1;
            return avaliar_com(&passou, quem, pesos, reta, false);
        }
        // O adversário escolhe pela nota DELE; a nota de `quem` é a mesma com o
        // sinal trocado (a avaliação é antissimétrica).
        let melhor_dele = respostas.iter().map(|r| avaliar_com(r, adv, pesos, reta, false)).max().unwrap();
        *contador += respostas.len() as u64;
        -melhor_dele
    })
}

/// As notas que um nível dá às jogadas da `lista` (de quem tem a vez em `pos`).
///
/// - profundidade 1: todas as jogadas, cada uma com a avaliação da posição final
///   (com a cegueira, se `cega`);
/// - profundidade 2: só as `candidatas` melhores pela profundidade 1 (todas, se
///   o contrato diz 0 ou mais que a lista), cada uma com a nota da média das
///   respostas do adversário. As que não entram na 2ª conta ficam de fora: o
///   Tex escolhe só entre as que examinou.
///
/// Com `meta` (o desafio, `meta.rs`), toda nota vira a **dirigida**: o avanço da
/// meta primeiro, a nota acima como desempate. O avanço é o da jogada de quem
/// tem a vez (a resposta do adversário não o desfaz: as medidas de soma não
/// voltam, e as de estado guardam o maior valor visto), então na 2ª conta do Tex
/// a média das respostas entra só no desempate.
///
/// O resultado vem na ordem estável da lista (pelo índice).
pub fn notas_do_nivel(pos: &Posicao, lista: &[Jogada], nivel: &Nivel, pesos: &Pesos, reta: u8, cega: bool, meta: Option<&Meta>, contador: &mut u64) -> Vec<Nota> {
    let quem = pos.vez;
    // A nota dirigida de uma jogada a partir da nota normal dela (sem meta, a
    // própria nota normal).
    let dirigir = |j: &Jogada, nota: i32| match meta {
        Some(m) => {
            let (av, acabou) = avanco(m, pos, j, reta);
            nota_dirigida(m, av, acabou, nota)
        }
        None => nota,
    };
    let mut notas: Vec<Nota> = lista
        .iter()
        .enumerate()
        .map(|(indice, j)| Nota { indice, nota: dirigir(j, avaliar_com(&j.posicao, quem, pesos, reta, cega)) })
        .collect();
    *contador += lista.len() as u64;
    if nivel.profundidade < 2 {
        return notas;
    }
    // As N melhores: ordena pela nota (maior primeiro) e, no empate, pela ordem
    // estável (o índice menor primeiro), e fica com as N primeiras.
    let n = nivel.candidatas as usize;
    notas.sort_by(|a, b| b.nota.cmp(&a.nota).then(a.indice.cmp(&b.indice)));
    if n > 0 && n < notas.len() {
        notas.truncate(n);
    }
    let mut segunda: Vec<Nota> = notas
        .iter()
        .map(|c| {
            let j = &lista[c.indice];
            Nota { indice: c.indice, nota: dirigir(j, nota_com_resposta(&j.posicao, quem, pesos, reta, contador)) }
        })
        .collect();
    // De volta à ordem estável, para o desempate e para o sorteio da T032.
    segunda.sort_by_key(|c| c.indice);
    segunda
}

/// A de nota maior; no empate, a 1ª na ordem estável (o `>` estrito).
pub fn melhor(notas: &[Nota]) -> Nota {
    let mut m = notas[0];
    for &c in &notas[1..] {
        if c.nota > m.nota {
            m = c;
        }
    }
    m
}

/// A nota do ponto de vista do J1 (a da telemetria).
pub fn nota_do_j1(nota: i32, quem: Jogador) -> i32 {
    if quem == Jogador::J1 {
        nota
    } else {
        -nota
    }
}

/// As duas saídas que vêm antes de qualquer conta: a vez sem escolha (nenhuma
/// jogada ou uma só) e a **vitória na cara** (RF-GAM-072). `None` = é preciso
/// buscar. Com meta não há vitória na cara: ganhar a partida sem cumprir a meta
/// é "não deu" (`meta.rs`), e quem decide é a nota dirigida.
pub fn decidida_sem_conta(pos: &Posicao, lista: &[Jogada], pesos: &Pesos, reta: u8, com_meta: bool, relogio: &Cronometro) -> Option<Escolha> {
    let quem = pos.vez;
    // A nota de J1 de uma posição, para a telemetria destas saídas.
    let nota_j1 = |p: &Posicao| nota_do_j1(avaliar_com(p, quem, pesos, reta, false), quem);
    if lista.len() <= 1 {
        let (movimentos, avaliacao_j1) = match lista.first() {
            Some(j) => (j.movimentos.clone(), nota_j1(&j.posicao)),
            None => (Vec::new(), nota_j1(pos)),
        };
        return Some(Escolha { movimentos, acao: "jogada_unica", posicoes_avaliadas: 0, profundidade: 0, parada: "lance_unico", avaliacao_j1, tempo_ms: relogio.ms() });
    }
    if com_meta {
        return None;
    }
    // A jogada que termina a partida ganha sem conta (a 1ª na ordem estável).
    lista.iter().find(|j| vencedor(&j.posicao) == Some(quem)).map(|j| Escolha {
        movimentos: j.movimentos.clone(),
        acao: "vitoria_na_cara",
        posicoes_avaliadas: 0,
        profundidade: 0,
        parada: "decidido",
        avaliacao_j1: nota_do_j1(VITORIA, quem),
        tempo_ms: relogio.ms(),
    })
}

/// Escolhe a jogada de quem tem a vez em `pos`, no `nivel`, **sem ruído**: a de
/// nota maior pela profundidade do nível (dirigida, com `meta`). É a
/// `jogada_ideal` quando o nível é o mais fundo da modalidade (com meta, a dica
/// do desafio); os níveis com ruído passam por `niveis.rs` (T032).
pub fn escolher(pos: &Posicao, dados: [u8; 2], nivel: &Nivel, pesos: &Pesos, reta: u8, meta: Option<&Meta>) -> Escolha {
    let relogio = Cronometro::iniciar();
    let lista = jogadas(pos, dados, reta);
    if let Some(e) = decidida_sem_conta(pos, &lista, pesos, reta, meta.is_some(), &relogio) {
        return e;
    }
    let mut contador = 0u64;
    let notas = notas_do_nivel(pos, &lista, nivel, pesos, reta, false, meta, &mut contador);
    let m = melhor(&notas);
    Escolha {
        movimentos: lista[m.indice].movimentos.clone(),
        acao: "busca_melhor",
        posicoes_avaliadas: contador,
        profundidade: nivel.profundidade,
        parada: "profundidade",
        avaliacao_j1: nota_do_j1(m.nota, pos.vez),
        tempo_ms: relogio.ms(),
    }
}
