//! O motor do gamão da Arena Sagaz (spec 014).
//!
//! Um crate só, com UMA porta para o mundo (`gamao_pedir`, em `ffi.rs`), que o
//! app, os scripts do PC e o servidor usam igual: um texto JSON entra, um texto
//! JSON sai (research.md R-02). As regras, o gerador das jogadas, os dados, a
//! busca e a avaliação são todos NOSSOS: não há biblioteca de regras de gamão
//! (RF-GAM-031), e não há motor de reserva em Dart (D-03).
//!
//! O mapa dos módulos é o do research.md R-01. Em Rust, `pub mod nome;` declara
//! que existe um arquivo `src/nome.rs` com aquele módulo, e o `pub` o deixa
//! visível para quem usa o crate (os testes de `tests/` e o `ferramentas_rust`).
//!
//! ⚠️ Determinismo por construção (R-06): nada de `f32`/`f64`, `HashMap`,
//! `HashSet`, `rand`, threads, e relógio só em `relogio.rs`. O cadeado
//! `tests/cadeados_de_fonte.rs` varre esta pasta e falha se aparecerem.

/// O gerador de números NOSSO (SplitMix64), semeado de fora.
pub mod aleatorio;
/// O relógio: o único arquivo que lê a hora (só mede, nunca decide).
pub mod relogio;
/// A leitura do `contrato_gamao.json` - o único lugar com a modalidade por nome.
pub mod contrato;
/// A posição no texto canônico, o movimento e os dois lados (R-03).
pub mod posicao;
/// As regras de um passo: andar, trancado, comer, entrar do meio, tirar (R-04).
pub mod regras;
/// O gerador das jogadas completas e das posições finais distintas (R-04).
pub mod gerador;
/// Os dados calculados pela semente e a abertura (R-05).
pub mod dados;
/// A vez em andamento: os destinos, a soma e o "Pronto" (R-04).
pub mod vez;
/// O motivo de um movimento recusado, um código por gesto (R-14).
pub mod recusa;
/// A corrida, o "bem atrás" e o fim (R-07).
pub mod corrida;
/// Aplicar uma vez, os fatos e as pedras marcadas (R-13).
pub mod fatos;
/// A tabela da retirada de um lado: as roladas esperadas até tirar tudo (R-07).
pub mod retirada;
/// A avaliação: os sete termos com contato, e a corrida pura com a tabela (R-07).
pub mod avaliacao;
/// A busca: a profundidade 1 da Cacau e da Pita, a 2 do Tex (R-08).
pub mod busca;
/// A meta do desafio: o avanço de cada tipo e a nota dirigida (R-09).
pub mod meta;
/// Os níveis: a cegueira, o erro sorteado e a vitória na cara (R-09).
pub mod niveis;
/// A escrita padrão internacional: o GNU Backgammon ID e a notação da jogada
/// (T043a; a retificação da T003, `data-model.md` §2.0).
pub mod padrao;
/// O despachante: um pedido JSON, uma resposta JSON (R-02).
pub mod despacho;
/// A borda C: gamao_versao, gamao_pedir, gamao_liberar (R-02).
pub mod ffi;
