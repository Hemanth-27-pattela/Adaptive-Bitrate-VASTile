"""
representation.py
-----------------

Representation Selection Module

Selects the highest available bitrate representation
that does not exceed the allocated bitrate. Returns selected
representations, residuals, and upgrade costs.

Author:
Hemanth Pattela

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

from typing import Dict, List, Tuple
import config


class RepresentationSelector:
    """
    Selects the optimal representation for each tile based on allocated bandwidth.
    Ensures the selected representation never exceeds the allocated bitrate.
    """

    def __init__(
        self,
        allocated_bitrates: Dict[str, float],
        representations: List[float]
    ):
        if not representations:
            raise ValueError("Representations list cannot be empty.")
        if not allocated_bitrates:
            raise ValueError("Allocated bitrates dictionary cannot be empty.")

        self.allocated_bitrates = allocated_bitrates
        self.representations = sorted(representations)

    # -------------------------------------------------

    def select(self) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, float], Dict[str, float]]:
        """
        Selects representation and computes associated costs.

        Returns
        -------
        Tuple containing 4 Dicts:
        - selected: The selected representation for each tile.
        - residual: The leftover bandwidth after selection.
        - next_available: The next highest representation level.
        - upgrade_cost: The cost to upgrade to the next level.
        """
        print("[Representation] Stage: Executing Representation Selection...")

        selected: Dict[str, float] = {}
        residual: Dict[str, float] = {}
        next_available: Dict[str, float] = {}
        upgrade_cost: Dict[str, float] = {}

        min_rep = self.representations[0]

        for tile, allocated in self.allocated_bitrates.items():

            if allocated < min_rep:
                chosen = 0.0
            else:
                chosen = 0.0
                for bitrate in self.representations:
                    if bitrate <= allocated:
                        chosen = bitrate
                    else:
                        break

            selected[tile] = chosen
            residual[tile] = max(0.0, allocated - chosen)

            # Determine next available representation and upgrade cost
            nxt = None
            for bitrate in self.representations:
                if bitrate > chosen:
                    nxt = bitrate
                    break

            if nxt is not None:
                next_available[tile] = nxt
                upgrade_cost[tile] = nxt - chosen
            else:
                # No upgrade possible
                next_available[tile] = chosen
                upgrade_cost[tile] = float('inf')

        print("[Representation] Stage: Representation Selection Completed.")
        return selected, residual, next_available, upgrade_cost

    # -------------------------------------------------

    def display(self) -> None:
        """
        Helper method to print the selection results.
        """
        try:
            selected, residual, next_available, upgrade_cost = self.select()

            print("=" * 75)
            print("REPRESENTATION SELECTION")
            print("=" * 75)

            total_residual = 0.0

            for tile in self.allocated_bitrates:
                allocated = self.allocated_bitrates[tile]
                chosen = selected[tile]
                left = residual[tile]
                nxt = next_available[tile]
                cost = upgrade_cost[tile]

                total_residual += left

                cost_str = f"{cost:.2f}" if cost != float('inf') else "N/A"
                print(
                    f"{tile:10s} "
                    f"Allocated={allocated:.2f} Mbps | "
                    f"Selected={chosen:.2f} Mbps | "
                    f"Residual={left:.2f} Mbps | "
                    f"Next={nxt:.2f} (Cost: {cost_str})"
                )

            print("-" * 75)
            print(f"Total Residual Bandwidth : {total_residual:.2f} Mbps")

        except Exception as e:
            print(f"Error during Representation Selection display: {e}")


# ==========================================================
# Demo Execution
# ==========================================================

if __name__ == "__main__":
    try:
        allocated = {
            "Tile_1": 2.18,
            "Tile_2": 1.94,
            "Tile_3": 1.70,
            "Tile_4": 0.79,
            "Tile_5": 0.47,
            "Tile_6": 0.31,
            "Tile_7": 0.21,
            "Tile_8": 0.13
        }

        # Reading representations from config module
        available_representations = config.REPRESENTATIONS

        selector = RepresentationSelector(
            allocated,
            available_representations
        )

        selector.display()
    except Exception as e:
        print(f"Error executing independent representation module: {e}")