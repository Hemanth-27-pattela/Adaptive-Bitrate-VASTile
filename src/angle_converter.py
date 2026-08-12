"""
angle_converter.py
------------------

Converts a normalized 3D viewing direction vector
(X, Y, Z) into Yaw and Pitch angles.

Equivalent to MATLAB ConvVec2Angl().

Author:
Hemanth Pattela

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

import math
from typing import Tuple


class AngleConverter:
    """
    Convert normalized XYZ direction vectors
    into Yaw and Pitch angles.
    """

    @staticmethod
    def xyz_to_yaw_pitch(
        x: float,
        y: float,
        z: float
    ) -> Tuple[float, float]:
        """
        Parameters
        ----------
        x, y, z
            Normalized direction vector.

        Returns
        -------
        yaw : float
            Horizontal angle in degrees.

        pitch : float
            Vertical angle in degrees.
        """

        # Horizontal angle
        yaw = math.degrees(
            math.atan2(y, x)
        )

        # Vertical angle
        pitch = math.degrees(
            math.asin(z)
        )

        return yaw, pitch


# ==========================================================
# Demo
# ==========================================================

if __name__ == "__main__":

    samples = [

        (0.35023, 0.93595, -0.03657),

        (0.34668, 0.93718, -0.03887),

        (0.34514, 0.93760, -0.04223),

        (0.0, 0.0, 1.0),

        (1.0, 0.0, 0.0),

        (0.0, 1.0, 0.0)

    ]

    print("=" * 60)
    print("XYZ -> YAW / PITCH")
    print("=" * 60)

    for x, y, z in samples:

        yaw, pitch = AngleConverter.xyz_to_yaw_pitch(
            x,
            y,
            z
        )

        print(
            f"XYZ=({x:.5f}, {y:.5f}, {z:.5f})"
        )

        print(
            f"Yaw   : {yaw:.2f}°"
        )

        print(
            f"Pitch : {pitch:.2f}°"
        )

        print("-" * 60)