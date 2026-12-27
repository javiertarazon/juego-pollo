/**
 * 💰 SISTEMA DE MULTIPLICADORES Y GESTIÓN DE BALANCE
 * 
 * Multiplicadores correctos para 4 huesos según posiciones descubiertas
 * Sistema de gestión de balance y apuestas
 */

/**
 * Multiplicadores para 4 huesos según posiciones descubiertas
 */
export const MULTIPLICADORES_4_HUESOS: Record<number, number> = {
  1: 1.17,   // 1 posición descubierta
  2: 1.41,   // 2 posiciones descubiertas
  3: 1.71,   // 3 posiciones descubiertas
  4: 2.09,   // 4 posiciones descubiertas
  5: 2.58,   // 5 posiciones descubiertas
  6: 3.23,   // 6 posiciones descubiertas
  7: 4.09,   // 7 posiciones descubiertas
  8: 5.26,   // 8 posiciones descubiertas
  9: 6.88,   // 9 posiciones descubiertas
  10: 9.17,  // 10 posiciones descubiertas
  11: 12.50, // 11 posiciones descubiertas
  12: 17.50, // 12 posiciones descubiertas
  13: 25.00, // 13 posiciones descubiertas
  14: 37.50, // 14 posiciones descubiertas
  15: 58.33, // 15 posiciones descubiertas
  16: 100.00, // 16 posiciones descubiertas
  17: 183.33, // 17 posiciones descubiertas
  18: 366.67, // 18 posiciones descubiertas
  19: 825.00, // 19 posiciones descubiertas
  20: 2062.50, // 20 posiciones descubiertas
  21: 6187.50  // 21 posiciones descubiertas (máximo posible con 4 huesos)
};

export const MULTIPLICADORES_3_HUESOS: Record<number, number> = {
  4: 1.7,
  5: 1.99,
  6: 2.34,
  7: 2.66,
  8: 3.0,
  9: 3.4,
  10: 3.84,
  11: 4.35,
  12: 4.96,
  13: 5.65,
  14: 6.44,
  15: 7.35,
  16: 8.4,
  17: 9.6,
  18: 10.96,
  19: 12.52,
  20: 14.32,
  21: 16.37,
};

export const MULTIPLICADORES_POR_HUESOS = {
  3: MULTIPLICADORES_3_HUESOS,
  4: MULTIPLICADORES_4_HUESOS,
};

export const DEFAULT_RTP = 0.99;

/**
 * Calcula el multiplicador teórico basado en RTP para 1-24 huesos
 * M(k, b) = floor((RTP / P(k, b)) * 100) / 100
 */
export function calcularMultiplicadorTeorico(
  posicionesDescubiertas: number,
  boneCount: number,
  rtp: number = DEFAULT_RTP,
  boardSize: number = 25
): number {
  if (!Number.isFinite(rtp) || rtp <= 0 || rtp > 1) {
    throw new Error('rtp debe ser un número en el rango (0, 1]');
  }
  const maxSafe = boardSize - boneCount;
  if (
    !Number.isInteger(posicionesDescubiertas) ||
    posicionesDescubiertas < 1 ||
    posicionesDescubiertas > maxSafe
  ) {
    throw new Error(`posicionesDescubiertas debe ser un entero entre 1 y ${maxSafe}`);
  }

  const probability = calcularProbabilidadSecuenciaSinHuesos(
    posicionesDescubiertas,
    boneCount,
    boardSize
  );
  if (probability <= 0) {
    throw new Error('La probabilidad para esa selección es cero');
  }

  return Math.floor((rtp / probability) * 100) / 100;
}

/**
 * Genera la tabla completa de multiplicadores teóricos (RTP) para 1..24 huesos
 */
export function generarTablaMultiplicadoresRTP(
  boneCount: number,
  rtp: number = DEFAULT_RTP,
  boardSize: number = 25
): Record<number, number> {
  if (!Number.isInteger(boneCount) || boneCount < 1 || boneCount >= boardSize) {
    throw new Error(`boneCount debe ser un entero entre 1 y ${boardSize - 1}`);
  }

  const table: Record<number, number> = {};
  const maxSafe = boardSize - boneCount;
  for (let k = 1; k <= maxSafe; k++) {
    table[k] = calcularMultiplicadorTeorico(k, boneCount, rtp, boardSize);
  }
  return table;
}

/**
 * Genera todas las tablas de multiplicadores teóricos para 1 a 24 huesos
 */
export function generarTodasLasTablasRTP(
  rtp: number = DEFAULT_RTP,
  boardSize: number = 25
): Record<number, Record<number, number>> {
  const allTables: Record<number, Record<number, number>> = {};
  for (let boneCount = 1; boneCount < boardSize; boneCount++) {
    allTables[boneCount] = generarTablaMultiplicadoresRTP(boneCount, rtp, boardSize);
  }
  return allTables;
}

