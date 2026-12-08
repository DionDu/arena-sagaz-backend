//! A tabela da retirada de um lado (T029 da spec 014; research.md R-07;
//! RF-GAM-033, RF-GAM-066).
//!
//! **O que é.** Quando todas as pedras de um jogador estão na reta final dele (os
//! 6 triângulos mais perto da saída), o que resta é tirá-las do tabuleiro, e a
//! pergunta que importa é: **quantas roladas, em média, ele ainda precisa?** A
//! tabela responde isso para TODAS as maneiras de ter até 15 pedras nos 6
//! triângulos: são 54.264 (as combinações de 21 tomadas 6 a 6, a conta das
//! "estrelas e barras": 15 pedras e 6 barras numa fila de 21 lugares).
//!
//! **A unidade: milésimos de rolada, em `u32`.** "1 250" quer dizer 1,25 rolada.
//! Nada de ponto flutuante (R-06: `f32`/`f64` dão resultados diferentes entre o
//! ARM de 32 bits, o de 64 e o PC, e o cadeado `tests/cadeados_de_fonte.rs`
//! cobra).
//!
//! **A conta, de trás para a frente.** Para uma posição `P` com pedras:
//!
//! ```text
//! E(P) = 1 000 + ( Σ  peso(r) × melhor(P, r)  +  18 ) / 36
//!                 r ∈ 21 roladas
//! ```
//!
//! - as 21 roladas são as 15 comuns (peso 2: o 3-1 e o 1-3 são a mesma rolada) e
//!   as 6 duplas (peso 1); os pesos somam 36;
//! - `melhor(P, r)` é o menor `E` entre as posições a que a rolada `r` pode levar
//!   (quem joga escolhe a jogada que termina mais depressa);
//! - o `+ 18` antes de dividir por 36 é **o arredondamento, escrito uma vez**
//!   (em [`media_das_21_roladas`]): arredonda para o milésimo mais perto, e o
//!   meio (exatamente ,5) sobe;
//! - a posição vazia (todas tiradas) vale 0.
//!
//! Cada movimento diminui a soma de passos, então toda posição alcançável é
//! "menor" que a de partida, e a conta pode ir das menores para as maiores. A
//! numeração ([`indice`]) foi escolhida para que "menor" seja literalmente o
//! índice menor: a tabela é preenchida do índice 0 ao último, num laço só.
//!
//! **As duplas sem explosão.** Uma dupla joga o mesmo dado 4 vezes; enumerar as
//! sequências dá até 6⁴ = 1 296 por posição. Em vez disso, guardamos, durante a
//! montagem, o "melhor depois de k movimentos do dado d" de cada posição
//! (`passos[k][d]`): o de k+1 é o menor, entre os vizinhos de um movimento, do de
//! k. É a mesma resposta com algumas dezenas de consultas por posição. Essas
//! tabelas auxiliares morrem no fim da montagem; fica só a de `u32`.
//!
//! **Gerada, não embutida** (RF-GAM-066): um `OnceLock` a monta na 1ª consulta e
//! a guarda para sempre no processo (no app, os isolates dividem a memória
//! estática da biblioteca; no servidor, o processo vive). É a única memória que
//! sobrevive entre pedidos (R-06), e é função pura: igual em todo processo. O
//! tempo de montagem e o tamanho são impressos por `tests/retirada.rs`.
//!
//! **A regra de tirar** é a do gerador (`regras.rs`, R-04), restrita à reta
//! final: o dado `d` tira a pedra que está a `d` passos; move uma pedra mais
//! longe `d` passos para a frente; e, se não houver pedra a `d` passos nem mais
//! longe, tira a mais longe. Com todas as pedras na reta final, **todo dado
//! sempre tem uso** enquanto houver pedra (ou a pedra mais longe está a ≥ `d`
//! passos e anda ou sai, ou está mais perto e sai), então a obrigação de usar
//! os dois dados (e a do "só o maior") nunca corta nenhuma escolha aqui.

use std::sync::OnceLock;

use crate::posicao::{Jogador, Posicao};

