import { describe, expect, it } from 'bun:test';
import {
  calcularProbabilidadSecuenciaSinHuesos,
  calcularRetornoEsperado,
  obtenerMultiplicador,
} from './multipliers';

describe('probabilidad y retorno teórico del tablero', () => {
  function seededRandom(seed: number) {
    let value = seed;
    return () => {
      value = (value * 1664525 + 1013904223) >>> 0;
      return value / 0x100000000;
    };
  }

  it('calcula probabilidades exactas para selecciones sin reemplazo', () => {
    expect(calcularProbabilidadSecuenciaSinHuesos(1, 4)).toBeCloseTo(0.84);
    expect(calcularProbabilidadSecuenciaSinHuesos(2, 4)).toBeCloseTo(0.7);
    expect(calcularProbabilidadSecuenciaSinHuesos(3, 4)).toBeCloseTo(7980 / 13800);
  });

  it('coincide con una simulación reproducible de tableros independientes', () => {
    const random = seededRandom(20261226);
    const trials = 50000;
    let successfulPairs = 0;

    for (let trial = 0; trial < trials; trial++) {
      const positions = Array.from({ length: 25 }, (_, index) => index + 1);
      for (let i = positions.length - 1; i > 0; i--) {
        const j = Math.floor(random() * (i + 1));
        [positions[i], positions[j]] = [positions[j], positions[i]];
      }

      const bones = new Set(positions.slice(0, 4));
      if (!bones.has(positions[4]) && !bones.has(positions[5])) successfulPairs++;
    }

    expect(successfulPairs / trials).toBeCloseTo(
      calcularProbabilidadSecuenciaSinHuesos(2, 4),
      2
    );
  });

  it('muestra retorno esperado neto negativo para objetivos cortos de la tabla interna', () => {
    expect(calcularRetornoEsperado(1).expectedNetReturn).toBeCloseTo(-0.0172);
    expect(calcularRetornoEsperado(2).expectedNetReturn).toBeCloseTo(-0.013);
    expect(calcularRetornoEsperado(3).expectedNetReturn).toBeLessThan(0);
  });

  it('mantiene tablas distintas para tres y cuatro huesos', () => {
    expect(obtenerMultiplicador(4, 3)).toBe(1.7);
    expect(obtenerMultiplicador(4, 4)).toBe(2.09);
    expect(calcularRetornoEsperado(4, 3).expectedNetReturn).toBeCloseTo(-0.0169565, 5);
    expect(() => obtenerMultiplicador(4, 2)).toThrow();
  });

  it('devuelve probabilidad cero si se eligen más casillas seguras que las disponibles', () => {
    expect(calcularProbabilidadSecuenciaSinHuesos(22, 4)).toBe(0);
  });

  it('rechaza parámetros fuera de rango', () => {
    expect(() => calcularProbabilidadSecuenciaSinHuesos(-1, 4)).toThrow();
    expect(() => calcularProbabilidadSecuenciaSinHuesos(1, 25)).toThrow();
  });
});
