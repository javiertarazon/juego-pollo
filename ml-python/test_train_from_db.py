import sqlite3
import tempfile
import unittest
from pathlib import Path

from train_from_db import load_games_from_db


class TrainFromDatabaseTests(unittest.TestCase):
    def create_database(self, path: Path) -> sqlite3.Connection:
        connection = sqlite3.connect(path)
        connection.executescript(
            """
            CREATE TABLE ChickenGame (
                id TEXT PRIMARY KEY,
                createdAt TEXT NOT NULL,
                boneCount INTEGER NOT NULL,
                revealedCount INTEGER NOT NULL,
                hitBone INTEGER NOT NULL,
                cashOutPosition INTEGER NOT NULL,
                isSimulated INTEGER NOT NULL
            );
            CREATE TABLE ChickenPosition (
                id TEXT PRIMARY KEY,
                gameId TEXT NOT NULL,
                position INTEGER NOT NULL,
                isChicken INTEGER NOT NULL,
                revealed INTEGER NOT NULL,
                revealOrder INTEGER NOT NULL
            );
            """
        )
        return connection

    def add_game(
        self,
        connection: sqlite3.Connection,
        game_id: str,
        *,
        is_simulated: bool = False,
        bone_positions: set[int] | None = None,
        revealed_positions: list[int] | None = None,
        revealed_count: int | None = None,
        cash_out_position: int = 0,
        hit_bone: bool = False,
    ) -> None:
        bones = bone_positions if bone_positions is not None else {1, 2, 3, 4}
        revealed = revealed_positions if revealed_positions is not None else [5, 6]
        connection.execute(
            "INSERT INTO ChickenGame VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                game_id,
                "2026-01-01T00:00:00Z",
                4,
                len(revealed) if revealed_count is None else revealed_count,
                int(hit_bone),
                cash_out_position,
                int(is_simulated),
            ),
        )
        for position in range(1, 26):
            reveal_order = revealed.index(position) + 1 if position in revealed else 0
            connection.execute(
                "INSERT INTO ChickenPosition VALUES (?, ?, ?, ?, ?, ?)",
                (
                    f"{game_id}-{position}",
                    game_id,
                    position,
                    int(position not in bones),
                    int(position in revealed),
                    reveal_order,
                ),
            )

    def test_loads_only_complete_consistent_real_games(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "games.db"
            connection = self.create_database(path)
            self.add_game(connection, "valid-real", cash_out_position=2)
            self.add_game(connection, "simulated", is_simulated=True, cash_out_position=2)
            self.add_game(
                connection,
                "wrong-bone-count",
                bone_positions={1},
                cash_out_position=2,
            )
            self.add_game(
                connection,
                "wrong-revealed-count",
                revealed_count=3,
                cash_out_position=2,
            )
            connection.commit()
            connection.close()

            games = load_games_from_db(db_path=path)

        self.assertEqual([game["game_id"] for game in games], ["valid-real"])
        self.assertFalse(games[0]["is_simulated"])
        self.assertEqual(games[0]["revealed_positions"], [5, 6])

    def test_rejects_a_missing_database_instead_of_returning_success_shaped_empty_data(self):
        with tempfile.TemporaryDirectory() as directory:
            missing_path = Path(directory) / "missing.db"
            with self.assertRaises(FileNotFoundError):
                load_games_from_db(db_path=missing_path)


if __name__ == "__main__":
    unittest.main()
