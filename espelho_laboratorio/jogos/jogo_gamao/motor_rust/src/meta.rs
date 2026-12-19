//! A meta do desafio dentro da busca (T033 da spec 014; research.md R-09, R-29;
//! RF-GAM-034a, RF-GAM-173, RF-GAM-174; `contracts/motor-gamao.md` §2.10).
//!
//! No Desafio do Dia a pessoa não joga para vencer: joga para cumprir uma meta
//! com número ("coma 4 pedras em até 6 jogadas"). Para os três personagens
//! calibrarem o desafio, e para a dica mostrar a jogada certa, a busca precisa
//! saber jogar **dirigida** à meta. O pedido `buscar` ou `jogada_ideal` leva o
//! campo opcional `meta`:
//!
//! ```json
//! "meta": {"tipo": "gamao_comer", "p": 4, "progresso": 1, "marcadas": ["14", "m"]}
//! ```
//!
//! **Os cinco tipos e a medida de cada um** (R-29). As medidas "de estado" são o
//! MAIOR valor visto ao fim de uma vez da pessoa (elas "só crescem"), e por isso
//! o avanço de uma jogada é o maior entre o progresso e o valor ao fim dela; as
//! "de soma" acumulam:
//!
//! | tipo | medida | conta do avanço |
//! |---|---|---|
//! | `gamao_comer` | pedras comidas | progresso + as comidas desta jogada |
//! | `gamao_tirar` | pedras tiradas | progresso + as tiradas desta jogada |
//! | `gamao_trancar` | triângulos da reta final com 2+ | o maior entre o progresso e o de agora |
//! | `gamao_pilha` | a maior pilha | o maior entre o progresso e o de agora |
//! | `gamao_escapar` | as marcadas a salvo | o maior entre o progresso e o de agora |
//!
//! As medidas saem do `aplicar` (`fatos.rs`): a busca não conta nada por conta
//! própria, e por isso mede igual ao juiz do desafio (RF-GAM-052).
//!
//! **A nota lexicográfica** (R-09): o avanço primeiro, a avaliação normal como
//! desempate. Ela é escrita como UM número, `avanço × ESCALA + avaliação`, com a
//! [`ESCALA`] maior que toda a faixa da avaliação: assim uma jogada que avança
//! mais ganha de qualquer outra que avança menos, e as que avançam igual se
//! ordenam pela avaliação. O avanço é cortado em `p`: depois de cumprir, avançar
//! mais não vale nada (o desafio já acabou).
//!
//! ⚠️ **Com meta, ganhar a partida não é a vitória na cara.** A partida que acaba
//! antes de a meta ser cumprida é "não deu" (RF-GAM-240), então a jogada que tira
//! a última pedra sem cumprir recebe a pior nota ([`NAO_DEU`]); a que tira a
//! última cumprindo já está no topo pelo avanço.
//!
//! **A meta é da pessoa, que é o J1** (as marcadas também são dela, `fatos.rs`):
//! um pedido com meta na vez do J2 é recusado na fronteira.

use serde::Deserialize;

use crate::fatos::{aplicar, ErroAplicar, Marcada, DONO_DAS_MARCADAS};
use crate::gerador::Jogada;
use crate::posicao::{Posicao, PEDRAS_POR_LADO};

/// O peso de uma unidade de avanço na nota dirigida: maior que a distância
/// entre a pior e a melhor avaliação (−1 000 000 a +1 000 000).
pub const ESCALA: i32 = 4_000_000;

/// A nota da jogada que termina a partida sem cumprir a meta: abaixo de
/// qualquer outra (o avanço 0 com a pior avaliação vale −1 000 000).
pub const NAO_DEU: i32 = -2 * ESCALA;

/// O tipo da meta (o vocabulário de `contracts/motor-gamao.md` §2.10).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TipoMeta {
    /// Comer pedras do adversário.
    Comer,
    /// Trancar triângulos da própria reta final.
    Trancar,
    /// Tirar pedras do tabuleiro.
    Tirar,
    /// Deixar as pedras marcadas a salvo.
    Escapar,
    /// Fazer uma pilha alta.
    Pilha,
}

impl TipoMeta {
    /// O tipo pelo nome do pedido; `None` = desconhecido.
    pub fn ler(nome: &str) -> Option<TipoMeta> {
        match nome {
            "gamao_comer" => Some(TipoMeta::Comer),
            "gamao_trancar" => Some(TipoMeta::Trancar),
            "gamao_tirar" => Some(TipoMeta::Tirar),
            "gamao_escapar" => Some(TipoMeta::Escapar),
            "gamao_pilha" => Some(TipoMeta::Pilha),
            _ => None,
        }
    }
}

