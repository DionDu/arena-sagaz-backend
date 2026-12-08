//! A escrita PADRÃO INTERNACIONAL da situação e da jogada (spec 014, T043a; a
//! retificação da T003, `data-model.md` §2.0; `contracts/motor-gamao.md` §2.11).
//!
//! ## Por que existe
//!
//! O nosso texto de posição (`posicao.rs`) e o nosso movimento (`13-8`, `m-20`,
//! `3-f`) são a língua do NOSSO motor. O dono decidiu, ao assinar o banco
//! (08/12/2026), que a partida tem de ser guardada também como o resto do mundo
//! do gamão a escreve, para que qualquer programa a abra (o xadrez e as damas já
//! fazem isso com o FEN, o UCI e o PDN). O gamão não tem norma oficial; tem dois
//! padrões de fato, e os dois são escritos aqui:
//!
//! 1. **A notação padrão da jogada**: `8/5* 6/5`, `bar/22`, `6/off`. Cada lado
//!    conta os triângulos do SEU 24 ao SEU 1 (o 1 é a última casa antes de
//!    tirar); `bar` é o meio do tabuleiro, `off` é fora; `*` marca o movimento
//!    que come. Escrevemos **sem abreviar**: um item por dado, na ordem em que
//!    foi jogado (`24/21 21/16`, nunca `24/16` nem `(2)`), porque é a forma que
//!    guarda a ordem exata.
//! 2. **O GNU Backgammon ID** (`Position ID:Match ID`): 14 caracteres com as
//!    pedras e 12 com o resto da situação (quem joga, os dados que caíram, o tipo
//!    de partida). Colado num programa de gamão, abre a vez como a pessoa a viu.
//!
//! ⚠️ **Nenhuma linha do GNU Backgammon (GPL) está aqui.** Um formato não é
//! código: este arquivo o escreve a partir da descrição pública e do que o
//! próprio programa respondeu nos testes de 08/12/2026 (gnubg 1.08.003). E é o
//! gnubg, só no PC, que CONFERE o que sai daqui
//! (`calibracao/conferir_padrao_com_gnubg.py`), como já confere o gerador.
//!
//! Este módulo **não decide regra nenhuma**: só escreve de outro jeito a mesma
//! posição e a mesma jogada. A legalidade da jogada continua com `fatos.rs`.

use crate::fatos::{aplicar, ErroAplicar};
use crate::posicao::{Jogador, Lugar, Movimento, Posicao, TRIANGULOS};

/// O alfabeto do base64 (o padrão: letras maiúsculas, minúsculas, dígitos, `+`
/// e `/`). O GNU Backgammon ID é base64 **sem** os `=` do enchimento no fim.
const BASE64: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

/// Quantos bytes tem a chave da posição (80 bits) e a da partida (72 bits).
const BYTES_DA_POSICAO: usize = 10;
const BYTES_DA_PARTIDA: usize = 9;

/// O número que o GNU Backgammon dá a cada lado. Ele chama os jogadores de 0 e
/// 1, e o **1 é o de baixo, o "você" do programa**. A nossa pessoa é o J1 (o
/// azul, o humano contra a CPU), então J1 ↔ jogador 1 e J2 ↔ jogador 0. É uma
/// convenção nossa, escrita só aqui; ela decide o bit "quem joga" do Match ID.
fn numero_no_gnubg(j: Jogador) -> u8 {
    match j {
        Jogador::J1 => 1,
        Jogador::J2 => 0,
    }
}

/// Liga, numa chave de bytes, os `n` bits a partir do bit `inicio` com o valor
/// `valor`, **do bit menos significativo para o mais**: o bit 0 é o bit de
/// valor 1 do byte 0, o bit 8 é o de valor 1 do byte 1, e assim por diante. É a
/// ordem das duas chaves do GNU Backgammon.
fn escrever_bits(chave: &mut [u8], inicio: usize, n: usize, valor: u32) {
    for i in 0..n {
        // `(valor >> i) & 1` é o i-ésimo bit do valor, contando do menos
        // significativo.
        if (valor >> i) & 1 == 1 {
            let bit = inicio + i;
            // `bit / 8` é o byte; `bit % 8` é a casa dentro dele; `1 << casa`
            // monta o byte com só aquela casa ligada, e `|=` a liga na chave.
            chave[bit / 8] |= 1 << (bit % 8);
        }
    }
}

