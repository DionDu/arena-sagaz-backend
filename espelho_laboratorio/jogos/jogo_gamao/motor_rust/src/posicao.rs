//! A posição na fronteira: o texto canônico, "o FEN do gamão" (research.md R-03).
//!
//! ```text
//! <c1>,<c2>,...,<c24>/<meio J1>,<meio J2>/<fora J1>,<fora J2>/<vez>
//! -2,0,0,0,0,5,0,3,0,0,0,-5,5,0,0,0,-3,0,-5,0,0,0,0,2/0,0/0,0/1     ← a montagem inicial
//! ```
//!
//! - **Uma numeração só, a do J1**: triângulos 1 a 24. O J1 (azul) anda do 24
//!   para o 1 e tira por baixo do 1; o J2 (vermelho) anda do 1 para o 24 e tira
//!   por cima do 24. `cN` é a contagem COM SINAL: positivo = pedras do J1,
//!   negativo = do J2, 0 = vazio. Por isso um triângulo nunca tem as duas cores.
//! - "O meio" (onde a pedra comida espera) e "fora" (as tiradas) ficam à parte.
//! - **O texto é canônico**: cada posição tem UM texto, e cada texto aceito é o
//!   que [`Posicao::escrever`] produziria (sem `+`, sem zero à esquerda, sem
//!   `-0`). Assim, comparar textos é comparar posições, e a deduplicação das
//!   jogadas (o gerador) pode usar o texto como chave.
//!
//! **O movimento** é `<origem>-<destino>` na mesma numeração, com `m` para o meio
//! (só como origem) e `f` para fora (só como destino): `13-8`, `m-20`, `3-f`. É
//! notação INTERNA: nunca chega a um texto que a pessoa lê (RF-GAM-008).

use std::fmt;

/// Quantas pedras cada lado tem.
pub const PEDRAS_POR_LADO: u8 = 15;

/// Quantos triângulos o tabuleiro tem.
pub const TRIANGULOS: u8 = 24;

/// Os dois lados da partida.
///
/// `#[derive(...)]` pede ao compilador que escreva sozinho o código de copiar
/// (`Clone, Copy`), comparar (`PartialEq, Eq, PartialOrd, Ord`) e imprimir para
/// depuração (`Debug`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Jogador {
    /// O azul: o humano contra a CPU, o anfitrião no 2 jogadores. Anda do 24 ao 1.
    J1,
    /// O vermelho: a CPU, ou o convidado. Anda do 1 ao 24.
    J2,
}

impl Jogador {
    /// O número na fronteira (1 ou 2).
    pub fn numero(self) -> u8 {
        match self {
            Jogador::J1 => 1,
            Jogador::J2 => 2,
        }
    }

    /// O jogador de um número da fronteira; `None` para qualquer outro.
    pub fn de_numero(n: u64) -> Option<Jogador> {
        match n {
            1 => Some(Jogador::J1),
            2 => Some(Jogador::J2),
            _ => None,
        }
    }

    /// A posição nos pares `[J1, J2]` (o meio e o fora).
    pub fn indice(self) -> usize {
        match self {
            Jogador::J1 => 0,
            Jogador::J2 => 1,
        }
    }

    /// O sinal das pedras dele na contagem dos triângulos.
    pub fn sinal(self) -> i8 {
        match self {
            Jogador::J1 => 1,
            Jogador::J2 => -1,
        }
    }

    /// O outro lado.
    pub fn outro(self) -> Jogador {
        match self {
            Jogador::J1 => Jogador::J2,
            Jogador::J2 => Jogador::J1,
        }
    }

    /// Quantos passos uma pedra dele no triângulo `t` ainda anda até sair do
    /// tabuleiro: o J1 sai por baixo do 1 (o triângulo 1 fica a 1 passo); o J2
    /// sai por cima do 24 (o 24 fica a 1 passo).
    pub fn distancia(self, t: u8) -> u8 {
        match self {
            Jogador::J1 => t,
            Jogador::J2 => TRIANGULOS + 1 - t,
        }
    }

