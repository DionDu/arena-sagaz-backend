//! Aplicar uma vez, os fatos da jogada e as pedras marcadas (research.md R-13;
//! RF-GAM-237, RF-GAM-240; `contracts/motor-gamao.md` §2.4).
//!
//! **Os fatos** são o que a jogada FEZ: os movimentos, as pedras comidas, as que
//! entraram do meio, as tiradas, as pilhas na reta final de quem jogou, a maior
//! pilha dele, se a vez passou sem jogada e, no fim, quem venceu. O juiz do
//! desafio, as conquistas, o XP e o log leem só os fatos; ninguém recalcula regra
//! (RF-GAM-052).
//!
//! **As pedras marcadas** são as do desafio "escapar" (`gamao_escapar`): a pessoa
//! precisa deixar certas pedras a salvo. Elas são sempre da PESSOA, que é o J1 (a
//! regra canônica das cores: o humano é o azul). Segui-las pede saber qual pedra
//! sai de uma pilha, e a regra, escrita aqui e em nenhum outro lugar, é a de uma
//! pilha de verdade:
//!
//! > A pedra que chega fica EM CIMA, e a que sai é a de cima.
//!
//! Por isso cada marcada leva, além do lugar, quantas pedras estão por cima dela
//! ([`Marcada::por_cima`]). É o que a tela mostra: o dedo pega a pedra de cima, e
//! a estrela nunca passa de uma pedra para outra. Até a versão 0.7.0 saía primeiro
//! uma não marcada, e a estrela parecia escorregar para a pedra de baixo (§8zzzz136
//! das decisões do dono).
//!
//! "A salvo" = numa pilha de 2 ou mais pedras da pessoa, fora do meio.

use crate::corrida::vencedor;
use crate::posicao::{ler_natural_canonico, Jogador, Lugar, Movimento, Posicao, TRIANGULOS};
use crate::regras::{aplicar_passo, passos};

/// O dono das pedras marcadas: a pessoa, que é sempre o J1.
pub const DONO_DAS_MARCADAS: Jogador = Jogador::J1;

/// Uma pedra marcada: onde ela está e quantas pedras estão por cima dela. A ordem
/// (lugar, depois altura) é a da lista devolvida.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Marcada {
    /// O lugar dela.
    pub lugar: Lugar,
    /// Quantas pedras da pessoa estão por cima (0 = ela é a de cima). Fora do
    /// tabuleiro não há pilha: é sempre 0.
    pub por_cima: u8,
}

impl Marcada {
    /// O texto na fronteira: `8` (a de cima) ou `8+2` (duas por cima dela).
    pub fn texto(self) -> String {
        match self.por_cima {
            0 => self.lugar.texto(),
            n => format!("{}+{n}", self.lugar.texto()),
        }
    }

    /// Lê o texto (`8`, `m`, `8+2`); `None` se não for nenhum. O `+0` e o `f+1`
    /// não são escritas aceitas: cada marcada tem um texto só.
    pub fn ler(texto: &str) -> Option<Marcada> {
        let Some((lugar, altura)) = texto.split_once('+') else {
            return Some(Marcada { lugar: Lugar::ler(texto)?, por_cima: 0 });
        };
        let lugar = Lugar::ler(lugar)?;
        let por_cima = u8::try_from(ler_natural_canonico(altura)?).ok()?;
        (por_cima > 0 && lugar != Lugar::Fora).then_some(Marcada { lugar, por_cima })
    }
}

/// Uma pedra comida.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Comida {
    /// O triângulo onde ela estava.
    pub lugar: u8,
    /// De quem ela era.
    pub de: Jogador,
}

/// Os fatos de uma vez.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Fatos {
    /// Quem jogou.
    pub jogador: Jogador,
    /// Os movimentos, na ordem.
    pub movimentos: Vec<Movimento>,
    /// As pedras comidas, na ordem em que foram comidas.
    pub comidas: Vec<Comida>,
    /// Quantas pedras entraram do meio.
    pub entradas_do_meio: u32,
    /// Quantas pedras foram tiradas.
    pub tiradas: u32,
    /// Quantos triângulos da reta final de quem jogou têm 2+ pedras dele, ao fim da vez.
    pub pilhas_na_reta_final: u32,
    /// A maior pilha de quem jogou, ao fim da vez.
    pub maior_pilha: u8,
    /// A vez passou sem movimento nenhum.
    pub sem_jogada: bool,
    /// O vencedor, se a vez terminou a partida.
    pub fim: Option<Jogador>,
}

/// O resultado de aplicar.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Aplicado {
    /// A posição depois da vez, já com a vez do outro.
    pub posicao: Posicao,
    /// Os fatos.
    pub fatos: Fatos,
    /// Onde estão as marcadas, uma entrada por pedra, em ordem de lugar.
    pub marcadas: Vec<Marcada>,
    /// Quantas marcadas estão a salvo.
    pub marcadas_a_salvo: u32,
}

/// Por que não deu para aplicar.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ErroAplicar {
    /// A partida já tinha acabado antes da vez.
    PartidaTerminada,
    /// O movimento deste índice não é legal sozinho (ou passou de 4).
    MovimentoIlegal(usize),
    /// As marcadas não batem com as pedras da pessoa.
    MarcadasInvalidas(String),
}