export function obtenerTablaMultiplicadores(
  boneCount: number
): Record<number, number> | undefined {
  if (boneCount === 3 || boneCount === 4) {
    return MULTIPLICADORES_POR_HUESOS[boneCount];
  }
  return undefined;
}

/**
 * Configuración de apuestas
 */
export const APUESTA_CONFIG = {
  minima: 0.2,
  incremento: 0.2,
  maxima: 1000 // Límite de seguridad
};

/**
 * Calcula el multiplicador para un número de posiciones descubiertas
 */
export function obtenerMultiplicador(posicionesDescubiertas: number, boneCount: number = 4): number {
  if (boneCount !== 3 && boneCount !== 4) {
    throw new Error('Solo hay tablas de multiplicadores disponibles para 3 y 4 huesos');
  }

  const multiplier = obtenerTablaMultiplicadores(boneCount)?.[posicionesDescubiertas];
  if (multiplier === undefined) {
    throw new Error('No hay multiplicador definido para esa cantidad de posiciones');
  }

  return multiplier;
}

export function calcularProbabilidadSecuenciaSinHuesos(
  posicionesDescubiertas: number,
  boneCount: number = 4,
  boardSize: number = 25
): number {
  if (
    !Number.isInteger(posicionesDescubiertas) ||
    !Number.isInteger(boneCount) ||
    !Number.isInteger(boardSize) ||
    boardSize < 1 ||
    boneCount < 0 ||
    boneCount >= boardSize ||
    posicionesDescubiertas < 0 ||
    posicionesDescubiertas > boardSize
  ) {
    throw new Error('Parámetros inválidos para calcular la probabilidad');
  }

  if (posicionesDescubiertas > boardSize - boneCount) return 0;

  let probability = 1;
  for (let i = 0; i < posicionesDescubiertas; i++) {
    probability *= (boardSize - boneCount - i) / (boardSize - i);
  }
  return probability;
}

export function calcularRetornoEsperado(
  posicionesDescubiertas: number,
  boneCount: number = 4
): { winProbability: number; expectedGrossReturn: number; expectedNetReturn: number } {
  const multiplier = obtenerMultiplicador(posicionesDescubiertas, boneCount);
  const winProbability = calcularProbabilidadSecuenciaSinHuesos(
    posicionesDescubiertas,
    boneCount
  );
  const expectedGrossReturn = winProbability * multiplier;

  return {
    winProbability,
    expectedGrossReturn,
    expectedNetReturn: expectedGrossReturn - 1,
  };
}

/**
 * Calcula la ganancia potencial
 */
export function calcularGanancia(apuesta: number, posicionesDescubiertas: number, boneCount: number = 4): number {
  const multiplicador = obtenerMultiplicador(posicionesDescubiertas, boneCount);
  return apuesta * multiplicador;
}

/**
 * Valida que la apuesta sea válida
 */
export function validarApuesta(apuesta: number): { valida: boolean; error?: string } {
  if (apuesta < APUESTA_CONFIG.minima) {
    return {
      valida: false,
      error: `La apuesta mínima es ${APUESTA_CONFIG.minima}`
    };
  }
  
  if (apuesta > APUESTA_CONFIG.maxima) {
    return {
      valida: false,
      error: `La apuesta máxima es ${APUESTA_CONFIG.maxima}`
    };
  }
  
  // Verificar que sea múltiplo del incremento
  const resto = (apuesta - APUESTA_CONFIG.minima) % APUESTA_CONFIG.incremento;
  if (Math.abs(resto) > 0.001) { // Tolerancia para errores de punto flotante
    return {
      valida: false,
      error: `La apuesta debe ser múltiplo de ${APUESTA_CONFIG.incremento}`
    };
  }
  
  return { valida: true };
}

/**
 * Redondea la apuesta al incremento válido más cercano
 */
export function redondearApuesta(apuesta: number): number {
  const multiplos = Math.round((apuesta - APUESTA_CONFIG.minima) / APUESTA_CONFIG.incremento);
  return APUESTA_CONFIG.minima + (multiplos * APUESTA_CONFIG.incremento);
}

/**
 * Interfaz para gestión de balance
 */
export interface Balance {
  actual: number;
  inicial: number;
  ganado: number;
  perdido: number;
  partidas_jugadas: number;
  partidas_ganadas: number;
  partidas_perdidas: number;
  racha_actual: number; // Positivo = ganadas, Negativo = perdidas
  mejor_racha: number;
  peor_racha: number;
}

/**
 * Clase para gestionar el balance del jugador
 */
export class GestorBalance {
  private balance: Balance;
  private historial: Array<{
    tipo: 'GANANCIA' | 'PERDIDA';
    monto: number;
    balance_anterior: number;
    balance_nuevo: number;
    timestamp: Date;
  }>;
  
