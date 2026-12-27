#!/usr/bin/env python3
"""
Simulación Monte Carlo para:
1. Test de hipótesis nula (azar puro vs. repetición de huesos en casillas previas).
2. Simulador de bankroll y riesgo de ruina para sesiones de MyStake Chicken.
"""

from __future__ import annotations

import random
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from train_from_db import load_games_from_db

BOARD_SIZE = 25
DEFAULT_RTP = 0.99


def safe_sequence_probability(picks: int, bone_count: int, board_size: int = BOARD_SIZE) -> float:
    """Exact probability of picking `picks` safe tiles without hitting a bone."""
    if not (0 <= picks <= board_size) or not (0 <= bone_count < board_size):
        raise ValueError("Invalid picks or bone_count")
    if picks > board_size - bone_count:
        return 0.0
    prob = 1.0
    for i in range(picks):
        prob *= (board_size - bone_count - i) / (board_size - i)
    return prob


def theoretical_multiplier(
    picks: int,
    bone_count: int,
    rtp: float = DEFAULT_RTP,
    board_size: int = BOARD_SIZE,
) -> float:
    """RTP-based payout multiplier rounded down to 2 decimals."""
    prob = safe_sequence_probability(picks, bone_count, board_size)
    if prob <= 0:
        raise ValueError("Zero win probability for the selected picks")
    return int((rtp / prob) * 100) / 100.0


def simulate_bankroll(
    initial_bankroll: float = 100.0,
    stake: float = 1.0,
    bone_count: int = 4,
    target_picks: int = 2,
    stop_loss: float = 20.0,
    take_profit: float = 20.0,
    max_rounds: int = 200,
    sessions: int = 10000,
    rtp: float = DEFAULT_RTP,
    seed: int = 20261227,
) -> dict[str, Any]:
    """Run Monte Carlo bankroll sessions under fixed stake, stop-loss, and take-profit."""
    if initial_bankroll <= 0 or stake <= 0 or sessions < 1 or max_rounds < 1:
        raise ValueError("Bankroll, stake, sessions, and max_rounds must be positive")

    win_prob = safe_sequence_probability(target_picks, bone_count)
    multiplier = theoretical_multiplier(target_picks, bone_count, rtp=rtp)
    net_win = stake * (multiplier - 1.0)
    ev_per_round = win_prob * net_win - (1.0 - win_prob) * stake

    rng = random.Random(seed)
    final_balances: list[float] = []
    max_drawdowns: list[float] = []
    hit_take_profit = 0
    hit_stop_loss = 0
    hit_ruin = 0

    for _ in range(sessions):
        balance = initial_bankroll
        peak = initial_bankroll
        max_dd = 0.0
        lower_bound = max(0.0, initial_bankroll - stop_loss)
        upper_bound = initial_bankroll + take_profit

        for _ in range(max_rounds):
            if balance < stake:
                hit_ruin += 1
                break
            if rng.random() < win_prob:
                balance += net_win
            else:
                balance -= stake

            if balance > peak:
                peak = balance
            drawdown = peak - balance
            if drawdown > max_dd:
                max_dd = drawdown

            if balance >= upper_bound:
                hit_take_profit += 1
                break
            if balance <= lower_bound:
                hit_stop_loss += 1
                break

        final_balances.append(balance)
        max_drawdowns.append(max_dd)

    final_balances.sort()
    p5 = final_balances[int(0.05 * (sessions - 1))]
    p50 = final_balances[int(0.50 * (sessions - 1))]
    p95 = final_balances[int(0.95 * (sessions - 1))]

    return {
        "sessions": sessions,
        "bone_count": bone_count,
        "target_picks": target_picks,
        "win_probability": round(win_prob, 5),
        "multiplier": multiplier,
        "expected_net_per_round": round(ev_per_round, 5),
        "prob_take_profit": round(hit_take_profit / sessions, 4),
        "prob_stop_loss": round(hit_stop_loss / sessions, 4),
        "prob_ruin": round(hit_ruin / sessions, 4),
        "avg_max_drawdown": round(sum(max_drawdowns) / sessions, 2),
        "final_balance_p5": round(p5, 2),
        "final_balance_p50": round(p50, 2),
        "final_balance_p95": round(p95, 2),
    }


