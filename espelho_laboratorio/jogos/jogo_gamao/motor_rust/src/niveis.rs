//! Os níveis: o ruído de cada personagem, dentro do Rust (T032 da spec 014;
//! research.md R-09; RF-GAM-062, RF-GAM-070 a 073; SC-005).
//!
//! A busca (`busca.rs`) dá a cada jogada a nota da profundidade do nível. Aqui
//! entra o que faz a Cacau e a Pita **errarem como gente**, sempre pela
//! **semente da vez** (a que a fronteira recebe; a da partida ela recusa), e por
//! isso **reprodutível**: o mesmo pedido, a mesma jogada, em qualquer máquina
//! (RF-GAM-062). É diferente das damas, em que o ruído mora no Dart: aqui os
//! três personagens jogam igual no aparelho e no servidor, e é isso que deixa o
//! desafio calibrar com resultado repetível.
//!
//! **A ordem das decisões**, a mesma em toda vez (a ordem dos sorteios é parte
//! do resultado: trocar a ordem muda a jogada de toda semente):
//!
//! 1. **sem escolha** (nenhuma jogada ou uma só): `jogada_unica`, sem sorteio;
//! 2. **a vitória na cara** (uma jogada tira a última pedra): ela, antes de
//!    qualquer ruído, nos três níveis (RF-GAM-072, SC-005): `vitoria_na_cara`.
//!    Com a meta do desafio não há esse atalho (`meta.rs`);
//! 3. **o 1º sorteio, a cegueira**: com a chance do nível (em milésimos), a
//!    avaliação perde o risco das próprias pedras sozinhas que só uma
//!    combinação dos dois dados alcança (`avaliacao.rs`, RF-GAM-071);
//! 4. **o 2º sorteio, o erro**: com a chance do nível, a jogada sai sorteada
//!    (o **3º sorteio**) entre as **plausíveis**, as de nota até a `margem` do
//!    nível abaixo da melhor (a melhor incluída), na ordem estável (RF-GAM-070);
//!    sem o erro, a melhor.
//!
//! Os sorteios 1 e 2 acontecem SEMPRE (também com chance 0), para a sequência
//! do gerador não depender dos números do contrato; o 3º, só quando o erro sai.
//!
//! **A ação** (o porquê da jogada, que vai ao log, como a `tb906` do xadrez): é
//! contando as causas que a calibração acerta a dificuldade (R-09).
//! - `erro_sorteado`: o erro saiu e escolheu outra que não a melhor;
//! - `cegueira`: a cegueira saiu e mudou a melhor (a de olhos abertos seria
//!   outra);
//! - `busca_melhor`: a melhor pela conta do nível;
//! - `vitoria_na_cara` e `jogada_unica`, as das saídas antes da conta.

use crate::aleatorio::SplitMix64;
use crate::busca::{decidida_sem_conta, melhor, nota_do_j1, notas_do_nivel, Escolha, Nota};
use crate::contrato::{Nivel, Pesos};
use crate::gerador::jogadas;
use crate::meta::Meta;
use crate::posicao::Posicao;
use crate::relogio::Cronometro;

/// Uma chance em milésimos saiu? (`chance` de 0 a 1000; 0 nunca, 1000 sempre.)
fn saiu(sorteio: &mut SplitMix64, chance_milesimos: u32) -> bool {
    sorteio.abaixo_de(1000) < u64::from(chance_milesimos)
}

/// As plausíveis: as de nota até `margem` abaixo da melhor (a melhor incluída),
/// na ordem estável. A conta é feita em `i64` para a subtração não estourar
/// perto de −1 milhão (a nota da derrota).
pub fn plausiveis(notas: &[Nota], margem: u32) -> Vec<Nota> {
    let topo = i64::from(melhor(notas).nota);
    notas.iter().copied().filter(|c| i64::from(c.nota) >= topo - i64::from(margem)).collect()
}

/// A jogada de quem tem a vez em `pos`, no `nivel`, com o ruído sorteado pela
/// `semente_da_vez`. Com `meta` (o desafio, T033), as notas são as dirigidas, e
/// o ruído vale do mesmo jeito: é ele que separa a taxa de acerto da Cacau, da
/// Pita e do Tex (RF-GAM-232).
pub fn escolher_no_nivel(pos: &Posicao, dados: [u8; 2], nivel: &Nivel, semente_da_vez: u64, pesos: &Pesos, reta: u8, meta: Option<&Meta>) -> Escolha {
    let relogio = Cronometro::iniciar();
    let lista = jogadas(pos, dados, reta);
    // 1 e 2: sem escolha, ou a vitória na cara (sem meta), antes de qualquer sorteio.
    if let Some(e) = decidida_sem_conta(pos, &lista, pesos, reta, meta.is_some(), &relogio) {
        return e;
    }
    let mut sorteio = SplitMix64::new(semente_da_vez);
    // 3: a cegueira.
    let cega = saiu(&mut sorteio, nivel.chance_da_cegueira_milesimos);
    let mut contador = 0u64;
    let notas = notas_do_nivel(pos, &lista, nivel, pesos, reta, cega, meta, &mut contador);
    let a_melhor = melhor(&notas);
    // 4: o erro, entre as plausíveis.
    let errou = saiu(&mut sorteio, nivel.chance_do_erro_milesimos);
    let escolhida = if errou {
        let lista_p = plausiveis(&notas, nivel.margem);
        lista_p[sorteio.abaixo_de(lista_p.len() as u64) as usize]
    } else {
        a_melhor
    };
    let acao = if errou && escolhida.indice != a_melhor.indice {
        "erro_sorteado"
    } else if cega {
        // A cegueira só conta como causa se a de olhos abertos fosse outra: a
        // conta de novo, sem ela (a profundidade 1 é barata; a cegueira é da
        // Cacau, que não tem a 2ª conta).
        let abertos = notas_do_nivel(pos, &lista, nivel, pesos, reta, false, meta, &mut contador);
        if melhor(&abertos).indice != escolhida.indice {
            "cegueira"
        } else {
            "busca_melhor"
        }
    } else {
        "busca_melhor"
    };
    Escolha {
        movimentos: lista[escolhida.indice].movimentos.clone(),
        acao,
        posicoes_avaliadas: contador,
        profundidade: nivel.profundidade,
        parada: "profundidade",
        avaliacao_j1: nota_do_j1(escolhida.nota, pos.vez),
        tempo_ms: relogio.ms(),
    }
}