/// O base64 de uma chave, sem o enchimento `=` no fim.
///
/// O base64 corta os bytes em pedaços de 6 bits (cada um vira uma letra do
/// alfabeto): três bytes (24 bits) viram quatro letras. Os bytes que sobram no
/// fim (1 ou 2) viram 2 ou 3 letras, com zeros completando o último pedaço.
fn base64_sem_enchimento(bytes: &[u8]) -> String {
    let mut texto = String::new();
    // `chunks(3)` percorre os bytes de três em três (o último pedaço pode ter
    // menos).
    for pedaco in bytes.chunks(3) {
        // Os três bytes viram um número de 24 bits: o 1º nos bits mais altos.
        let b0 = u32::from(pedaco[0]);
        let b1 = u32::from(*pedaco.get(1).unwrap_or(&0));
        let b2 = u32::from(*pedaco.get(2).unwrap_or(&0));
        let n = (b0 << 16) | (b1 << 8) | b2;
        // Quantas letras este pedaço dá: 1 byte → 2 letras, 2 → 3, 3 → 4.
        let letras = pedaco.len() + 1;
        for k in 0..letras {
            // A letra k é o grupo de 6 bits que começa em 18 - 6k (`& 63`
            // guarda só os 6 bits de baixo).
            let indice = (n >> (18 - 6 * k)) & 63;
            texto.push(char::from(BASE64[indice as usize]));
        }
    }
    texto
}

/// As 25 contagens de um lado, **vistas por ele**: o índice 0 é o SEU ponto 1
/// (a última casa antes de tirar), o 23 é o SEU 24, e o 24 é o meio (o `bar`).
fn lado_visto_por(p: &Posicao, j: Jogador) -> [u8; 25] {
    let mut lado = [0u8; 25];
    for k in 1..=TRIANGULOS {
        // O ponto k do jogador é o triângulo a k passos da saída dele, que na
        // nossa numeração é `triangulo_a(k)` (o próprio k no J1, 25 - k no J2).
        lado[usize::from(k - 1)] = p.pedras(j, j.triangulo_a(k));
    }
    lado[24] = p.meio[j.indice()];
    lado
}

/// O **Position ID** (14 caracteres): as pedras dos dois lados, a partir de
/// quem tem a vez.
///
/// A chave tem 80 bits. Primeiro o lado **de quem NÃO tem a vez**, depois o de
/// quem tem; de cada lado, do seu ponto 1 ao seu 24 e por fim o meio, escreve-se
/// um bit 1 para cada pedra e um 0 para fechar o lugar. Como cada lado tem até 15
/// pedras, a conta nunca passa de 15 + 15 uns e 25 + 25 zeros = 80 bits. As
/// pedras já tiradas não aparecem: são 15 menos as que sobram.
///
/// A montagem inicial dá `4HPwATDgc/ABMA` (é o exemplo do manual do programa, e
/// o teste `a_montagem_inicial_e_o_exemplo_conhecido` confere).
pub fn id_da_posicao(p: &Posicao) -> String {
    let mut chave = [0u8; BYTES_DA_POSICAO];
    let mut bit = 0usize;
    for j in [p.vez.outro(), p.vez] {
        for n in lado_visto_por(p, j) {
            // `n` uns seguidos (as pedras do lugar)...
            escrever_bits(&mut chave, bit, usize::from(n), (1u32 << n) - 1);
            // ...e um zero que fecha o lugar (a chave já nasce zerada: só pula).
            bit += usize::from(n) + 1;
        }
    }
    base64_sem_enchimento(&chave)
}

