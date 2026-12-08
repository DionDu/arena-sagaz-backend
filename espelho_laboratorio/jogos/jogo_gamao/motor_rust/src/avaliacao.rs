//! A avaliação de uma posição (T030 da spec 014; research.md R-07; RF-GAM-033,
//! RF-GAM-035).
//!
//! **Inteira e sem rede neural** (RF-GAM-033, RF-GAM-035): uma soma de termos,
//! cada um uma medida simples do tabuleiro, multiplicada pelo seu peso, que vem
//! do contrato (`pesos`, por modalidade). Os sete termos de [`Termos`] foram
//! escritos à mão (T030); desde 08/12/2026 (§8zzzz103 das decisões do dono) a nota
//! com contato soma também a **tabela por triângulo** ([`posicional`]): um peso
//! por triângulo e quantidade de pedras de cada lado, aprendido contra o GNU
//! Backgammon no laboratório. Continua uma soma de inteiros, que este arquivo
//! calcula sozinho: o gnubg só ensinou os números. A nota é do ponto de vista de `quem`:
//! maior = melhor para ele. E ela é **antissimétrica**: a nota de um lado é a do
//! outro com o sinal trocado (o Tex usa isso ao fazer a média das respostas do
//! adversário, T031).
//!
//! **A unidade da nota: milésimos de rolada.** É a da tabela da retirada
//! (`retirada.rs`): "1 000" é uma rolada de vantagem. Uma rolada anda em média
//! 49/6 ≈ 8,17 passos, então um passo vale ≈ 122 milésimos, e é por isso que o
//! peso da corrida no contrato fica perto de 122: assim a nota de uma posição
//! com contato e a de uma corrida pura saem na mesma régua, e a busca pode
//! comparar uma jogada que desfaz o contato com uma que não desfaz.
//!
//! **As três fases da nota:**
//! 1. **a partida acabou**: ±[`VITORIA`], maior que qualquer outra nota;
//! 2. **corrida pura** (as pedras já não se cruzam, [`ha_contato`] falso): só
//!    as roladas que faltam a cada um, pela [`roladas_que_faltam`]; nenhum outro
//!    termo importa quando ninguém mais come ninguém;
//! 3. **com contato**: a soma dos sete termos de [`Termos`], cada um a diferença
//!    entre os dois lados (o de `quem` menos o do adversário, no sentido em que
//!    "mais" é bom), vezes o peso; mais a tabela por triângulo ([`posicional`]).

use crate::contrato::{Pesos, PesosPorTriangulo};
use crate::corrida::{corrida, vencedor};
use crate::posicao::{Jogador, Posicao, TRIANGULOS};
use crate::regras::mais_longe;
use crate::retirada::{contagens_da_reta_final, roladas_esperadas, TRIANGULOS_DA_RETA};

/// A nota de uma partida ganha (e, com o sinal trocado, perdida). Bem acima de
/// qualquer soma de termos: a maior corrida possível vale 375 passos × 122.
pub const VITORIA: i32 = 1_000_000;

/// O desperdício médio da retirada, em milésimos de rolada, para `n` pedras
/// ainda por tirar: **560 + 92 × n**. Medido na T030 (08/12/2026) sobre a própria
/// tabela da retirada: a média de "a tabela menos os passos × 6/49" vai de 646
/// (1 pedra) a 1 933 (15 pedras), e a reta acima erra menos de 60 em toda a
/// faixa. É o que a corrida de quem ainda não chegou à reta final soma aos
/// passos, para a nota não dar um degrau no instante em que a última pedra
/// entra na reta final e a tabela passa a valer.
fn desperdicio(n: u32) -> u32 {
    560 + 92 * n
}

/// Quantas roladas, em milésimos, faltam ao lado `j` para tirar todas as pedras,
/// numa **corrida pura** (sem contato):
/// - com todas na reta final (e a reta final cabendo na tabela), o valor exato
///   da tabela da retirada;
/// - fora disso, a **fórmula de corrida**: os passos × 6000 / 49 (cada passo é
///   6/49 de rolada) mais o [`desperdicio`] das pedras que faltam.
pub fn roladas_que_faltam(pos: &Posicao, j: Jogador, reta: u8) -> u32 {
    // A tabela vale com tudo na reta final, desde que a reta da modalidade não
    // passe dos 6 triângulos que a tabela conhece (a sonda tem 5, que cabe).
    if usize::from(reta) <= TRIANGULOS_DA_RETA && mais_longe(pos, j) <= reta {
        if let Some(c) = contagens_da_reta_final(pos, j) {
            return roladas_esperadas(&c);
        }
    }
    let faltam = u32::from(pos.no_tabuleiro(j)) + u32::from(pos.meio[j.indice()]);
    corrida(pos, j) * 6000 / 49 + desperdicio(faltam)
}