/// Quantos triângulos tem a reta final da tabela.
pub const TRIANGULOS_DA_RETA: usize = 6;

/// O máximo de pedras de um lado.
pub const MAXIMO_DE_PEDRAS: usize = 15;

/// Quantas maneiras há de ter até 15 pedras em 6 triângulos: C(21, 6).
pub const MANEIRAS: usize = 54_264;

/// Uma rolada de dados vale 1 000 milésimos.
pub const UMA_ROLADA: u32 = 1_000;

/// As contagens de pedras por distância da saída: `[0]` é o triângulo a 1
/// passo, `[5]` o triângulo a 6 passos.
pub type Contagens = [u8; TRIANGULOS_DA_RETA];

/// `C(n, k)` para os tamanhos pequenos desta tabela, por multiplicação e divisão
/// exatas (cada passo `r × (n-i) / (i+1)` dá sempre um inteiro: é C(n, i+1)).
/// `const fn` quer dizer que o compilador pode calculá-la enquanto compila, e é
/// assim que a tabela [`ACUMULADO`] abaixo nasce pronta dentro do binário.
const fn combinacoes(n: u64, k: u64) -> u64 {
    let mut r = 1;
    let mut i = 0;
    while i < k {
        r = r * (n - i) / (i + 1);
        i += 1;
    }
    r
}

/// Quantas maneiras há de pôr **no máximo** `m` pedras em `k` triângulos:
/// C(m + k, k). Com k = 0 (nenhum triângulo) só há uma: nada.
const fn ate_m_em_k(k: u64, m: u64) -> u64 {
    combinacoes(m + k, k)
}

/// `ACUMULADO[k][m][c]` = quantas posições vêm ANTES na numeração quando o
/// k-ésimo triângulo (contando de 1, o mais longe primeiro) tem `c` pedras e
/// sobravam `m` para os k triângulos restantes: a soma, para `v` de 0 a `c-1`,
/// de [`ate_m_em_k`]`(k - 1, m - v)`. Calculada uma vez pelo compilador, ela
/// deixa o [`indice`] com 6 consultas e 6 somas.
const ACUMULADO: [[[u64; MAXIMO_DE_PEDRAS + 1]; MAXIMO_DE_PEDRAS + 1]; TRIANGULOS_DA_RETA + 1] = {
    let mut t = [[[0u64; MAXIMO_DE_PEDRAS + 1]; MAXIMO_DE_PEDRAS + 1]; TRIANGULOS_DA_RETA + 1];
    let mut k = 1;
    while k <= TRIANGULOS_DA_RETA {
        let mut m = 0;
        while m <= MAXIMO_DE_PEDRAS {
            let mut c = 1;
            // Só existe `c ≤ m` (não cabem mais pedras que as que sobram).
            while c <= m {
                t[k][m][c] = t[k][m][c - 1] + ate_m_em_k(k as u64 - 1, (m - (c - 1)) as u64);
                c += 1;
            }
            m += 1;
        }
        k += 1;
    }
    t
};

/// O número de uma posição na tabela, de 0 a 54.263.
///
/// A ordem é a lexicográfica com o triângulo **mais longe** mandando: primeiro
/// todas as posições com 0 pedras a 6 passos, depois as com 1, e assim por
/// diante; dentro de cada bloco, o triângulo a 5 passos decide, e por aí vai.
/// Por isso tirar uma pedra, ou trazê-la para mais perto, sempre leva a um
/// índice **menor** (o triângulo de onde ela saiu manda mais que o de chegada),
/// e é isso que deixa a montagem andar do 0 para cima.
///
/// O índice é `u64` (R-06: nenhuma conta de índice depende do tamanho do
/// ponteiro, que é 32 bits no ARM antigo); quem indexa a tabela converte no fim.
///
/// ⚠️ As contagens têm de somar no máximo 15 (quem chama garante; o
/// [`contagens_da_reta_final`] só devolve posições assim).
pub fn indice(c: &Contagens) -> u64 {
    let mut i = 0u64;
    // Quantas pedras ainda podem estar nos triângulos que faltam.
    let mut sobram = MAXIMO_DE_PEDRAS;
    // Do mais longe (k = 6, a posição [5]) ao mais perto (k = 1, a [0]).
    for k in (1..=TRIANGULOS_DA_RETA).rev() {
        let n = usize::from(c[k - 1]);
        i += ACUMULADO[k][sobram][n];
        sobram -= n;
    }
    i
}

