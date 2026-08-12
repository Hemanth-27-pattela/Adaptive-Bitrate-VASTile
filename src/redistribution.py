"""
redistribution.py
-----------------

Iterative Priority-Based Bitrate Allocation (IPBA)

Pass-Based Redistribution Algorithm:
Redistributes unused bandwidth to eligible tiles based
on priority. In each pass, a tile can receive at most
one upgrade. Repeats until residual is zero or no
further upgrades are possible.

Author:
Hemanth Pattela

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

from typing import Dict, List, Tuple
import config


class Redistribution:
    """
    Handles the redistribution of leftover residual bandwidth
    among tiles based on their priority score.
    """

    def __init__(
        self,
        priorities: Dict[str, float],
        selected: Dict[str, float],
        residual_pool: float,
        representations: List[float]
    ):
        if not priorities or not selected:
            raise ValueError("Priorities and selected representations must not be empty.")
        if not representations:
            raise ValueError("Representations list must not be empty.")

        self.priorities = priorities
        self.selected = selected
        self.residual_pool = max(0.0, residual_pool)
        self.representations = sorted(representations)

    # --------------------------------------------------

    def next_representation(self, current: float) -> float:
        """
        Determines the next higher representation step from current.
        Returns None if already at max representation.
        """
        for bitrate in self.representations:
            if bitrate > current:
                return bitrate
        return None

    # --------------------------------------------------

    def redistribute(self) -> Tuple[Dict[str, float], float, int]:
        """
        Executes the Pass-Based Redistribution algorithm.

        Returns
        -------
        Tuple containing:
        - upgraded: The final dictionary of allocated bitrates.
        - residual_pool: The remaining bandwidth after all passes.
        - num_upgrades: The total number of tile upgrades performed.
        """
        print("[Redistribution] Stage: Executing Pass-Based Redistribution...")

        upgraded = self.selected.copy()
        
        # Sort tiles by priority (descending)
        ordered_tiles = sorted(
            self.priorities.items(),
            key=lambda x: x[1],
            reverse=True
        )

        pass_number = 1
        total_upgrades = 0

        while True:
            upgraded_this_pass = False

            print(f"  [Pass {pass_number}] Starting with Residual: {self.residual_pool:.2f} Mbps")

            # Check each tile exactly once per pass
            for tile, _ in ordered_tiles:
                current = upgraded[tile]
                nxt = self.next_representation(current)

                if nxt is None:
                    continue

                upgrade_cost = nxt - current

                # Upgrade if sufficient residual remains
                if self.residual_pool >= upgrade_cost:
                    upgraded[tile] = nxt
                    self.residual_pool -= upgrade_cost
                    upgraded_this_pass = True
                    total_upgrades += 1

                    print(
                        f"    Upgraded {tile} : "
                        f"{current:.2f} -> {nxt:.2f} Mbps "
                        f"(Cost={upgrade_cost:.2f})"
                    )

            if not upgraded_this_pass:
                # Break if no tile was upgraded during the entire pass
                break

            pass_number += 1
            if self.residual_pool <= 0:
                break

        print("[Redistribution] Stage: Redistribution Completed.")
        return upgraded, self.residual_pool, total_upgrades


# ===================================================
# Demo Execution
# ===================================================

if __name__ == "__main__":
    try:
        priorities = {
            "Tile_1": 0.2814,
            "Tile_2": 0.2508,
            "Tile_3": 0.2203,
            "Tile_4": 0.1017,
            "Tile_5": 0.0610,
            "Tile_6": 0.0407,
            "Tile_7": 0.0271,
            "Tile_8": 0.0169
        }

        selected = {
            "Tile_1": 2.0,
            "Tile_2": 1.5,
            "Tile_3": 1.5,
            "Tile_4": 0.5,
            "Tile_5": 0.0,
            "Tile_6": 0.0,
            "Tile_7": 0.0,
            "Tile_8": 0.0
        }

        residual = 2.23
        representations = config.REPRESENTATIONS

        algo = Redistribution(
            priorities,
            selected,
            residual,
            representations
        )

        upgraded, left, upgrades_count = algo.redistribute()

        print("\n" + "=" * 60)
        print("FINAL REPRESENTATIONS")
        print("=" * 60)

        for tile, bitrate in upgraded.items():
            print(f"{tile:10s} : {bitrate:.2f} Mbps")

        print("-" * 60)
        print(f"Total Upgrades : {upgrades_count}")
        print(f"Residual Left  : {left:.2f} Mbps")

    except Exception as e:
        print(f"Error executing independent redistribution module: {e}")