/// A meta como chega no pedido, antes de conferida.
#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct MetaCrua {
    tipo: String,
    p: u32,
    progresso: u32,
    #[serde(default)]
    marcadas: Vec<String>,
}

/// A meta, conferida.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Meta {
    /// O tipo.
    pub tipo: TipoMeta,
    /// O alvo (de 1 a 15).
    pub p: u32,
    /// Quanto já se fez até a posição do pedido.
    pub progresso: u32,
    /// Onde estão as pedras marcadas (só o `gamao_escapar` as usa).
    pub marcadas: Vec<Marcada>,
}

/// Lê e confere a meta de um pedido. O erro é o texto do `detalhe` (a
/// fronteira o põe num `pedido_invalido`).
pub fn ler_meta(valor: &serde_json::Value, pos: &Posicao, reta: u8) -> Result<Meta, String> {
    let crua: MetaCrua = serde_json::from_value(valor.clone()).map_err(|e| format!("meta: {e}"))?;
    let tipo = TipoMeta::ler(&crua.tipo).ok_or_else(|| format!("meta.tipo desconhecido: {:?}", crua.tipo))?;
    if crua.p == 0 || crua.p > u32::from(PEDRAS_POR_LADO) {
        return Err(format!("meta.p = {}: esperava 1 a 15", crua.p));
    }
    if crua.progresso >= crua.p {
        // Com o progresso no alvo, o desafio já acabou: não há o que buscar.
        return Err(format!("meta.progresso = {} e meta.p = {}: a meta ja foi cumprida", crua.progresso, crua.p));
    }
    if pos.vez != DONO_DAS_MARCADAS {
        return Err("a meta e da pessoa, o J1: o pedido esta na vez do J2".to_string());
    }
    let marcadas = crua
        .marcadas
        .iter()
        .map(|t| Marcada::ler(t).ok_or_else(|| format!("meta.marcadas = {t:?}: esperava um lugar, ou lugar+quantas por cima")))
        .collect::<Result<Vec<_>, _>>()?;
    if (tipo == TipoMeta::Escapar) == marcadas.is_empty() {
        return Err("meta.marcadas: so o gamao_escapar tem marcadas, e ele precisa delas".to_string());
    }
    // As marcadas têm de bater com as pedras da pessoa: o `aplicar` sem
    // movimento nenhum só faz essa conferência.
    aplicar(pos, &[], &marcadas, reta).map_err(|e| match e {
        ErroAplicar::MarcadasInvalidas(motivo) => format!("meta.marcadas: {motivo}"),
        outro => format!("meta: {outro:?}"),
    })?;
    Ok(Meta { tipo, p: crua.p, progresso: crua.progresso, marcadas })
}

/// O avanço da meta ao fim de uma jogada (já cortado em `p`), e se a jogada
/// termina a partida.
pub fn avanco(meta: &Meta, pos: &Posicao, jogada: &Jogada, reta: u8) -> (u32, bool) {
    // A jogada saiu do gerador: os movimentos são legais e as marcadas foram
    // conferidas na leitura da meta, então o `aplicar` não falha.
    let a = aplicar(pos, &jogada.movimentos, &meta.marcadas, reta).expect("jogada do gerador e marcadas conferidas");
    let f = &a.fatos;
    let valor = match meta.tipo {
        TipoMeta::Comer => meta.progresso + f.comidas.len() as u32,
        TipoMeta::Tirar => meta.progresso + f.tiradas,
        TipoMeta::Trancar => meta.progresso.max(f.pilhas_na_reta_final),
        TipoMeta::Pilha => meta.progresso.max(u32::from(f.maior_pilha)),
        TipoMeta::Escapar => meta.progresso.max(a.marcadas_a_salvo),
    };
    (valor.min(meta.p), f.fim.is_some())
}

/// A nota dirigida: o avanço primeiro, a nota normal (`nota`, do ponto de vista
/// de quem joga) como desempate. A partida que acaba sem cumprir vale
/// [`NAO_DEU`].
pub fn nota_dirigida(meta: &Meta, avanco: u32, acabou: bool, nota: i32) -> i32 {
    if acabou && avanco < meta.p {
        return NAO_DEU;
    }
    // O avanço vai de 0 a 15: 15 × 4 000 000 + 1 000 000 cabe em i32 com folga.
    avanco as i32 * ESCALA + nota
}