/// As pedras ainda se cruzam? Há contato quando a pedra mais atrasada do J1 (a de
/// número mais alto, ou o meio, que conta como 25) ainda não passou pela mais
/// atrasada do J2 (a de número mais baixo, ou o meio, como 0). Sem pedra de um
/// dos lados no tabuleiro e no meio, não há contato.
pub fn ha_contato(pos: &Posicao) -> bool {
    let atras_j1 = if pos.meio[0] > 0 { Some(TRIANGULOS + 1) } else { (1..=TRIANGULOS).rev().find(|&t| pos.pedras(Jogador::J1, t) > 0) };
    let atras_j2 = if pos.meio[1] > 0 { Some(0) } else { (1..=TRIANGULOS).find(|&t| pos.pedras(Jogador::J2, t) > 0) };
    match (atras_j1, atras_j2) {
        (Some(a), Some(b)) => a > b,
        _ => false,
    }
}

/// As sete medidas da posição, cada uma já como **diferença** entre `quem` e o
/// adversário, no sentido em que um número maior é melhor para `quem`. A nota com
/// contato é a soma de cada medida vezes o peso dela ([`Termos::nota`]).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Termos {
    /// Os passos que faltam ao adversário menos os que faltam a `quem`.
    pub corrida: i32,
    /// O risco das pedras sozinhas, em "passos × roladas em 36": para cada pedra
    /// sozinha do lado que NÃO tem a vez (é ela que o próximo a rolar pode
    /// comer), as roladas em 36 que a alcançam vezes os passos que ela perde se
    /// for comida. Entra com sinal: o risco de `quem` é negativo; o do
    /// adversário, positivo.
    pub sozinha_exposta: i32,
    /// O bloqueio: a soma dos quadrados dos comprimentos das sequências de
    /// triângulos com 2+ pedras na frente da pedra mais atrasada do outro (6
    /// seguidos valem 36; 3 separados, 3). `quem` menos o adversário.
    pub bloqueio: i32,
    /// Os triângulos da própria reta final com 2+ pedras. `quem` menos o outro.
    pub reta_final_trancada: i32,
    /// As âncoras: triângulos com 2+ pedras na reta final do adversário.
    pub ancora: i32,
    /// As pedras no meio, cada uma pesando 1 mais os triângulos trancados por
    /// onde ela precisa entrar. O do adversário menos o de `quem`.
    pub meio: i32,
    /// As pedras já tiradas. `quem` menos o adversário.
    pub tirada: i32,
}

impl Termos {
    /// A soma de cada medida vezes o seu peso.
    pub fn nota(&self, p: &Pesos) -> i32 {
        p.corrida * self.corrida
            + p.sozinha_exposta * self.sozinha_exposta
            + p.bloqueio * self.bloqueio
            + p.reta_final_trancada * self.reta_final_trancada
            + p.ancora * self.ancora
            + p.meio * self.meio
            + p.tirada * self.tirada
    }
}

/// O jogador `j` tem 2+ pedras no triângulo `t` (um "triângulo trancado" dele).
fn trancou(pos: &Posicao, j: Jogador, t: u8) -> bool {
    pos.pedras(j, t) >= 2
}

/// As roladas, em 36, com que o jogador `atirador` alcança a pedra sozinha do
/// outro no triângulo `alvo`, e a distância do atirador mais perto (`None` se
/// nenhuma pedra dele está atrás do alvo).
///
/// O atirador anda na direção dele: o J1 desce (do 24 para o 1), o J2 sobe. Uma
/// pedra dele no meio atira de "uma casa antes do caminho" (25 passos da saída).
/// Para cada uma das 36 roladas (as duas ordens contam separado), a rolada
/// alcança se algum atirador chega ao alvo com um dado, com a soma dos dois
/// (parando no meio do caminho num triângulo que não esteja trancado pelo dono
/// do alvo), ou, na dupla, com 2, 3 ou 4 vezes o dado (cada parada livre).
///
/// É uma estimativa: ela não cobra que a pedra do meio entre antes de tudo, nem
/// que o atirador tenha o que fazer com o resto da rolada. Para uma avaliação,
/// basta; a regra de verdade é a do gerador.
fn alcance(pos: &Posicao, atirador: Jogador, alvo: u8) -> (u32, Option<u8>) {
    let dono = atirador.outro();
    // A distância do alvo à saída, contada pelo atirador.
    let d_alvo = atirador.distancia(alvo);
    // As distâncias (em passos) de cada atirador até o alvo: só os que estão
    // atrás dele (mais longe da saída do atirador).
    let mut distancias: Vec<u8> = Vec::new();
    if pos.meio[atirador.indice()] > 0 {
        distancias.push(TRIANGULOS + 1 - d_alvo);
    }
    for t in 1..=TRIANGULOS {
        let d = atirador.distancia(t);
        if pos.pedras(atirador, t) > 0 && d > d_alvo {
            distancias.push(d - d_alvo);
        }
    }
    let mais_perto = distancias.iter().copied().min();
    // O triângulo a `k` passos do atirador, no caminho até o alvo, está livre?
    // `longe` é a distância do atirador ao alvo; a parada fica a `longe - k`
    // passos do alvo, ou seja, à distância `d_alvo + longe - k` da saída.
    let livre = |longe: u8, k: u8| !trancou(pos, dono, atirador.triangulo_a(d_alvo + longe - k));
    let mut roladas = 0;
    for a in 1..=6u8 {
        for b in 1..=6u8 {
            let alcanca = distancias.iter().any(|&n| {
                if n == a || n == b {
                    return true;
                }
                if a != b {
                    // A soma: parando no `a` primeiro ou no `b` primeiro.
                    n == a + b && (livre(n, a) || livre(n, b))
                } else {
                    // A dupla: 2, 3 ou 4 vezes o dado, cada parada livre.
                    (2..=4u8).any(|k| n == k * a && (1..k).all(|i| livre(n, i * a)))
                }
            });
            if alcanca {
                roladas += 1;
            }
        }
    }
    (roladas, mais_perto)
}