    /// O triângulo que fica a `d` passos da saída, para este jogador (o inverso
    /// de [`Jogador::distancia`]).
    pub fn triangulo_a(self, d: u8) -> u8 {
        match self {
            Jogador::J1 => d,
            Jogador::J2 => TRIANGULOS + 1 - d,
        }
    }
}

/// Um lugar do tabuleiro: um triângulo, o meio ou fora.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Lugar {
    /// O triângulo 1 a 24, na numeração do J1.
    Triangulo(u8),
    /// O meio do tabuleiro (a pedra comida espera aqui).
    Meio,
    /// Fora do tabuleiro (a pedra tirada).
    Fora,
}

impl Lugar {
    /// O texto do lugar na fronteira: `13`, `m` ou `f`.
    pub fn texto(self) -> String {
        match self {
            Lugar::Triangulo(t) => t.to_string(),
            Lugar::Meio => "m".to_string(),
            Lugar::Fora => "f".to_string(),
        }
    }

    /// Lê o texto de um lugar (`13`, `m`, `f`); `None` se não for nenhum.
    pub fn ler(texto: &str) -> Option<Lugar> {
        match texto {
            "m" => Some(Lugar::Meio),
            "f" => Some(Lugar::Fora),
            _ => {
                let t = ler_natural_canonico(texto)?;
                if (1..=u64::from(TRIANGULOS)).contains(&t) {
                    Some(Lugar::Triangulo(t as u8))
                } else {
                    None
                }
            }
        }
    }
}

/// Um movimento: uma pedra, de um lugar a outro.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct Movimento {
    /// De onde a pedra sai: um triângulo ou o meio.
    pub origem: Lugar,
    /// Para onde ela vai: um triângulo ou fora.
    pub destino: Lugar,
}

impl Movimento {
    /// O texto na fronteira: `13-8`, `m-20`, `3-f`.
    pub fn texto(&self) -> String {
        format!("{}-{}", self.origem.texto(), self.destino.texto())
    }

    /// Lê um movimento. O meio só é origem e fora só é destino; um texto que
    /// não segue isso é recusado (`None`). `m-f` também: a pedra do meio entra
    /// num triângulo do começo do caminho, e nenhum dado a leva dali para fora
    /// num movimento só. Se o movimento é LEGAL é outra
    /// pergunta, que só as regras respondem.
    pub fn ler(texto: &str) -> Option<Movimento> {
        // `split_once('-')` corta no 1º hífen: "13-8" vira ("13", "8").
        let (a, b) = texto.split_once('-')?;
        let origem = Lugar::ler(a)?;
        let destino = Lugar::ler(b)?;
        if origem == Lugar::Fora || destino == Lugar::Meio || origem == destino || (origem == Lugar::Meio && destino == Lugar::Fora) {
            return None;
        }
        Some(Movimento { origem, destino })
    }
}

/// Uma posição do gamão.
///
/// `casas[t]` é a contagem com sinal do triângulo `t` (1 a 24); `casas[0]` não é
/// usado e fica sempre 0, para o índice ser o próprio número do triângulo.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Posicao {
    /// A contagem com sinal de cada triângulo (`casas[1]` a `casas[24]`).
    pub casas: [i8; 25],
    /// As pedras no meio: `[J1, J2]`.
    pub meio: [u8; 2],
    /// As pedras tiradas: `[J1, J2]`.
    pub fora: [u8; 2],
    /// De quem é a vez.
    pub vez: Jogador,
}

/// Por que um texto não é uma posição.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PosicaoInvalida(pub String);

impl fmt::Display for PosicaoInvalida {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.0)
    }
}

/// Lê um número natural escrito na forma canônica (`0`, `7`, `15`): sem sinal,
/// sem espaço e sem zero à esquerda. `None` para qualquer outra coisa.
pub(crate) fn ler_natural_canonico(texto: &str) -> Option<u64> {
    if texto.is_empty() || texto.len() > 3 || !texto.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    if texto.len() > 1 && texto.starts_with('0') {
        return None;
    }
    texto.parse::<u64>().ok()
}

