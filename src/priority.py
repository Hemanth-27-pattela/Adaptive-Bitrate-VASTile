"""
priority.py
-----------

Computes normalized priority scores for variable-sized tiles.

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles

Author:
Hemanth Pattela
"""

from typing import Dict


class PriorityCalculator:

    def __init__(self, tile_heat_values: Dict[str, float]):

        self.tile_heat_values = tile_heat_values

    # -----------------------------------------------------

    def normalize_priorities(self) -> Dict[str, float]:
        """
        Normalizes the raw heat values so they sum to 1.0.
        """
        print("[Priority] Stage: Executing Priority Calculation...")
        total_heat = sum(self.tile_heat_values.values())

        if total_heat == 0:
            raise ValueError(
                "Total heat cannot be zero."
            )

        priorities = {}

        for tile, heat in self.tile_heat_values.items():

            priorities[tile] = heat / total_heat

        print("[Priority] Stage: Priority Calculation Completed.")
        return priorities

    # -----------------------------------------------------

    def display(self) -> None:

        priorities = self.normalize_priorities()

        print("=" * 60)
        print("NORMALIZED TILE PRIORITIES")
        print("=" * 60)

        total = 0

        for tile, value in priorities.items():

            total += value

            print(
                f"{tile:10s} : {value:.4f}"
            )

        print("-" * 60)

        print(
            f"Total Priority : {total:.4f}"
        )


# ======================================================
# Demo
# ======================================================

if __name__ == "__main__":

    heat_values = {

        "Tile_1": 0.83,
        "Tile_2": 0.74,
        "Tile_3": 0.65,
        "Tile_4": 0.30,
        "Tile_5": 0.18,
        "Tile_6": 0.12,
        "Tile_7": 0.08,
        "Tile_8": 0.05

    }

    calculator = PriorityCalculator(
        heat_values
    )

    calculator.display()