/// A média das 21 roladas, em milésimos, com **o arredondamento do motor**:
/// `(soma + 18) / 36`, o milésimo mais perto, com o meio subindo.
///
/// `valor(a, b)` é o que a rolada `a`-`b` vale (com `a ≤ b`); as comuns pesam 2
/// (a-b e b-a são a mesma rolada) e as duplas pesam 1, e os pesos somam 36. A
/// soma cabe em `u32` com folga: 36 × o maior valor da tabela (menos de 10 000).
pub fn media_das_21_roladas(mut valor: impl FnMut(u8, u8) -> u32) -> u32 {
    let mut soma = 0u32;
    for a in 1..=6u8 {
        for b in a..=6u8 {
            let peso = if a == b { 1 } else { 2 };
            soma += peso * valor(a, b);
        }
    }
    (soma + 18) / 36
}

/// As posições a que um dado `d` (1 a 6) leva, cada uma pelo seu índice. São no
/// máximo 6 (uma por triângulo com pedra); a mesma posição pode aparecer duas
/// vezes, e para o "menor" isso não importa. Devolve quantas escreveu.
fn vizinhos(c: &Contagens, d: usize, saida: &mut [u64; TRIANGULOS_DA_RETA]) -> usize {
    // O triângulo mais longe com pedra (distância de 1 a 6; 0 = vazio).
    let mais_longe = (1..=TRIANGULOS_DA_RETA).rev().find(|&p| c[p - 1] > 0).unwrap_or(0);
    let mut n = 0;
    for p in 1..=TRIANGULOS_DA_RETA {
        if c[p - 1] == 0 {
            continue;
        }
        let mut nova = *c;
        if p > d {
            // Anda `d` passos para a frente, sem sair.
            nova[p - 1] -= 1;
            nova[p - d - 1] += 1;
        } else if p == d || p == mais_longe {
            // Sai: o dado é exato, ou é maior e esta é a mais longe.
            nova[p - 1] -= 1;
        } else {
            // Dado maior que a distância, com pedra mais longe: não pode.
            continue;
        }
        saida[n] = indice(&nova);
        n += 1;
    }
    n
}

/// O menor `valores[v]` entre os vizinhos. Sem vizinho (a posição vazia), 0:
/// quem já tirou tudo não precisa de mais nada.
fn menor_entre(vizinhos: &[u64], valores: &[u32]) -> u32 {
    vizinhos.iter().map(|&v| valores[v as usize]).min().unwrap_or(0)
}

/// Monta a tabela inteira (pura: a mesma em toda chamada). Quem consulta usa
/// [`tabela`], que a monta uma vez só; esta função é pública para o teste medir
/// o tempo da montagem.
pub fn montar() -> Vec<u32> {
    let mut roladas = vec![0u32; MANEIRAS];
    // `passos[k][d - 1][i]`: o menor E alcançável da posição `i` jogando o dado
    // `d` exatamente k + 1 vezes (ou até acabarem as pedras). O k vai até 2
    // (três movimentos); o 4º movimento da dupla é feito na hora, sem guardar.
    let mut passos = vec![vec![vec![0u32; MANEIRAS]; 6]; 3];

    // O laço anda na MESMA ordem do `indice`: o triângulo mais longe (c[5]) por
    // fora, o mais perto (c[0]) por dentro, e cada um com o que sobra das 15.
    let mut i = 0usize;
    let mut c: Contagens = [0; TRIANGULOS_DA_RETA];
    for c6 in 0..=15u8 {
        for c5 in 0..=15 - c6 {
            for c4 in 0..=15 - c6 - c5 {
                for c3 in 0..=15 - c6 - c5 - c4 {
                    for c2 in 0..=15 - c6 - c5 - c4 - c3 {
                        for c1 in 0..=15 - c6 - c5 - c4 - c3 - c2 {
                            c = [c1, c2, c3, c4, c5, c6];
                            preencher(i, &c, &mut roladas, &mut passos);
                            i += 1;
                        }
                    }
                }
            }
        }
    }
    // A numeração do laço e a do `indice` têm de ser a mesma, e o total, 54.264.
    debug_assert_eq!(i, MANEIRAS);
    debug_assert_eq!(indice(&c) as usize, MANEIRAS - 1);
    roladas
}