  constructor(balanceInicial: number = 100) {
    this.balance = {
      actual: balanceInicial,
      inicial: balanceInicial,
      ganado: 0,
      perdido: 0,
      partidas_jugadas: 0,
      partidas_ganadas: 0,
      partidas_perdidas: 0,
      racha_actual: 0,
      mejor_racha: 0,
      peor_racha: 0
    };
    this.historial = [];
  }
  
  /**
   * Registra una ganancia
   */
  registrarGanancia(apuesta: number, posicionesDescubiertas: number): void {
    const ganancia = calcularGanancia(apuesta, posicionesDescubiertas);
    const ganancia_neta = ganancia - apuesta; // Ganancia sin contar la apuesta
    
    const balance_anterior = this.balance.actual;
    this.balance.actual += ganancia_neta;
    this.balance.ganado += ganancia_neta;
    this.balance.partidas_jugadas++;
    this.balance.partidas_ganadas++;
    
    // Actualizar racha
    if (this.balance.racha_actual >= 0) {
      this.balance.racha_actual++;
    } else {
      this.balance.racha_actual = 1;
    }
    
    if (this.balance.racha_actual > this.balance.mejor_racha) {
      this.balance.mejor_racha = this.balance.racha_actual;
    }
    
    // Registrar en historial
    this.historial.push({
      tipo: 'GANANCIA',
      monto: ganancia_neta,
      balance_anterior,
      balance_nuevo: this.balance.actual,
      timestamp: new Date()
    });
  }
  
  /**
   * Registra una pérdida
   */
  registrarPerdida(apuesta: number): void {
    const balance_anterior = this.balance.actual;
    this.balance.actual -= apuesta;
    this.balance.perdido += apuesta;
    this.balance.partidas_jugadas++;
    this.balance.partidas_perdidas++;
    
    // Actualizar racha
    if (this.balance.racha_actual <= 0) {
      this.balance.racha_actual--;
    } else {
      this.balance.racha_actual = -1;
    }
    
    if (this.balance.racha_actual < this.balance.peor_racha) {
      this.balance.peor_racha = this.balance.racha_actual;
    }
    
    // Registrar en historial
    this.historial.push({
      tipo: 'PERDIDA',
      monto: apuesta,
      balance_anterior,
      balance_nuevo: this.balance.actual,
      timestamp: new Date()
    });
  }
  
  /**
   * Obtiene el balance actual
   */
  obtenerBalance(): Balance {
    return { ...this.balance };
  }
  
  /**
   * Obtiene el historial
   */
  obtenerHistorial(): typeof this.historial {
    return [...this.historial];
  }
  
  /**
   * Calcula estadísticas avanzadas
   */
  obtenerEstadisticas() {
    const roi = this.balance.inicial > 0
      ? ((this.balance.actual - this.balance.inicial) / this.balance.inicial * 100)
      : 0;
    
    const tasa_victoria = this.balance.partidas_jugadas > 0
      ? (this.balance.partidas_ganadas / this.balance.partidas_jugadas * 100)
      : 0;
    
    const ganancia_promedio = this.balance.partidas_ganadas > 0
      ? this.balance.ganado / this.balance.partidas_ganadas
      : 0;
    
    const perdida_promedio = this.balance.partidas_perdidas > 0
      ? this.balance.perdido / this.balance.partidas_perdidas
      : 0;
    
    return {
      balance: this.balance,
      roi: roi.toFixed(2) + '%',
      tasa_victoria: tasa_victoria.toFixed(2) + '%',
      ganancia_promedio: ganancia_promedio.toFixed(2),
      perdida_promedio: perdida_promedio.toFixed(2),
      ratio_ganancia_perdida: perdida_promedio > 0
        ? (ganancia_promedio / perdida_promedio).toFixed(2)
        : 'N/A',
      beneficio_neto: (this.balance.actual - this.balance.inicial).toFixed(2)
    };
  }
  
  /**
   * Genera datos para gráfica de equity
   */
  generarDatosGrafica() {
    const datos = [
      {
        partida: 0,
        balance: this.balance.inicial,
        tipo: 'INICIAL'
      }
    ];
    
    this.historial.forEach((registro, idx) => {
      datos.push({
        partida: idx + 1,
        balance: registro.balance_nuevo,
        tipo: registro.tipo
      });
    });
    
    return datos;
  }
  
  /**
   * Verifica si el jugador puede hacer una apuesta
   */
  puedeApostar(apuesta: number): { puede: boolean; razon?: string } {
    if (apuesta > this.balance.actual) {
      return {
        puede: false,
        razon: `Balance insuficiente. Actual: ${this.balance.actual.toFixed(2)}, Requerido: ${apuesta.toFixed(2)}`
      };
    }
    
    const validacion = validarApuesta(apuesta);
    if (!validacion.valida) {
      return {
        puede: false,
        razon: validacion.error
      };
    }
    
    return { puede: true };
  }
}