/// O **Match ID** (12 caracteres): o resto da situação, para uma partida do app.
///
/// A chave tem 72 bits, nesta ordem (do bit 0 em diante), conferida contra o
/// gnubg 1.08.003 em 08/12/2026:
///
/// | bits | o quê | o valor no app |
/// |---|---|---|
/// | 0-3 | o cubo (o expoente: 2^0 = 1) | 0: não há cubo (D-01) |
/// | 4-5 | quem tem o cubo | 3: no meio, de ninguém |
/// | 6 | quem rola os dados | quem tem a vez |
/// | 7 | a regra de Crawford | 0 |
/// | 8-10 | o estado do jogo | 1: em andamento |
/// | 11 | quem decide agora | quem tem a vez |
/// | 12 | dobra oferecida | 0 |
/// | 13-14 | desistência oferecida | 0 |
/// | 15-17 · 18-20 | os dois dados, **o maior primeiro** | 0 e 0 antes de rolar |
/// | 21-35 | a partida vale quantos pontos | 1 |
/// | 36-50 · 51-65 | o placar dos dois | 0 e 0 |
/// | 66 | (ligado em toda partida no gnubg 1.08.003, medido) | 1 |
///
/// **A partida do app é, no padrão, uma partida de 1 ponto**: sem cubo e sem
/// vitória dupla, que é a partida simples do PRD (D-01). Os dados vão com o
/// maior primeiro porque é assim que o gnubg os escreve (medido: o 3-5 e o 5-3
/// dão o mesmo ID).
pub fn id_da_partida(vez: Jogador, dados: Option<[u8; 2]>) -> String {
    let mut chave = [0u8; BYTES_DA_PARTIDA];
    let quem = u32::from(numero_no_gnubg(vez));
    // `unwrap_or([0, 0])`: sem dados, os dois campos ficam zerados ("por rolar").
    let [a, b] = dados.unwrap_or([0, 0]);
    let (maior, menor) = if a >= b { (a, b) } else { (b, a) };
    escrever_bits(&mut chave, 0, 4, 0); // o cubo vale 2^0 = 1
    escrever_bits(&mut chave, 4, 2, 3); // o cubo é de ninguém
    escrever_bits(&mut chave, 6, 1, quem); // quem rola
    escrever_bits(&mut chave, 7, 1, 0); // sem Crawford
    escrever_bits(&mut chave, 8, 3, 1); // o jogo está em andamento
    escrever_bits(&mut chave, 11, 1, quem); // quem decide
    escrever_bits(&mut chave, 15, 3, u32::from(maior));
    escrever_bits(&mut chave, 18, 3, u32::from(menor));
    escrever_bits(&mut chave, 21, 15, 1); // partida de 1 ponto
    // O placar (bits 36 a 65) fica 0 a 0: a chave já nasce zerada.
    escrever_bits(&mut chave, 66, 1, 1);
    base64_sem_enchimento(&chave)
}

/// O **GNU Backgammon ID** inteiro: `Position ID:Match ID`, 27 caracteres. A vez
/// é a da posição; `dados` são os que caíram (`None` = ainda por rolar).
pub fn gnubg_id(p: &Posicao, dados: Option<[u8; 2]>) -> String {
    format!("{}:{}", id_da_posicao(p), id_da_partida(p.vez, dados))
}

/// Um lugar no vocabulário padrão, **visto por `quem`**: o triângulo na
/// numeração dele (do seu 24 ao seu 1), `bar` para o meio e `off` para fora.
pub fn lugar_padrao(l: Lugar, quem: Jogador) -> String {
    match l {
        // `distancia(t)` é quantos passos faltam para sair: é exatamente o
        // número do triângulo visto por quem joga (o próprio t no J1, 25 - t no
        // J2).
        Lugar::Triangulo(t) => quem.distancia(t).to_string(),
        Lugar::Meio => "bar".to_string(),
        Lugar::Fora => "off".to_string(),
    }
}

