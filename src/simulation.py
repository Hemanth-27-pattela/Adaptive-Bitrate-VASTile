"""
simulation.py
-------------

End-to-End Simulation Pipeline for Priority-Based Bitrate Allocation.
Ties all modules together and executes them automatically.

Author:
Hemanth Pattela

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

import time
import json
import numpy as np
from pathlib import Path
from vastile_tiler import VASTileGenerator
from heatmap import HeatmapGenerator
from priority import PriorityCalculator
from bandwidth import EWMABandwidthEstimator
from allocator import BitrateAllocator
from representation import RepresentationSelector
from redistribution import Redistribution
from metrics import MetricsCalculator
from graphs import GraphGenerator
import config


def validate_dts(dts, effective_bandwidth, final_representations, num_upgrades):
    """Enforce strict simulation requirements."""
    # 1. No overlapping DTs
    grid = [[0 for _ in range(config.BASIC_TILE_COLS)] for _ in range(config.BASIC_TILE_ROWS)]
    for dt in dts:
        for r in range(dt.bt_y, dt.bt_y + dt.bt_height):
            for c in range(dt.bt_x, dt.bt_x + dt.bt_width):
                if grid[r][c] == 1:
                    raise ValueError(f"Overlap detected at BT ({r}, {c})")
                grid[r][c] = 1
                
    # 2. Complete region coverage
    uncovered = sum(row.count(0) for row in grid)
    if uncovered > 0:
        raise ValueError(f"Incomplete frame coverage. {uncovered} BTs missing.")

    # 3. Valid boundaries (within grid)
    for dt in dts:
        if dt.bt_x < 0 or dt.bt_y < 0 or dt.bt_x + dt.bt_width > config.BASIC_TILE_COLS or dt.bt_y + dt.bt_height > config.BASIC_TILE_ROWS:
            raise ValueError(f"DT {dt.tile_id} out of bounds")

    # 4. priority sum = 1
    total_priority = sum(dt.priority for dt in dts)
    if not (0.99 <= total_priority <= 1.01):
        raise ValueError(f"Priority sum != 1.0 (Sum: {total_priority})")

    # 5. Representation validity
    valid_reps = set(config.REPRESENTATIONS)
    valid_reps.add(0.0)
    for r in final_representations.values():
        if r not in valid_reps:
            raise ValueError(f"Invalid representation selected: {r}")

    # 6. Budget not exceeded
    if sum(final_representations.values()) > effective_bandwidth + 0.001:
        raise ValueError("Bitrate budget exceeded")


def main() -> None:
    print("\n" + "=" * 70)
    print("STARTING VASTile + IPBA SIMULATION")
    print("=" * 70 + "\n")

    start_time = time.time()

    try:
        # ============================================================
        # 1. VASTile Generation
        # ============================================================
        trace_dir = config.PATHS["dataset"] / config.PATHS["video_name"]
        trace_files = list(trace_dir.glob("*.csv"))
        if not trace_files:
            trace_files = [config.PATHS["dataset"] / config.PATHS["video_name"] / config.PATHS["user_file"]]
            
        tiler = VASTileGenerator(trace_files=[str(f) for f in trace_files])
        dts = tiler.run()
        
        for dt in dts:
            dt.heat = np.sum(tiler.norm_vm[dt.bt_y:dt.bt_y+dt.bt_height, dt.bt_x:dt.bt_x+dt.bt_width])

        heat_values = {dt.tile_id: dt.heat for dt in dts}

        # ============================================================
        # 2. Priority Calculation
        # ============================================================
        priority_calc = PriorityCalculator(heat_values)
        priorities = priority_calc.normalize_priorities()
        
        for dt in dts:
            dt.priority = priorities[dt.tile_id]

        # ============================================================
        # 3. Bandwidth Estimation
        # ============================================================
        estimator = EWMABandwidthEstimator(
            alpha=config.BANDWIDTH_PARAMS["ewma_alpha"],
            reservation_factor=config.BANDWIDTH_PARAMS["safety_margin"]
        )
        for bw in config.BANDWIDTH_SAMPLES:
            estimator.update(bw)
        effective_bandwidth = estimator.get_effective_bandwidth()

        # ============================================================
        # 4. Bitrate Allocation
        # ============================================================
        allocator = BitrateAllocator(effective_bandwidth, priorities)
        allocated_bitrates = allocator.allocate()

        # ============================================================
        # 5. Representation Selection
        # ============================================================
        selector = RepresentationSelector(allocated_bitrates, config.REPRESENTATIONS)
        initial_selected, residual, _, _ = selector.select()
        initial_residual = sum(residual.values())

        # ============================================================
        # 6. Redistribution (Pass-Based)
        # ============================================================
        redistribution_algo = Redistribution(
            priorities=priorities,
            selected=initial_selected,
            residual_pool=initial_residual,
            representations=config.REPRESENTATIONS
        )
        final_representations, final_residual, num_upgrades = redistribution_algo.redistribute()

        execution_time = time.time() - start_time
        
        # ============================================================
        # 7. Validation
        # ============================================================
        validate_dts(dts, effective_bandwidth, final_representations, num_upgrades)
        
        # ============================================================
        # 8. Export JSON
        # ============================================================
        export_data = []
        for dt in dts:
            export_data.append({
                "tile_id": dt.tile_id,
                "region": dt.region,
                "bt_x": int(dt.bt_x),
                "bt_y": int(dt.bt_y),
                "bt_width": int(dt.bt_width),
                "bt_height": int(dt.bt_height),
                "area": int(dt.area),
                "heat": float(dt.heat),
                "priority": float(dt.priority),
                "allocated": float(allocated_bitrates[dt.tile_id]),
                "final_rep": float(final_representations[dt.tile_id])
            })
        
        config.PATHS["results"].mkdir(parents=True, exist_ok=True)
        with open(config.PATHS["results"] / "vastile_tiles.json", "w") as f:
            json.dump(export_data, f, indent=4)
            
        print("[Export] Saved vastile_tiles.json")

        # ============================================================
        # 9. Metrics Calculation
        # ============================================================
        metrics = MetricsCalculator.compute_all(
            effective_bandwidth=effective_bandwidth,
            priorities=priorities,
            allocated_bitrates=allocated_bitrates,
            initial_residual=initial_residual,
            final_residual=final_residual,
            final_representations=final_representations,
            num_upgrades=num_upgrades,
            execution_time=execution_time,
            dts=dts
        )
        MetricsCalculator.display(metrics)

        # ============================================================
        # 10. Graphs Generation
        # ============================================================
        graph_data = {
            'priorities': priorities,
            'allocated_bitrates': allocated_bitrates,
            'initial_selected': initial_selected,
            'final_representations': final_representations,
            'initial_residual': initial_residual,
            'final_residual': final_residual,
            'effective_bandwidth': effective_bandwidth,
            'num_upgrades': num_upgrades,
            'avg_allocated': metrics["Average_Tile_Bitrate_Mbps"],
            'avg_selected': metrics["Average_Selected_Representation_Mbps"],
            'dts': dts
        }
        
        graph_gen = GraphGenerator(config.PATHS["results"])
        graph_gen.generate_all(graph_data)

        print("\n" + "=" * 70)
        print("SIMULATION COMPLETED SUCCESSFULLY")
        print("=" * 70)

    except Exception as e:
        print("\n" + "=" * 70)
        print(f"SIMULATION FAILED: {e}")
        import traceback
        traceback.print_exc()
        print("=" * 70)

if __name__ == "__main__":
    main()