#!/usr/bin/env python3
"""
📥 ENTRENAR MODELO DESDE BASE DE DATOS
======================================
Lee las partidas almacenadas en SQLite y entrena el servicio ML Python.
Se ejecuta automáticamente al iniciar o manualmente.
"""

import sys
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

# Agregar directorio actual al path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from neural_network import ChickenNeuralNetwork
from pattern_analyzer import PatternAnalyzer
from markov_predictor import MarkovPredictor
from ensemble import EnsemblePredictor

DB_PATH = Path(__file__).resolve().parent.parent / 'prisma' / 'dev.db'


def build_training_game(game: sqlite3.Row, positions: list[sqlite3.Row]) -> dict | None:
    """Return a complete, internally consistent real game, otherwise exclude it."""
    if bool(game['isSimulated']):
        return None

    bone_count = int(game['boneCount'])
    if bone_count not in (2, 3, 4) or len(positions) != 25:
        return None

    board_positions = [int(position['position']) for position in positions]
    if sorted(board_positions) != list(range(1, 26)):
        return None

    bone_positions = [
        int(position['position']) for position in positions if not bool(position['isChicken'])
    ]
    chicken_positions = [
        int(position['position']) for position in positions if bool(position['isChicken'])
    ]
    if len(bone_positions) != bone_count or len(chicken_positions) != 25 - bone_count:
        return None

    revealed_rows = [
        position for position in positions
        if bool(position['revealed']) and int(position['revealOrder']) > 0
    ]
    invalid_reveal_rows = [
        position for position in positions
        if bool(position['revealed']) != (int(position['revealOrder']) > 0)
    ]
    reveal_orders = sorted(int(position['revealOrder']) for position in revealed_rows)
    if invalid_reveal_rows or reveal_orders != list(range(1, len(revealed_rows) + 1)):
        return None

    revealed_rows.sort(key=lambda position: int(position['revealOrder']))
    revealed_positions = [int(position['position']) for position in revealed_rows]
    if len(revealed_positions) != int(game['revealedCount']) or not revealed_positions:
        return None

    revealed_bones = [position for position in revealed_positions if position in bone_positions]
    cash_out_position = int(game['cashOutPosition'] or 0)
    hit_bone = bool(game['hitBone'])
    if hit_bone:
        if len(revealed_bones) != 1 or revealed_positions[-1] != revealed_bones[0] or cash_out_position != 0:
            return None
    elif revealed_bones or cash_out_position != len(revealed_positions):
        return None

    return {
        "game_id": game['id'],
        "created_at": game['createdAt'],
        "bone_positions": bone_positions,
        "chicken_positions": chicken_positions,
        "revealed_positions": revealed_positions,
        "hit_bone": hit_bone,
        "bone_count": bone_count,
        "cash_out_position": cash_out_position,
        "is_simulated": False,
    }


def load_games_from_db(limit: int = 500, db_path: Path = DB_PATH) -> list[dict]:
    """Load only complete, consistent, non-simulated games from SQLite."""
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    if not db_path.is_file():
        raise FileNotFoundError(f"Database not found: {db_path}")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT g.id, g.createdAt, g.boneCount, g.revealedCount, g.hitBone,
                   g.cashOutPosition, g.isSimulated
            FROM ChickenGame g
            WHERE g.isSimulated = 0
            ORDER BY g.createdAt DESC
            LIMIT ?
        """, (limit,))

        game_data = []
        excluded_count = 0
        for game in cursor.fetchall():
            cursor.execute("""
                SELECT position, isChicken, revealed, revealOrder
                FROM ChickenPosition
                WHERE gameId = ?
                ORDER BY position
            """, (game['id'],))
            training_game = build_training_game(game, cursor.fetchall())
            if training_game is None:
                excluded_count += 1
            else:
                game_data.append(training_game)
    finally:
        conn.close()

    print(f"Loaded {len(game_data)} eligible real games; excluded {excluded_count} incomplete/invalid records.")
    return game_data


def train_from_db(epochs: int = 150):
    """Train models only on eligible real games stored in SQLite."""
    print("\n===== DATABASE TRAINING =====\n")

    if epochs < 1:
        raise ValueError("epochs must be a positive integer")

    try:
        games = load_games_from_db(1000)
    except (OSError, sqlite3.Error) as error:
        print(f"Training stopped: {error}", file=sys.stderr)
        return None

    if len(games) < 5:
        print(f"Training stopped: only {len(games)} eligible real games; at least 5 are required.", file=sys.stderr)
        return None

    # Inicializar modelos
    nn = ChickenNeuralNetwork()
    pa = PatternAnalyzer()
    mk = MarkovPredictor()
    ens = EnsemblePredictor()

    # Entrenar red neuronal
    print("\n🧠 Entrenando red neuronal...")
    nn_metrics = nn.train(games, epochs=epochs)
    print(f"   ✅ NN Accuracy: {nn_metrics.get('nn_accuracy', 'N/A')}")
    print(f"   ✅ RF Accuracy: {nn_metrics.get('rf_accuracy', 'N/A')}")
    print(f"   ✅ GB Accuracy: {nn_metrics.get('gb_accuracy', 'N/A')}")
    print(f"   ✅ Ensemble Accuracy: {nn_metrics.get('ensemble_accuracy', 'N/A')}")

    # Entrenar pattern analyzer
    print("\n🔍 Entrenando pattern analyzer...")
    pa_metrics = pa.train(games)
    print(f"   ✅ Juegos analizados: {pa_metrics.get('games_analyzed', 'N/A')}")
    print(f"   ✅ Posiciones calientes: {pa_metrics.get('hot_positions', 'N/A')}")
    print(f"   ✅ Rotación activa: {pa_metrics.get('rotation_active', 'N/A')}")

    # Entrenar Markov
    print("\n🔗 Entrenando cadenas de Markov...")
    mk_metrics = mk.train(games)
    print(f"   ✅ Transiciones: {mk_metrics.get('total_transitions', 'N/A')}")
    print(f"   ✅ Entropía: {mk_metrics.get('matrix_entropy', 'N/A')}")

    # Entrenar ensemble
    print("\n🎯 Configurando ensemble...")
    ens_metrics = ens.train(games, nn_model=nn, pattern_model=pa, markov_model=mk)
    print(f"   ✅ Pesos: {ens_metrics.get('weights', 'N/A')}")

    # Probar predicción
    print("\n🧪 Probando predicción...")
    test_pred = ens.predict(
        revealed_positions=[5, 10],
        bone_count=4,
        advisor_type="original",
        target_positions=2,
    )
    print(f"   Posición sugerida: {test_pred.get('position')}")
    print(f"   Confianza: {test_pred.get('confidence'):.3f}")
    print(f"   Estrategia: {test_pred.get('strategy')}")

    # Guardar modelos
    import joblib
    from pathlib import Path
    model_dir = Path(__file__).parent / "models"
    model_dir.mkdir(exist_ok=True)

    model_data = {
        "neural_network": nn,
        "pattern_analyzer": pa,
        "markov": mk,
        "ensemble": ens,
        "total_games": len(games),
        "last_training_time": datetime.now(timezone.utc).isoformat(),
        "version": "2.0.0",
    }
    joblib.dump(model_data, model_dir / "ensemble_model.pkl")
    print(f"\n💾 Modelos guardados en {model_dir}")

    print("\n✅ ===== ENTRENAMIENTO COMPLETADO =====\n")
    return nn_metrics


if __name__ == "__main__":
    epochs = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    train_from_db(epochs=epochs)
