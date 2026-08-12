"""
allocator.py
------------

Priority-Based Bitrate Allocation (IPBA)

Allocates the effective bandwidth among tiles
proportionally to their priority scores.

Author:
Hemanth Pattela

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

from typing import Dict
from priority import PriorityCalculator
from heatmap import HeatmapGenerator
from bandwidth import EWMABandwidthEstimator
import config


class BitrateAllocator:
    """
    Distributes effective bandwidth proportionally according to tile priorities.
    """

    def __init__(
        self,
        effective_bandwidth: float,
        priorities: Dict[str, float]
    ):
        if effective_bandwidth < 0:
            raise ValueError("Effective bandwidth cannot be negative.")
        if not priorities:
            raise ValueError("Priorities dictionary cannot be empty.")

        self.effective_bandwidth = effective_bandwidth
        self.priorities = priorities

    # -------------------------------------------------

    def allocate(self) -> Dict[str, float]:
        """
        Calculates the bitrate allocation for each tile.

        Returns
        -------
        Dict[str, float]
            A dictionary mapping tile names to their allocated bitrate.
        """
        print("[Allocator] Stage: Executing Bitrate Allocation...")

        allocation: Dict[str, float] = {}

        for tile, priority in self.priorities.items():
            allocation[tile] = priority * self.effective_bandwidth

        print("[Allocator] Stage: Bitrate Allocation Completed.")
        return allocation

    # -------------------------------------------------

    def display(self) -> None:
        """
        Helper method to output the allocation results.
        """
        try:
            allocation = self.allocate()

            print("=" * 60)
            print("BITRATE ALLOCATION")
            print("=" * 60)

            total = 0.0

            for tile, bitrate in allocation.items():
                total += bitrate
                print(f"{tile:10s} : {bitrate:.2f} Mbps")

            print("-" * 60)
            print(f"Total Allocated : {total:.2f} Mbps")

        except Exception as e:
            print(f"Error during Allocator display: {e}")


# ===================================================
# Demo Execution
# ===================================================

if __name__ == "__main__":
    try:
        # Integrating previous modules to avoid hardcoded values in demo
        csv_path = config.PATHS["dataset"] / config.PATHS["video_name"] / config.PATHS["user_file"]
        
        heatmap_gen = HeatmapGenerator(str(csv_path), config.TILE_LAYOUT["rows"], config.TILE_LAYOUT["cols"])
        heat_values = heatmap_gen.generate()
        
        priority_calc = PriorityCalculator(heat_values)
        priorities = priority_calc.normalize_priorities()

        estimator = EWMABandwidthEstimator(
            alpha=config.BANDWIDTH_PARAMS["ewma_alpha"],
            reservation_factor=config.BANDWIDTH_PARAMS["safety_margin"]
        )
        # Update with a sample to generate an effective bandwidth
        for bw in config.BANDWIDTH_SAMPLES:
            estimator.update(bw)
            
        effective_bandwidth = estimator.get_effective_bandwidth()

        allocator = BitrateAllocator(
            effective_bandwidth,
            priorities
        )

        allocator.display()

    except Exception as e:
        print(f"Error executing independent allocator module: {e}")