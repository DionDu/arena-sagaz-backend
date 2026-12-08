//! As regras de UM passo: uma pedra andando o número de UM dado (research.md R-04;
//! RF-GAM-001 a 004).
//!
//! Tudo o que é "jogada" (os dois dados, a dupla, o máximo de dados, o maior)
//! mora no gerador (`gerador.rs`), que é feito de passos daqui. Aqui só se
//! responde: com este dado, que pedras deste jogador podem andar, e para onde?
//!
//! - **A pedra do meio entra antes de tudo**: com pedra no meio, o único passo é
//!   entrar pelo começo do caminho, no triângulo que o dado manda.
//! - **Triângulo trancado**: 2 ou mais pedras do adversário; não se para ali.
//! - **Comer**: parar sobre UMA pedra do adversário a manda para o meio.
//! - **Tirar do tabuleiro**: só com todas as pedras (fora as já tiradas) na reta
//!   final, cujo tamanho vem da modalidade. O dado igual à distância tira a pedra;
//!   o dado MAIOR que a distância só tira a pedra mais longe, e só se não houver
//!   pedra mais atrás.

use crate::posicao::{Jogador, Lugar, Movimento, Posicao, TRIANGULOS};

/// Diz se o triângulo `t` está trancado para o jogador `j`: o adversário tem 2
/// ou mais pedras lá.
pub fn trancado(pos: &Posicao, j: Jogador, t: u8) -> bool {
    pos.pedras(j.outro(), t) >= 2
}

/// A distância da pedra mais longe do jogador `j` nos triângulos (0 se ele não
/// tem pedra em triângulo nenhum).
pub fn mais_longe(pos: &Posicao, j: Jogador) -> u8 {
    (1..=TRIANGULOS)
        .filter(|&t| pos.pedras(j, t) > 0)
        .map(|t| j.distancia(t))
        .max()
        .unwrap_or(0)
}

/// Diz se o jogador `j` já pode tirar pedras: nenhuma no meio e todas as que
/// estão nos triângulos a no máximo `reta_final` passos da saída.
pub fn pode_tirar(pos: &Posicao, j: Jogador, reta_final: u8) -> bool {
    pos.meio[j.indice()] == 0 && mais_longe(pos, j) <= reta_final
}

/// Os passos legais do jogador `j` com o dado `d`, em ordem estável: a entrada
/// do meio, ou as origens do triângulo mais longe da saída para o mais perto.
///
/// A ordem não decide regra nenhuma; ela só precisa ser sempre a mesma, porque
/// o gerador guarda a 1ª sequência que chega a cada posição final (R-06).
pub fn passos(pos: &Posicao, j: Jogador, d: u8, reta_final: u8) -> Vec<Movimento> {
    let mut lista = Vec::new();
    // ── A pedra do meio entra antes de tudo ──────────────────────────────────
    if pos.meio[j.indice()] > 0 {
        // Entrar é andar `d` a partir de "uma casa antes do caminho": a pedra
        // chega ao triângulo que fica a 25 - d passos da saída (o J1 com o dado 1
        // entra no 24; o J2, no 1).
        let destino = j.triangulo_a(TRIANGULOS + 1 - d);
        if !trancado(pos, j, destino) {
            lista.push(Movimento { origem: Lugar::Meio, destino: Lugar::Triangulo(destino) });
        }
        return lista;
    }
    let tirar = pode_tirar(pos, j, reta_final);
    let longe = mais_longe(pos, j);
    // As origens, da mais longe da saída para a mais perto.
    for dist in (1..=TRIANGULOS).rev() {
        let t = j.triangulo_a(dist);
        if pos.pedras(j, t) == 0 {
            continue;
        }
        if d < dist {
            // Anda dentro do tabuleiro.
            let destino = j.triangulo_a(dist - d);
            if !trancado(pos, j, destino) {
                lista.push(Movimento { origem: Lugar::Triangulo(t), destino: Lugar::Triangulo(destino) });
            }
        } else if tirar && (d == dist || dist == longe) {
            // Sai do tabuleiro: com o número exato, ou com um maior se esta é a
            // pedra mais longe (e então não há nenhuma mais atrás).
            lista.push(Movimento { origem: Lugar::Triangulo(t), destino: Lugar::Fora });
        }
    }
    lista
}

/// Aplica um passo, sem conferir se é legal (quem confere é quem chama, pela
/// lista de [`passos`]). Devolve o triângulo onde uma pedra do adversário foi
/// comida, se foi.
pub fn aplicar_passo(pos: &mut Posicao, j: Jogador, m: Movimento) -> Option<u8> {
    let s = j.sinal();
    match m.origem {
        Lugar::Meio => pos.meio[j.indice()] -= 1,
        Lugar::Triangulo(t) => pos.casas[usize::from(t)] -= s,
        Lugar::Fora => unreachable!("fora nunca e origem (Movimento::ler recusa)"),
    }
    match m.destino {
        Lugar::Fora => {
            pos.fora[j.indice()] += 1;
            None
        }
        Lugar::Triangulo(t) => {
            let i = usize::from(t);
            // Uma pedra sozinha do adversário: vai para o meio, e o triângulo
            // fica vazio antes de a pedra de quem joga chegar.
            let comeu = if pos.pedras(j.outro(), t) == 1 {
                pos.casas[i] = 0;
                pos.meio[j.outro().indice()] += 1;
                Some(t)
            } else {
                None
            };
            pos.casas[i] += s;
            comeu
        }
        Lugar::Meio => unreachable!("o meio nunca e destino (Movimento::ler recusa)"),
    }
}

/// O número de passos que um movimento anda (o dado que ele gasta), quando o
/// movimento é exato; para tirar com número maior, é a distância (o mínimo).
pub fn passos_do_movimento(j: Jogador, m: Movimento) -> u8 {
    let de = match m.origem {
        Lugar::Meio => TRIANGULOS + 1,
        Lugar::Triangulo(t) => j.distancia(t),
        Lugar::Fora => 0,
    };
    let para = match m.destino {
        Lugar::Triangulo(t) => j.distancia(t),
        _ => 0,
    };
    de - para
}
