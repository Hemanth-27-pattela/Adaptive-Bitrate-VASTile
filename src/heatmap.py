"""
heatmap.py
----------

Generates tile heat values from viewport traces.
Reproduces MATLAB's fspecial and mixMapKern faithfully.

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles

Author:
Hemanth Pattela
"""

import math
import pandas as pd
import numpy as np
from pathlib import Path
from collections import defaultdict
from typing import Dict, Tuple
from angle_converter import AngleConverter
import config


class HeatmapGenerator:
    """
    Generates viewport heatmaps from traces and maps them to tiles.
    """

    def __init__(self, csv_path: str, rows: int = 4, cols: int = 2):
        self.csv_path = Path(csv_path)
        self.rows = rows
        self.cols = cols

        # MATLAB Output Width & Height
        self.width = int(1920 / 4)
        self.height = int(1080 / 4)

        # Generate kernel exactly as MATLAB fspecial('gaussian', ceil(width*(10/360)), 2)
        hsize = math.ceil(self.width * (10.0 / 360.0))
        self.kernel = self._generate_gaussian_kernel(size=hsize, sigma=2.0)

    # ---------------------------------------------------------

    def _generate_gaussian_kernel(self, size: int, sigma: float) -> np.ndarray:
        """
        Generates a 2D Gaussian kernel identical to MATLAB's fspecial('gaussian').
        """
        if size % 2 == 0:
            x, y = np.mgrid[-size / 2 + 0.5:size / 2, -size / 2 + 0.5:size / 2]
        else:
            x, y = np.mgrid[-size // 2 + 1:size // 2 + 1, -size // 2 + 1:size // 2 + 1]
            
        g = np.exp(-(x**2 + y**2) / (2 * sigma**2))
        return g / g.sum()

    # ---------------------------------------------------------

    def _mix_map_kern(self, map_array: np.ndarray, x_yaw: float, y_pitch: float) -> np.ndarray:
        """
        Applies the gaussian kernel to the map array at the specified yaw and pitch,
        simulating MATLAB's mixMapKern function.
        """
        s = self.kernel.shape[0]

        # MATLAB 1-based indexing calculations translated
        cx = ((x_yaw + 180) / 360) * self.width
        cy = ((90 - y_pitch) / 180) * self.height

        start_i = math.ceil(cx - s / 2)
        end_i = math.ceil(cx + s / 2) - 1

        start_j = math.ceil(cy - s / 2)
        end_j = math.ceil(cy + s / 2) - 1

        for i in range(start_i, end_i + 1):
            for j in range(start_j, end_j + 1):

                py_j = j - 1
                if py_j < 0 or py_j >= self.height:
                    continue

                kern_j = math.ceil(j - cy + s / 2) - 1
                kern_i = math.ceil(i - cx + s / 2) - 1

                py_i = i - 1
                if py_i < 0:
                    py_i += self.width
                elif py_i >= self.width:
                    py_i -= self.width

                map_array[py_j, py_i] += self.kernel[kern_j, kern_i]

        return map_array

    # ---------------------------------------------------------

    def generate_matrix(self, df: pd.DataFrame) -> np.ndarray:
        """
        Generates the raw 2D heatmap matrix from the dataframe.
        """
        print("[Heatmap] Stage: Executing Heatmap Generation...")

        map_array = np.zeros((self.height, self.width))
        valid_rows = 0

        for _, row in df.iterrows():
            try:
                x = float(row[5])
                y = float(row[6])
                z = float(row[7])
            except (ValueError, KeyError, IndexError):
                continue
                
            yaw, pitch = AngleConverter.xyz_to_yaw_pitch(x, y, z)
            map_array = self._mix_map_kern(map_array, yaw, pitch)
            valid_rows += 1
            
        if valid_rows == 0:
            raise ValueError("No valid viewport data found in trace.")

        # Normalize the map by number of accumulated points (similar to MATLAB map=map/num)
        map_array /= valid_rows
        
        # Apply histogram equalization to the Average VM to get Normalized VM
        # Note: According to the plan, histogram equalization should happen after averaging
        # all users. If we only have one user here, we still apply it.
        map_array = self._histogram_equalization(map_array)

        print("[Heatmap] Stage: Heatmap Matrix Generation Completed.")
        return map_array

    def _histogram_equalization(self, img_array: np.ndarray) -> np.ndarray:
        """
        Simple histogram equalization to normalize the VM.
        """
        # flatten the array
        flat = img_array.flatten()
        # sort the values
        sorted_flat = np.sort(flat)
        # cumulative distribution function
        cdf = np.arange(len(sorted_flat)) / float(len(sorted_flat) - 1)
        # interpolate to get equalized values
        equalized = np.interp(flat, sorted_flat, cdf).reshape(img_array.shape)
        return equalized

    def query_heat(self, map_array: np.ndarray, x: int, y: int, w: int, h: int) -> float:
        """
        Queries the total heat within a given rectangular boundary on the 2D matrix.
        Coordinates should be scaled to the map_array dimensions.
        """
        return np.sum(map_array[y:y+h, x:x+w])

# ==========================================================
# Independent Execution
# ==========================================================

if __name__ == "__main__":
    try:
        csv_path = config.PATHS["dataset"] / config.PATHS["video_name"] / config.PATHS["user_file"]
        df = pd.read_csv(csv_path, header=None)
        
        generator = HeatmapGenerator(csv_path=str(csv_path))

        heat_matrix = generator.generate_matrix(df)

        print("=" * 60)
        print("GENERATED VIEWPORT MAP MATRIX")
        print("=" * 60)
        print(f"Matrix shape: {heat_matrix.shape}")
        print(f"Max value: {heat_matrix.max():.4f}, Min value: {heat_matrix.min():.4f}")
        print("-" * 60)
    except Exception as e:
        print(f"Error during Heatmap execution: {e}")