/// O risco das pedras sozinhas do lado `j` (em passos × roladas em 36). Com
/// `cega`, as pedras que nenhuma pedra do outro alcança com um dado só (o
/// atirador mais perto a mais de 6 passos) ficam de fora: é a cegueira da Cacau
/// (research.md R-09), que não enxerga o tiro de combinação.
fn risco(pos: &Posicao, j: Jogador, cega: bool) -> i32 {
    let mut total = 0i32;
    for t in 1..=TRIANGULOS {
        if pos.pedras(j, t) != 1 {
            continue;
        }
        let (roladas, mais_perto) = alcance(pos, j.outro(), t);
        if cega && mais_perto.map_or(true, |d| d > 6) {
            continue;
        }
        // Comida, a pedra volta ao meio (25 passos da saída): perde o que andou.
        let perde = i32::from(TRIANGULOS + 1 - j.distancia(t));
        total += roladas as i32 * perde;
    }
    total
}

/// O bloqueio do lado `j`: a soma dos quadrados dos comprimentos das sequências
/// de triângulos trancados por ele que o outro ainda tem de atravessar.
fn bloqueio(pos: &Posicao, j: Jogador) -> i32 {
    let o = j.outro();
    // Os dois andam em sentidos contrários: a saída do outro fica do lado do 24
    // de `j` (a distância 25, contada por `j`). Então, contando sempre pela
    // distância de `j`, a pedra mais atrasada do outro é a de MENOR distância
    // (a do meio, que ainda vai entrar, conta como 0), e o que ela ainda tem de
    // atravessar são os triângulos de distância MAIOR que a dela.
    let atras_do_outro = if pos.meio[o.indice()] > 0 {
        0
    } else {
        match (1..=TRIANGULOS).filter(|&t| pos.pedras(o, t) > 0).map(|t| j.distancia(t)).min() {
            Some(d) => d,
            // O outro já não tem pedra no tabuleiro: nada a bloquear.
            None => return 0,
        }
    };
    let mut total = 0i32;
    let mut seguidos = 0i32;
    for d in (atras_do_outro + 1)..=TRIANGULOS {
        if trancou(pos, j, j.triangulo_a(d)) {
            seguidos += 1;
        } else {
            total += seguidos * seguidos;
            seguidos = 0;
        }
    }
    total + seguidos * seguidos
}

/// Quantos triângulos o lado `j` tranca entre as distâncias `de` e `ate` (as
/// dele, inclusive).
fn trancados_entre(pos: &Posicao, j: Jogador, de: u8, ate: u8) -> i32 {
    (de..=ate).filter(|&d| trancou(pos, j, j.triangulo_a(d))).count() as i32
}

/// As pedras do lado `j` no meio, cada uma pesando 1 mais os triângulos que o
/// outro tranca na reta final dele (por onde a pedra do meio entra).
fn peso_do_meio(pos: &Posicao, j: Jogador) -> i32 {
    let n = i32::from(pos.meio[j.indice()]);
    n * (1 + trancados_entre(pos, j.outro(), 1, 6))
}

