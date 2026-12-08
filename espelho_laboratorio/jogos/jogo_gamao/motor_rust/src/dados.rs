//! Os dados da partida (research.md R-05; RF-GAM-040, 041, 043).
//!
//! **Os dados não são sorteados na hora: são calculados.** A rolada número `n`
//! de uma partida de semente `s` é sempre a mesma, em qualquer aparelho e no
//! servidor. É isso que deixa o servidor refazer a partida do log, todos jogarem
//! o MESMO desafio do dia com os mesmos dados, e o replay mostrar o que houve.
//!
//! ```text
//! rolada(s, n) = SplitMix64 semeado com (s × dominio + n), com "wrapping"
//! 1º dado = 1 + (1ª saída >> 32) % 6
//! 2º dado = 1 + (2ª saída >> 32) % 6
//! ```
//!
//! `dominio` vem do contrato (`dados.dominio`), e nunca muda depois de
//! publicado. Ele afasta as sementes vizinhas: sem ele, a rolada 1 da semente 7
//! seria a rolada 0 da semente 8.
//!
//! ⚠️ **"wrapping"** é a conta que dá a volta ao passar do maior `u64` em vez de
//! travar o programa (em Rust, `a * b` estoura com pânico no modo de teste; o
//! `wrapping_mul` diz que a volta é desejada).
//!
//! ⚠️ **Por que `>> 32` e não a saída inteira**: os bits altos do SplitMix64 são
//! os mais bem misturados. O `% 6` sobre 2³² valores tem um viés de cerca de
//! 1 em 700 milhões, invisível em qualquer partida.

use crate::aleatorio::SplitMix64;

/// Uma rolada: os dois dados, cada um de 1 a 6.
pub type Rolada = [u8; 2];

/// A rolada número `numero` da partida de semente `semente`.
pub fn rolar(semente: u64, numero: u64, dominio: u64) -> Rolada {
    let mut gerador = SplitMix64::new(semente.wrapping_mul(dominio).wrapping_add(numero));
    let d1 = 1 + ((gerador.proximo() >> 32) % 6) as u8;
    let d2 = 1 + ((gerador.proximo() >> 32) % 6) as u8;
    [d1, d2]
}

/// A abertura da partida (RF-GAM-043): quem começa e com que dados.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Abertura {
    /// As roladas da abertura, na ordem: em cada uma o 1º dado é do J1 e o 2º
    /// do J2. Todas, menos a última, são empates.
    pub roladas: Vec<Rolada>,
    /// Quem tirou o número maior na última rolada: 1 (J1) ou 2 (J2).
    pub comeca: u8,
    /// Os dados com que quem começa joga a vez 0: os da última rolada.
    pub dados: Rolada,
    /// O número da próxima rolada a usar: a vez `i ≥ 1` joga com a rolada
    /// `proxima_rolada - 1 + i`.
    pub proxima_rolada: u64,
}

/// A abertura: roladas 0, 1, 2... até os dois dados saírem diferentes.
///
/// O laço não tem teto: cada rolada empata com chance 1/6, então 30 empates
/// seguidos têm chance de 1 em 10²³. E como os dados são calculados, a semente
/// que empatasse para sempre seria a mesma em todo lugar (nunca uma partida
/// "travada" num aparelho e não no outro).
pub fn abertura(semente: u64, dominio: u64) -> Abertura {
    let mut roladas = Vec::new();
    let mut numero = 0u64;
    loop {
        let r = rolar(semente, numero, dominio);
        roladas.push(r);
        numero += 1;
        if r[0] != r[1] {
            let comeca = if r[0] > r[1] { 1 } else { 2 };
            return Abertura { roladas, comeca, dados: r, proxima_rolada: numero };
        }
    }
}

/// Diz se uma rolada vinda de fora é válida (os dois dados de 1 a 6).
pub fn rolada_valida(dados: &[u64]) -> Option<Rolada> {
    match dados {
        [a, b] if (1..=6).contains(a) && (1..=6).contains(b) => Some([*a as u8, *b as u8]),
        _ => None,
    }
}