/// Preenche a linha `i` (a posição `c`): os "melhores depois de k movimentos" e
/// as roladas esperadas. Todos os vizinhos têm índice menor, já preenchido.
fn preencher(i: usize, c: &Contagens, roladas: &mut [u32], passos: &mut [Vec<Vec<u32>>]) {
    if i == 0 {
        // A posição vazia: 0 rolada, e 0 em todo "depois de k movimentos".
        return;
    }
    // Os vizinhos de cada dado, calculados uma vez: `viz[d - 1][..n[d - 1]]`.
    let mut viz = [[0u64; TRIANGULOS_DA_RETA]; 6];
    let mut n = [0usize; 6];
    for d in 1..=6 {
        n[d - 1] = vizinhos(c, d, &mut viz[d - 1]);
    }
    for d in 0..6 {
        let v = &viz[d][..n[d]];
        // Um movimento: o menor E dos vizinhos. Dois: o menor "um movimento"
        // dos vizinhos. Três: o menor "dois movimentos" dos vizinhos.
        let um = menor_entre(v, roladas);
        let dois = menor_entre(v, &passos[0][d]);
        let tres = menor_entre(v, &passos[1][d]);
        passos[0][d][i] = um;
        passos[1][d][i] = dois;
        passos[2][d][i] = tres;
    }
    roladas[i] = UMA_ROLADA
        + media_das_21_roladas(|a, b| {
            let (a, b) = (usize::from(a) - 1, usize::from(b) - 1);
            if a == b {
                // A dupla: quatro movimentos = o menor "três movimentos" dos
                // vizinhos de um.
                menor_entre(&viz[a][..n[a]], &passos[2][a])
            } else {
                // A comum: o dado `a` primeiro (e depois um movimento de `b`),
                // ou o `b` primeiro (e depois um de `a`), o que for melhor.
                menor_entre(&viz[a][..n[a]], &passos[0][b]).min(menor_entre(&viz[b][..n[b]], &passos[0][a]))
            }
        });
}

/// A tabela, montada na 1ª consulta e guardada para sempre no processo.
///
/// `OnceLock` (da biblioteca padrão) é uma caixa que começa vazia e é preenchida
/// **uma vez só**: se duas threads chegarem juntas, uma monta e a outra espera, e
/// as duas recebem a mesma tabela. Depois disso, ler é só seguir um ponteiro.
pub fn tabela() -> &'static [u32] {
    static TABELA: OnceLock<Vec<u32>> = OnceLock::new();
    TABELA.get_or_init(montar)
}

/// Quantas roladas, em milésimos, faltam em média para tirar as pedras `c`,
/// jogando sempre da melhor maneira.
pub fn roladas_esperadas(c: &Contagens) -> u32 {
    tabela()[indice(c) as usize]
}

/// As contagens da reta final do jogador `j`, se **todas** as pedras dele que
/// ainda não saíram estão nela (nenhuma no meio, nenhuma a mais de 6 passos).
/// `None` quando a tabela não se aplica.
pub fn contagens_da_reta_final(pos: &Posicao, j: Jogador) -> Option<Contagens> {
    if pos.meio[j.indice()] != 0 {
        return None;
    }
    let mut c: Contagens = [0; TRIANGULOS_DA_RETA];
    let mut na_reta = 0u8;
    for (d, slot) in c.iter_mut().enumerate() {
        // `d + 1` passos: o triângulo a 1 passo é a posição [0].
        *slot = pos.pedras(j, j.triangulo_a(d as u8 + 1));
        na_reta += *slot;
    }
    (na_reta == pos.no_tabuleiro(j)).then_some(c)
}