/// As sete medidas da posição para `quem` (ver [`Termos`]). `cega` liga a
/// cegueira da Cacau no risco das pedras de `quem`.
pub fn termos(pos: &Posicao, quem: Jogador, cega: bool) -> Termos {
    let adv = quem.outro();
    // Quem NÃO tem a vez é quem fica exposto à próxima rolada; o risco do outro
    // lado ainda pode ser desfeito na jogada dele, e não entra.
    let exposto = pos.vez.outro();
    let sozinha_exposta = if exposto == quem { -risco(pos, quem, cega) } else { risco(pos, adv, false) };
    Termos {
        corrida: corrida(pos, adv) as i32 - corrida(pos, quem) as i32,
        sozinha_exposta,
        bloqueio: bloqueio(pos, quem) - bloqueio(pos, adv),
        reta_final_trancada: trancados_entre(pos, quem, 1, 6) - trancados_entre(pos, adv, 1, 6),
        ancora: trancados_entre(pos, quem, 19, 24) - trancados_entre(pos, adv, 19, 24),
        meio: peso_do_meio(pos, adv) - peso_do_meio(pos, quem),
        tirada: i32::from(pos.fora[quem.indice()]) - i32::from(pos.fora[adv.indice()]),
    }
}

/// A nota da posição para o jogador `quem`, na reta final de `reta` triângulos.
pub fn avaliar(pos: &Posicao, quem: Jogador, pesos: &Pesos, reta: u8) -> i32 {
    avaliar_com(pos, quem, pesos, reta, false)
}

/// A nota, com a cegueira da Cacau ligada ou não (`cega`, R-09).
pub fn avaliar_com(pos: &Posicao, quem: Jogador, pesos: &Pesos, reta: u8, cega: bool) -> i32 {
    match vencedor(pos) {
        Some(v) if v == quem => return VITORIA,
        Some(_) => return -VITORIA,
        None => {}
    }
    if !ha_contato(pos) {
        // A corrida pura: as roladas que faltam ao outro menos as que faltam a
        // quem (cabe em i32 com folga: no máximo ~50 mil milésimos).
        return roladas_que_faltam(pos, quem.outro(), reta) as i32 - roladas_que_faltam(pos, quem, reta) as i32;
    }
    termos(pos, quem, cega).nota(pesos) + posicional(pos, quem, &pesos.por_triangulo)
}

/// Quantas medidas cada lado tem na tabela por triângulo: 4 por triângulo (24
/// triângulos) mais as pedras no meio e as tiradas.
pub const ATRIBUTOS_POR_LADO: usize = 4 * TRIANGULOS as usize + 2;

/// As medidas do tabuleiro de um `lado`, na ordem da tabela por triângulo. Os
/// triângulos vêm na DISTÂNCIA do próprio lado (a posição `4 × (d − 1)` é o
/// triângulo a `d` passos da saída dele, 1 a 24), e cada um tem quatro medidas,
/// com `n` as pedras dele ali:
///
/// - `n == 1` (uma pedra sozinha), `n == 2`, `n >= 3` (0 ou 1 cada);
/// - `n − 3` quando passa de 3 (a pilha alta: quanto sobra).
///
/// Depois, na posição 96, as pedras dele no meio; na 97, as já tiradas. Só o
/// próprio lado entra: o do outro tem as suas medidas, com os seus pesos.
pub fn atributos_do_lado(pos: &Posicao, lado: Jogador) -> [i32; ATRIBUTOS_POR_LADO] {
    let mut a = [0i32; ATRIBUTOS_POR_LADO];
    for t in 1..=TRIANGULOS {
        let n = i32::from(pos.pedras(lado, t));
        // `distancia` vai de 1 a 24; a posição da medida começa em 0.
        let base = 4 * (usize::from(lado.distancia(t)) - 1);
        a[base] = i32::from(n == 1);
        a[base + 1] = i32::from(n == 2);
        a[base + 2] = i32::from(n >= 3);
        a[base + 3] = (n - 3).max(0);
    }
    a[ATRIBUTOS_POR_LADO - 2] = i32::from(pos.meio[lado.indice()]);
    a[ATRIBUTOS_POR_LADO - 1] = i32::from(pos.fora[lado.indice()]);
    a
}

/// A parte da tabela por triângulo na nota de `quem`: as medidas dele vezes os
/// pesos do PAPEL dele (com ou sem a vez), menos as do outro vezes os pesos do
/// papel do outro. Trocar `quem` troca só o sinal: a nota segue antissimétrica.
/// Sem tabela no contrato (as listas vazias), vale 0.
pub fn posicional(pos: &Posicao, quem: Jogador, tabela: &PesosPorTriangulo) -> i32 {
    if tabela.sem_vez.is_empty() {
        return 0;
    }
    let parte = |lado: Jogador| -> i32 {
        let pesos = if pos.vez == lado { &tabela.com_vez } else { &tabela.sem_vez };
        // `zip` anda nas duas listas juntas: medida × peso, somados.
        atributos_do_lado(pos, lado).iter().zip(pesos).map(|(a, w)| a * w).sum()
    };
    parte(quem) - parte(quem.outro())
}
