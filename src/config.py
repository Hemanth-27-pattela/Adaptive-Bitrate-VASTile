"""
config.py
---------

Configuration module for Priority-Based Bitrate Allocation simulation
and VASTile/VAD360 Variable-Sized Tile Generation.

"""

from pathlib import Path
from typing import List, Dict

# ============================================================
# Representation Ladder (Simulation Parameter - NOT VASTile)
# ============================================================
# Bitrates available for selection in Mbps
REPRESENTATIONS: List[float] = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0]

# ============================================================
# Bandwidth Estimation Parameters (Simulation Parameter)
# ============================================================
BANDWIDTH_PARAMS: Dict[str, float] = {
    "ewma_alpha": 0.3,
    "safety_margin": 0.10
}

# Example bandwidth trace used for estimation in the simulation
BANDWIDTH_SAMPLES: List[float] = [18.0, 22.0, 19.0, 21.0, 23.0, 20.0]

# ============================================================
# VASTile/VAD360 Tiling Parameters
# ============================================================
# 10x20 Basic Tile (BT) Grid Representation
BASIC_TILE_ROWS = 10
BASIC_TILE_COLS = 20

# Frame Sampling
FRAME_SAMPLE_GAP_SEC = 0.5

# Thresholding configuration
TH_A_CANDIDATES = [0.4, 0.5, 0.6, 0.7]
TH_BUF_CANDIDATES = [0.1, 0.2, 0.3, 0.4]
TH_F = 0.9
TARGET_FOV_COVERAGE = 0.80
BLOB_AREA_PERCENTILE = 0.95

# Gamma constraint (Max DT dimension scaling)
# Experimental values from VAD360: 0.25, 0.50, 1.00
GAMMA = 0.50

# ============================================================
# Paths
# ============================================================
BASE_DIR = Path(__file__).parent.parent
PATHS = {
    "dataset": BASE_DIR / "2019-360dataset" / "Traces",
    "video_name": "1CSD3Y",
    "user_file": "1CSD3Y_10.csv",
    "results": BASE_DIR / "results"
}