/// Lê a contagem com sinal de um triângulo (`0`, `5`, `-3`), canônica.
fn ler_contagem(texto: &str) -> Option<i8> {
    if let Some(resto) = texto.strip_prefix('-') {
        // `-0` não é canônico: o vazio se escreve `0`.
        let n = ler_natural_canonico(resto)?;
        if n == 0 || n > u64::from(PEDRAS_POR_LADO) {
            return None;
        }
        Some(-(n as i8))
    } else {
        let n = ler_natural_canonico(texto)?;
        if n > u64::from(PEDRAS_POR_LADO) {
            return None;
        }
        Some(n as i8)
    }
}

/// Lê um par `a,b` de naturais (o meio e o fora).
fn ler_par(texto: &str, nome: &str) -> Result<[u8; 2], PosicaoInvalida> {
    let partes: Vec<&str> = texto.split(',').collect();
    if partes.len() != 2 {
        return Err(PosicaoInvalida(format!("{nome}: esperava dois numeros")));
    }
    let mut par = [0u8; 2];
    for (i, p) in partes.iter().enumerate() {
        let n = ler_natural_canonico(p).ok_or_else(|| PosicaoInvalida(format!("{nome}: {p:?} nao e numero")))?;
        if n > u64::from(PEDRAS_POR_LADO) {
            return Err(PosicaoInvalida(format!("{nome}: {n} passa de 15")));
        }
        par[i] = n as u8;
    }
    Ok(par)
}

impl Posicao {
    /// Lê e valida o texto canônico.
    pub fn ler(texto: &str) -> Result<Posicao, PosicaoInvalida> {
        let blocos: Vec<&str> = texto.split('/').collect();
        if blocos.len() != 4 {
            return Err(PosicaoInvalida("esperava 4 blocos separados por /".into()));
        }
        let contagens: Vec<&str> = blocos[0].split(',').collect();
        if contagens.len() != usize::from(TRIANGULOS) {
            return Err(PosicaoInvalida(format!("esperava 24 triangulos, vieram {}", contagens.len())));
        }
        let mut casas = [0i8; 25];
        for (i, c) in contagens.iter().enumerate() {
            casas[i + 1] = ler_contagem(c).ok_or_else(|| PosicaoInvalida(format!("triangulo {}: {c:?}", i + 1)))?;
        }
        let meio = ler_par(blocos[1], "meio")?;
        let fora = ler_par(blocos[2], "fora")?;
        let vez = match blocos[3] {
            "1" => Jogador::J1,
            "2" => Jogador::J2,
            outro => return Err(PosicaoInvalida(format!("vez {outro:?}: so 1 ou 2"))),
        };
        let posicao = Posicao { casas, meio, fora, vez };
        posicao.validar()?;
        Ok(posicao)
    }

    /// Confere que cada lado tem exatamente 15 pedras (triângulos + meio + fora).
    pub fn validar(&self) -> Result<(), PosicaoInvalida> {
        for j in [Jogador::J1, Jogador::J2] {
            let total = u32::from(self.no_tabuleiro(j)) + u32::from(self.meio[j.indice()]) + u32::from(self.fora[j.indice()]);
            if total != u32::from(PEDRAS_POR_LADO) {
                return Err(PosicaoInvalida(format!(
                    "o J{} tem {total} pedras, e nao 15",
                    j.numero()
                )));
            }
        }
        Ok(())
    }

    /// Escreve o texto canônico.
    pub fn escrever(&self) -> String {
        let casas: Vec<String> = (1..=TRIANGULOS).map(|t| self.casas[usize::from(t)].to_string()).collect();
        format!(
            "{}/{},{}/{},{}/{}",
            casas.join(","),
            self.meio[0],
            self.meio[1],
            self.fora[0],
            self.fora[1],
            self.vez.numero()
        )
    }

    /// Quantas pedras do jogador `j` estão no triângulo `t` (0 se o triângulo
    /// está vazio ou é do outro).
    pub fn pedras(&self, j: Jogador, t: u8) -> u8 {
        let c = self.casas[usize::from(t)] * j.sinal();
        if c > 0 {
            c as u8
        } else {
            0
        }
    }

    /// Quantas pedras do jogador estão nos triângulos (fora o meio e o fora).
    pub fn no_tabuleiro(&self, j: Jogador) -> u8 {
        (1..=TRIANGULOS).map(|t| self.pedras(j, t)).sum()
    }
}