def _compute_repeat_rate(games: list[dict[str, Any]]) -> tuple[int, int, float]:
    """Count how often bones land on tiles revealed in the immediately previous game."""
    total_opportunities = 0
    repeat_hits = 0
    for i in range(1, len(games)):
        prev_revealed = set(games[i - 1]["revealed_positions"])
        curr_bones = set(games[i]["bone_positions"])
        total_opportunities += len(prev_revealed)
        repeat_hits += len(prev_revealed & curr_bones)
    rate = (repeat_hits / total_opportunities) if total_opportunities > 0 else 0.0
    return repeat_hits, total_opportunities, rate


def _chi_square_uniform(games: list[dict[str, Any]]) -> float:
    """Chi-square statistic of bone counts across the 25 tiles vs. uniform."""
    counts = [0] * BOARD_SIZE
    total_bones = 0
    for g in games:
        for pos in g["bone_positions"]:
            counts[pos - 1] += 1
            total_bones += 1
    expected = total_bones / BOARD_SIZE if total_bones > 0 else 0.0
    if expected == 0.0:
        return 0.0
    return sum(((c - expected) ** 2) / expected for c in counts)


def run_randomness_test(
    games: list[dict[str, Any]],
    simulations: int = 10000,
    seed: int = 20261227,
) -> dict[str, Any]:
    """Compare real games against Monte Carlo independent uniform random boards."""
    if len(games) < 2:
        return {"error": "Se necesitan al menos 2 partidas reales para el test."}

    # Ensure chronological order (oldest -> newest)
    ordered = sorted(games, key=lambda g: str(g.get("created_at", "")))
    obs_hits, obs_opps, obs_repeat_rate = _compute_repeat_rate(ordered)
    obs_chi2 = _chi_square_uniform(ordered)

    expected_repeat_rate = sum(g["bone_count"] / BOARD_SIZE for g in ordered[1:]) / (len(ordered) - 1)

    rng = random.Random(seed)
    all_tiles = list(range(1, BOARD_SIZE + 1))
    repeat_ge_obs = 0
    chi2_ge_obs = 0

    for _ in range(simulations):
        sim_games = []
        for g in ordered:
            sim_bones = rng.sample(all_tiles, g["bone_count"])
            sim_games.append({
                "bone_count": g["bone_count"],
                "bone_positions": sim_bones,
                "revealed_positions": g["revealed_positions"],
            })
        _, _, sim_repeat_rate = _compute_repeat_rate(sim_games)
        sim_chi2 = _chi_square_uniform(sim_games)

        if sim_repeat_rate >= obs_repeat_rate - 1e-12:
            repeat_ge_obs += 1
        if sim_chi2 >= obs_chi2 - 1e-12:
            chi2_ge_obs += 1

    return {
        "games_analyzed": len(ordered),
        "simulations": simulations,
        "observed_repeat_hits": obs_hits,
        "observed_repeat_opportunities": obs_opps,
        "observed_repeat_rate": round(obs_repeat_rate, 4),
        "expected_repeat_rate": round(expected_repeat_rate, 4),
        "repeat_p_value": round(repeat_ge_obs / simulations, 4),
        "observed_chi_square": round(obs_chi2, 2),
        "chi_square_p_value": round(chi2_ge_obs / simulations, 4),
        "sample_warning": len(ordered) < 50,
    }


def main() -> None:
    print("===== MONTE CARLO: TEST CONTRA AZAR PURO =====")
    games = load_games_from_db(1000)
    rand_result = run_randomness_test(games, simulations=5000)
    for k, v in rand_result.items():
        print(f"  {k}: {v}")

    print("\n===== MONTE CARLO: SIMULADOR DE BANKROLL (10,000 sesiones) =====")
    for target in (1, 2, 3, 4):
        sim = simulate_bankroll(
            initial_bankroll=100.0,
            stake=1.0,
            bone_count=4,
            target_picks=target,
            stop_loss=20.0,
            take_profit=20.0,
            sessions=10000,
        )
        print(
            f"  target={target} | P(win)={sim['win_probability']:.4f} | "
            f"M={sim['multiplier']:.2f} | EV={sim['expected_net_per_round']:+.4f} | "
            f"TP={sim['prob_take_profit']*100:.1f}% | SL={sim['prob_stop_loss']*100:.1f}% | "
            f"P50={sim['final_balance_p50']:.2f}"
        )


if __name__ == "__main__":
    main()