/// A jogada de quem tem a vez em `p`, na notação padrão: `8/5* 6/5`. Vazia
/// (`""`) quando não há movimento (a vez sem jogada).
///
/// O `*` vai no movimento que come. Uma pedra só pode ser comida num lugar
/// UMA vez por vez de jogar (a comida vai para o meio, e o dono dela não joga
/// até a vez acabar), então o movimento que come é **o primeiro** que chega a
/// um lugar onde houve comida; os seguintes, no mesmo lugar, só empilham.
///
/// # Errors
///
/// Os de [`aplicar`]: um movimento ilegal na lista, ou a partida já acabada.
pub fn jogada_padrao(p: &Posicao, movimentos: &[Movimento], reta: u8) -> Result<String, ErroAplicar> {
    // Aplica para conferir a legalidade e saber onde houve comida (os fatos).
    let fatos = aplicar(p, movimentos, &[], reta)?.fatos;
    // Os lugares de comida, na numeração do J1, ainda por marcar.
    let mut comidas: Vec<u8> = fatos.comidas.iter().map(|c| c.lugar).collect();
    let itens: Vec<String> = movimentos
        .iter()
        .map(|m| {
            let mut item = format!("{}/{}", lugar_padrao(m.origem, p.vez), lugar_padrao(m.destino, p.vez));
            if let Lugar::Triangulo(t) = m.destino {
                // `position` acha a comida deste lugar (se houver), e `remove` a
                // tira da lista: a próxima chegada ao mesmo lugar não leva `*`.
                if let Some(i) = comidas.iter().position(|&c| c == t) {
                    comidas.remove(i);
                    item.push('*');
                }
            }
            item
        })
        .collect();
    Ok(itens.join(" "))
}

#[cfg(test)]
mod testes {
    use super::*;

    const INICIAL: &str = "-2,0,0,0,0,5,0,3,0,0,0,-5,5,0,0,0,-3,0,-5,0,0,0,0,2/0,0/0,0/1";

    #[test]
    fn a_montagem_inicial_e_o_exemplo_conhecido() {
        let p = Posicao::ler(INICIAL).unwrap();
        assert_eq!(id_da_posicao(&p), "4HPwATDgc/ABMA");
    }

    #[test]
    fn os_ids_de_partida_medidos_no_gnubg() {
        // Os três que o gnubg 1.08.003 deu em 08/12/2026, numa partida de 1 ponto
        // com a montagem inicial: o jogador 1 (o nosso J1) sem dados e com 3-5,
        // e o jogador 0 (o nosso J2) sem dados e com 6-6.
        assert_eq!(id_da_partida(Jogador::J1, None), "cAkgAAAAAAAE");
        assert_eq!(id_da_partida(Jogador::J1, Some([3, 5])), "cIkuAAAAAAAE");
        assert_eq!(id_da_partida(Jogador::J1, Some([5, 3])), "cIkuAAAAAAAE");
        assert_eq!(id_da_partida(Jogador::J2, None), "MAEgAAAAAAAE");
        assert_eq!(id_da_partida(Jogador::J2, Some([6, 6])), "MAE7AAAAAAAE");
    }

    #[test]
    fn a_jogada_do_j1_e_do_j2_na_numeracao_de_cada_um() {
        let p = Posicao::ler(INICIAL).unwrap();
        let m = |t: &str| Movimento::ler(t).unwrap();
        assert_eq!(jogada_padrao(&p, &[m("8-5"), m("6-5")], 6).unwrap(), "8/5 6/5");
        let mut q = p.clone();
        q.vez = Jogador::J2;
        // O 1 do J1 é o 24 do J2: o J2 andando do nosso 1 ao nosso 7 é 24/18.
        assert_eq!(jogada_padrao(&q, &[m("1-7"), m("1-7")], 6).unwrap(), "24/18 24/18");
        assert_eq!(jogada_padrao(&p, &[], 6).unwrap(), "");
    }
}
