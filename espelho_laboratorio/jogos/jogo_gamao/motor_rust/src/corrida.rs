//! O estado da partida: a corrida, o "bem atrás" e o fim (research.md R-07;
//! RF-GAM-003, 005, 006, 135, 136; `contracts/motor-gamao.md` §2.6).
//!
//! **A corrida** de um lado é quanto as pedras dele ainda andam até sair todas:
//! a soma da distância de cada pedra (a do meio está a 25 passos; a tirada, a 0).
//! Na montagem inicial, 167 para cada um. A tela NÃO mostra o número (RF-GAM-135);
//! ele serve ao "bem atrás" e à avaliação.
//!
//! **O fim**: vence quem tirou as 15 pedras. No gamão desta versão não há empate
//! nem vitória grande (D-01), nem como evento: a partida termina com um vencedor.

use crate::posicao::{Jogador, Posicao, PEDRAS_POR_LADO, TRIANGULOS};
use crate::regras::mais_longe;

/// Quanto as pedras do jogador `j` ainda andam até sair todas.
pub fn corrida(pos: &Posicao, j: Jogador) -> u32 {
    let nos_triangulos: u32 = (1..=TRIANGULOS).map(|t| u32::from(pos.pedras(j, t)) * u32::from(j.distancia(t))).sum();
    nos_triangulos + u32::from(pos.meio[j.indice()]) * u32::from(TRIANGULOS + 1)
}

/// O lado `j` está "bem atrás": precisa andar pelo menos `limiar_milesimos` a mais
/// que o outro (200 = 20% a mais). A conta é inteira: `cj × 1000 ≥ co × (1000 + limiar)`.
pub fn bem_atras(pos: &Posicao, j: Jogador, limiar_milesimos: u32) -> bool {
    let cj = corrida(pos, j);
    let co = corrida(pos, j.outro());
    co > 0 && cj * 1000 >= co * (1000 + limiar_milesimos)
}

/// Todas as pedras do lado `j` (fora as tiradas) estão na reta final: ele pode
/// tirar.
pub fn todas_na_reta_final(pos: &Posicao, j: Jogador, reta: u8) -> bool {
    pos.meio[j.indice()] == 0 && mais_longe(pos, j) <= reta
}

/// Quem venceu: quem tirou as 15 pedras (`None` = a partida segue).
pub fn vencedor(pos: &Posicao) -> Option<Jogador> {
    [Jogador::J1, Jogador::J2].into_iter().find(|j| pos.fora[j.indice()] == PEDRAS_POR_LADO)
}

/// O retrato do estado, para a operação `estado`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Estado {
    /// A corrida de `[J1, J2]`.
    pub corrida: [u32; 2],
    /// O "bem atrás" de `[J1, J2]`.
    pub bem_atras: [bool; 2],
    /// "Todas na reta final" de `[J1, J2]`.
    pub todas_na_reta_final: [bool; 2],
    /// O vencedor, se a partida acabou.
    pub fim: Option<Jogador>,
}

/// O estado de uma posição.
pub fn estado(pos: &Posicao, limiar_milesimos: u32, reta: u8) -> Estado {
    let lados = [Jogador::J1, Jogador::J2];
    Estado {
        corrida: lados.map(|j| corrida(pos, j)),
        bem_atras: lados.map(|j| bem_atras(pos, j, limiar_milesimos)),
        todas_na_reta_final: lados.map(|j| todas_na_reta_final(pos, j, reta)),
        fim: vencedor(pos),
    }
}
