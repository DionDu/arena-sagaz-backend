//! O relógio do motor: o ÚNICO arquivo de `src/` que pode ler a hora
//! (research.md R-06 da spec 014; o cadeado `tests/cadeados_de_fonte.rs` cobra).
//!
//! No gamão o relógio só **mede**: o `tempo_ms` de telemetria das respostas
//! (`buscar`, `jogada_ideal`), que a bancada do aparelho usa para saber quanto o
//! Tex demora. **Nenhuma jogada depende dele**: a busca tem tamanho fixo (todas
//! as jogadas, e as 21 roladas só no Tex), e não há rede de tempo como no xadrez.
//!
//! Por que isolar aqui: o mesmo pedido tem de dar a mesma jogada em qualquer
//! máquina (RF-GAM-050). Um `Instant` solto na busca é a porta por onde a
//! velocidade do aparelho entra na escolha - foi a 1ª causa da divergência das
//! damas. Com o relógio num arquivo só, o cadeado consegue dizer "em nenhum
//! outro lugar".

use std::time::Instant;

/// Um cronômetro iniciado na criação.
#[derive(Debug, Clone, Copy)]
pub struct Cronometro {
    inicio: Instant,
}

impl Cronometro {
    /// Começa a contar agora.
    pub fn iniciar() -> Self {
        Cronometro {
            inicio: Instant::now(),
        }
    }

    /// Milissegundos desde o início (inteiro; a fração é descartada).
    pub fn ms(&self) -> u64 {
        // `as_millis()` devolve `u128`; um `u64` de milissegundos cobre 584
        // milhões de anos, então a conversão não perde nada na prática.
        self.inicio.elapsed().as_millis() as u64
    }
}