/// Quantas pedras do jogador estão num lugar.
fn pedras_no_lugar(pos: &Posicao, j: Jogador, l: Lugar) -> u8 {
    match l {
        Lugar::Triangulo(t) => pos.pedras(j, t),
        Lugar::Meio => pos.meio[j.indice()],
        Lugar::Fora => pos.fora[j.indice()],
    }
}

/// As marcadas conferidas contra as pedras da pessoa. Duas ditas na mesma altura
/// (a posição publicada só diz o lugar) ficam uma embaixo da outra.
fn conferir_marcadas(pos: &Posicao, marcadas: &[Marcada]) -> Result<Vec<Marcada>, ErroAplicar> {
    let mut ordenadas = marcadas.to_vec();
    ordenadas.sort();
    let mut conferidas: Vec<Marcada> = Vec::with_capacity(ordenadas.len());
    for m in ordenadas {
        let quantas = pedras_no_lugar(pos, DONO_DAS_MARCADAS, m.lugar);
        let mut altura = m.por_cima;
        // A lista está em ordem de altura: só a última do mesmo lugar importa.
        if let Some(anterior) = conferidas.last().filter(|a| a.lugar == m.lugar) {
            altura = altura.max(anterior.por_cima + 1);
        }
        if altura >= quantas {
            return Err(ErroAplicar::MarcadasInvalidas(format!(
                "{} pede mais de {quantas} pedra(s) da pessoa ali",
                m.texto()
            )));
        }
        conferidas.push(Marcada { lugar: m.lugar, por_cima: altura });
    }
    Ok(conferidas)
}

/// Leva a pedra de cima de `origem` para cima da pilha de `destino`, nas marcadas.
fn mover_a_de_cima(marcadas: &mut [Marcada], origem: Lugar, destino: Lugar) {
    for m in marcadas.iter_mut() {
        if m.lugar == destino {
            // A que chega cobre as que já estavam lá.
            m.por_cima += 1;
        } else if m.lugar == origem {
            if m.por_cima == 0 {
                m.lugar = destino;
            } else {
                m.por_cima -= 1;
            }
        }
    }
}

/// Aplica os movimentos de uma vez.
///
/// Cada movimento tem de ser legal SOZINHO, com algum dado de 1 a 6 (o servidor
/// aplica as vezes do log uma a uma). Se a lista é uma jogada completa com os
/// dados da vez é outra pergunta, que a operação `movimentos` responde.
pub fn aplicar(pos: &Posicao, movimentos: &[Movimento], marcadas: &[Marcada], reta: u8) -> Result<Aplicado, ErroAplicar> {
    if vencedor(pos).is_some() {
        return Err(ErroAplicar::PartidaTerminada);
    }
    let dono = DONO_DAS_MARCADAS;
    let mut marc = conferir_marcadas(pos, marcadas)?;

    let j = pos.vez;
    let mut atual = pos.clone();
    let mut comidas = Vec::new();
    let (mut entradas, mut tiradas) = (0u32, 0u32);
    for (i, &m) in movimentos.iter().enumerate() {
        if i >= 4 || !(1..=6u8).any(|d| passos(&atual, j, d, reta).contains(&m)) {
            return Err(ErroAplicar::MovimentoIlegal(i));
        }
        if j == dono {
            mover_a_de_cima(&mut marc, m.origem, m.destino);
        } else if let Lugar::Triangulo(t) = m.destino {
            // O adversário come a pedra sozinha da pessoa: ela vai para cima das do meio.
            if atual.pedras(dono, t) == 1 {
                mover_a_de_cima(&mut marc, m.destino, Lugar::Meio);
            }
        }
        if m.origem == Lugar::Meio {
            entradas += 1;
        }
        if m.destino == Lugar::Fora {
            tiradas += 1;
        }
        if let Some(t) = aplicar_passo(&mut atual, j, m) {
            comidas.push(Comida { lugar: t, de: j.outro() });
        }
    }

    let pilhas_na_reta_final = (1..=reta).filter(|&d| atual.pedras(j, j.triangulo_a(d)) >= 2).count() as u32;
    let maior_pilha = (1..=TRIANGULOS).map(|t| atual.pedras(j, t)).max().unwrap_or(0);
    let fim = vencedor(&atual);
    atual.vez = j.outro();

    // Fora do tabuleiro não há pilha.
    for m in marc.iter_mut().filter(|m| m.lugar == Lugar::Fora) {
        m.por_cima = 0;
    }
    marc.sort();
    let a_salvo = marc
        .iter()
        .filter(|m| matches!(m.lugar, Lugar::Triangulo(t) if atual.pedras(dono, t) >= 2))
        .count() as u32;

    Ok(Aplicado {
        posicao: atual,
        fatos: Fatos {
            jogador: j,
            movimentos: movimentos.to_vec(),
            comidas,
            entradas_do_meio: entradas,
            tiradas,
            pilhas_na_reta_final,
            maior_pilha,
            sem_jogada: movimentos.is_empty(),
            fim,
        },
        marcadas: marc,
        marcadas_a_salvo: a_salvo,
    })
}
