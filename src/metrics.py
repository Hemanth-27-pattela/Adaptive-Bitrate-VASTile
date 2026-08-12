"""
metrics.py
----------

Calculates performance metrics for the bitrate allocation simulation.

Author:
Hemanth Pattela

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

from typing import Dict
import itertools


from vastile_tiler import DerivedTile
from typing import Dict, List

class MetricsCalculator:
    """
    Computes all relevant metrics for the simulation run.
    """

    @staticmethod
    def calculate_priority_preservation(
        priorities: Dict[str, float],
        final_representations: Dict[str, float]
    ) -> float:
        """
        Computes the percentage of priority ordering maintained.
        If priority(A) > priority(B), then rep(A) >= rep(B) should hold.
        """
        tiles = list(priorities.keys())
        if len(tiles) < 2:
            return 100.0

        total_pairs = 0
        maintained_pairs = 0

        # Generate all unique pairs
        for tile_a, tile_b in itertools.combinations(tiles, 2):
            total_pairs += 1
            
            p_a, p_b = priorities[tile_a], priorities[tile_b]
            r_a, r_b = final_representations[tile_a], final_representations[tile_b]

            if p_a > p_b:
                if r_a >= r_b:
                    maintained_pairs += 1
            elif p_b > p_a:
                if r_b >= r_a:
                    maintained_pairs += 1
            else:
                # If priorities are exactly equal, any ordering is acceptable
                maintained_pairs += 1

        if total_pairs == 0:
            return 100.0
            
        return (maintained_pairs / total_pairs) * 100.0

    # -------------------------------------------------

    @staticmethod
    def compute_all(
        effective_bandwidth: float,
        priorities: Dict[str, float],
        allocated_bitrates: Dict[str, float],
        initial_residual: float,
        final_residual: float,
        final_representations: Dict[str, float],
        num_upgrades: int,
        execution_time: float,
        dts: List[DerivedTile] = None
    ) -> Dict[str, float]:
        """
        Computes all requested metrics.

        Returns
        -------
        Dict[str, float]
            A dictionary of all computed metrics.
        """
        print("[Metrics] Stage: Calculating System Metrics...")

        num_tiles = len(final_representations)
        if num_tiles == 0:
            raise ValueError("No tiles provided for metrics calculation.")

        # Average Tile Bitrate (using initial allocation)
        avg_allocated = sum(allocated_bitrates.values()) / num_tiles

        # Average Selected Representation (using final representations)
        avg_selected = sum(final_representations.values()) / num_tiles

        # Bandwidth Utilization
        total_used = effective_bandwidth - final_residual
        bw_utilization = (total_used / effective_bandwidth) * 100.0 if effective_bandwidth > 0 else 0.0

        # Percentage of Residual Reused
        if initial_residual > 0:
            residual_reused = ((initial_residual - final_residual) / initial_residual) * 100.0
        else:
            residual_reused = 0.0

        # Priority Preservation
        priority_preservation = MetricsCalculator.calculate_priority_preservation(priorities, final_representations)

        metrics = {
            "Average_Tile_Bitrate_Mbps": avg_allocated,
            "Residual_Bandwidth_Mbps": final_residual,
            "Bandwidth_Utilization_Percent": bw_utilization,
            "Number_Of_Tile_Upgrades": num_upgrades,
            "Average_Selected_Representation_Mbps": avg_selected,
            "Priority_Preservation_Percent": priority_preservation,
            "Percentage_Of_Residual_Reused": residual_reused,
            "Execution_Time_Seconds": execution_time
        }
        
        # VASTile Geometry Metrics
        if dts is not None and len(dts) > 0:
            areas = [dt.area for dt in dts]
            avg_area = sum(areas) / len(areas)
            min_area = min(areas)
            max_area = max(areas)
            area_var = sum((a - avg_area) ** 2 for a in areas) / len(areas)
            
            metrics["VASTile_Number_Of_Derived_Tiles"] = len(dts)
            metrics["VASTile_Average_Tile_Area_BTs"] = avg_area
            metrics["VASTile_Minimum_Tile_Area_BTs"] = min_area
            metrics["VASTile_Maximum_Tile_Area_BTs"] = max_area
            metrics["VASTile_Tile_Area_Variance"] = area_var

        print("[Metrics] Stage: Metrics Calculation Completed.")
        return metrics

    # -------------------------------------------------

    @staticmethod
    def display(metrics: Dict[str, float]) -> None:
        """
        Prints the metrics in a clean format.
        """
        print("\n" + "=" * 60)
        print("SIMULATION METRICS")
        print("=" * 60)

        for key, value in metrics.items():
            formatted_key = key.replace("_", " ")
            print(f"{formatted_key:45s} : {value:.4f}")

        print("-" * 60)

# ==========================================================
# Demo Execution
# ==========================================================
if __name__ == "__main__":
    try:
        sample_metrics = MetricsCalculator.compute_all(
            effective_bandwidth=10.0,
            priorities={"Tile_1": 0.6, "Tile_2": 0.4},
            allocated_bitrates={"Tile_1": 6.0, "Tile_2": 4.0},
            initial_residual=2.0,
            final_residual=0.5,
            final_representations={"Tile_1": 6.0, "Tile_2": 3.0},
            num_upgrades=1,
            execution_time=0.15
        )
        MetricsCalculator.display(sample_metrics)
    except Exception as e:
        print(f"Error executing independent metrics module: {e}")
