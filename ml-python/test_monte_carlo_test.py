import unittest

from monte_carlo_test import (
    run_randomness_test,
    safe_sequence_probability,
    simulate_bankroll,
    theoretical_multiplier,
)


class MonteCarloTests(unittest.TestCase):
    def test_probability_and_multiplier(self):
        self.assertAlmostEqual(safe_sequence_probability(1, 4), 0.84, places=6)
        self.assertAlmostEqual(safe_sequence_probability(2, 4), 0.70, places=6)
        self.assertEqual(theoretical_multiplier(1, 4, rtp=0.99), 1.17)
        self.assertEqual(theoretical_multiplier(2, 4, rtp=0.99), 1.41)

    def test_bankroll_simulation_returns_expected_keys(self):
        result = simulate_bankroll(
            initial_bankroll=50.0,
            stake=1.0,
            bone_count=4,
            target_picks=2,
            stop_loss=10.0,
            take_profit=10.0,
            sessions=500,
            seed=42,
        )
        self.assertEqual(result["sessions"], 500)
        self.assertLess(result["expected_net_per_round"], 0)
        self.assertLessEqual(result["final_balance_p5"], result["final_balance_p50"])
        self.assertLessEqual(result["final_balance_p50"], result["final_balance_p95"])

    def test_randomness_test_on_synthetic_games(self):
        games = [
            {
                "created_at": f"2026-12-01T00:0{i}:00Z",
                "bone_count": 4,
                "bone_positions": [1, 2, 3, 4],
                "revealed_positions": [1, 5],
            }
            for i in range(5)
        ]
        result = run_randomness_test(games, simulations=200, seed=42)
        self.assertEqual(result["games_analyzed"], 5)
        self.assertEqual(result["observed_repeat_rate"], 0.5)
        self.assertTrue(result["sample_warning"])


if __name__ == "__main__":
    unittest.main()
