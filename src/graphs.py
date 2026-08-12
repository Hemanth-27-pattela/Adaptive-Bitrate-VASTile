"""
graphs.py
---------

Generates publication-quality graphs for the VASTile allocation simulation.
Saves all figures into the configured results directory.

Author:
Hemanth Pattela

Research:
Priority-Based Bitrate Allocation for VASTile Variable-Sized Tiles
"""

import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from typing import Dict, Any, List
import config


from vastile_tiler import DerivedTile
import matplotlib.patches as patches

class GraphGenerator:
    """
    Generates and saves visual results from the simulation metrics.
    """

    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Style settings for publication quality
        plt.style.use('ggplot')
        self.colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd']

    def _save_plot(self, filename: str) -> None:
        """Helper to save plot and close the figure."""
        filepath = self.output_dir / filename
        plt.tight_layout()
        plt.savefig(filepath, dpi=300)
        plt.close()
        print(f"    Saved: {filename}")

    def plot_priority_distribution(self, priorities: Dict[str, float]) -> None:
        tiles = list(priorities.keys())
        values = list(priorities.values())
        
        # Limit the number of tiles shown on x-axis if there are too many
        if len(tiles) > 20:
            plt.figure(figsize=(15, 6))
            plt.xticks(rotation=90, fontsize=8)
        else:
            plt.figure(figsize=(10, 6))
            plt.xticks(rotation=45)
            
        plt.bar(tiles, values, color=self.colors[0])
        plt.title('Priority Distribution')
        plt.ylabel('Normalized Priority Score')
        self._save_plot('priority_distribution.png')

    def plot_allocated_bitrate(self, allocated: Dict[str, float]) -> None:
        tiles = list(allocated.keys())
        values = list(allocated.values())
        
        if len(tiles) > 20:
            plt.figure(figsize=(15, 6))
            plt.xticks(rotation=90, fontsize=8)
        else:
            plt.figure(figsize=(10, 6))
            plt.xticks(rotation=45)
            
        plt.bar(tiles, values, color=self.colors[1])
        plt.title('Allocated Bitrate per Tile')
        plt.ylabel('Bitrate (Mbps)')
        self._save_plot('allocated_bitrate.png')

    def plot_selected_representation(self, selected: Dict[str, float]) -> None:
        tiles = list(selected.keys())
        values = list(selected.values())
        
        if len(tiles) > 20:
            plt.figure(figsize=(15, 6))
            plt.xticks(rotation=90, fontsize=8)
        else:
            plt.figure(figsize=(10, 6))
            plt.xticks(rotation=45)
            
        plt.bar(tiles, values, color=self.colors[2])
        plt.title('Selected Representation per Tile')
        plt.ylabel('Bitrate (Mbps)')
        self._save_plot('selected_representation.png')

    def plot_residual_bandwidth(self, initial: float, final: float) -> None:
        labels = ['Initial Residual', 'Final Residual']
        values = [initial, final]
        
        plt.figure(figsize=(6, 6))
        plt.bar(labels, values, color=[self.colors[3], self.colors[4]])
        plt.title('Residual Bandwidth')
        plt.ylabel('Bandwidth (Mbps)')
        self._save_plot('residual_bandwidth.png')

    def plot_bandwidth_utilization(self, effective_bw: float, final_residual: float) -> None:
        used = max(0.0, effective_bw - final_residual)
        labels = ['Utilized', 'Residual']
        sizes = [used, final_residual]
        
        plt.figure(figsize=(6, 6))
        plt.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90, colors=[self.colors[0], self.colors[1]])
        plt.title('Bandwidth Utilization')
        plt.axis('equal')
        self._save_plot('bandwidth_utilization.png')

    def plot_before_vs_after_redistribution(self, initial_selected: Dict[str, float], final_selected: Dict[str, float]) -> None:
        # Filter to only show tiles that actually received an upgrade
        upgraded_tiles = [t for t in initial_selected.keys() if final_selected[t] > initial_selected[t]]
        
        # Fallback just in case no tiles were upgraded
        if not upgraded_tiles:
            upgraded_tiles = list(initial_selected.keys())[:20]

        # Map raw bitrates to human-readable video resolutions
        resolutions = {0.0: 'Drop', 0.25: '144p', 0.5: '240p', 1.0: '360p', 1.5: '480p', 
                       2.0: '720p', 3.0: '1080p', 4.0: '1440p', 6.0: '2K', 8.0: '4K'}
        
        # Create a mapping from raw bitrate to an integer index (1 to 10)
        # Starting at 1 ensures that even 'Drop' (0.0) has a visible bar height of 1
        sorted_bitrates = sorted(list(resolutions.keys()))
        bitrate_to_index = {b: i + 1 for i, b in enumerate(sorted_bitrates)}

        initial = [bitrate_to_index[initial_selected[t]] for t in upgraded_tiles]
        final = [bitrate_to_index[final_selected[t]] for t in upgraded_tiles]
        
        x = np.arange(len(upgraded_tiles))
        width = 0.35
        
        if len(upgraded_tiles) > 20:
            plt.figure(figsize=(15, 6))
            plt.xticks(x, upgraded_tiles, rotation=90, fontsize=8)
        else:
            plt.figure(figsize=(12, 6))
            plt.xticks(x, upgraded_tiles, rotation=45)
            
        plt.bar(x - width/2, initial, width, label='Before IPBA', color=self.colors[0])
        plt.bar(x + width/2, final, width, label='After IPBA (Upgraded)', color=self.colors[1])
        
        # Set Y-ticks to the ordinal indices and labels to the resolution names
        y_ticks = [bitrate_to_index[b] for b in sorted_bitrates]
        y_labels = [resolutions[b] for b in sorted_bitrates]
        plt.yticks(y_ticks, y_labels)
        
        # Always show the full ladder up to 4K so the scale of the system is clear
        plt.ylim(0, len(resolutions) + 0.5)
        
        plt.title('Video Quality Upgrades: Before vs After IPBA')
        plt.ylabel('Resolution Quality')
        plt.legend(loc='upper left')
        plt.tight_layout()
        self._save_plot('before_vs_after_redistribution.png')

    def plot_upgrade_count(self, num_upgrades: int) -> None:
        plt.figure(figsize=(4, 6))
        plt.bar(['Total Upgrades'], [num_upgrades], color=self.colors[2])
        plt.title('Number of Tile Upgrades')
        plt.ylabel('Count')
        self._save_plot('upgrade_count.png')

    def plot_average_bitrate(self, avg_allocated: float, avg_selected: float) -> None:
        labels = ['Avg Allocated', 'Avg Final Selected']
        values = [avg_allocated, avg_selected]
        
        plt.figure(figsize=(6, 6))
        plt.bar(labels, values, color=[self.colors[3], self.colors[4]])
        plt.title('Average Bitrate')
        plt.ylabel('Bitrate (Mbps)')
        self._save_plot('average_bitrate.png')
        
    def plot_vastile_layout(self, dts: List[DerivedTile]) -> None:
        fig, ax = plt.subplots(figsize=(10, 5))
        
        for dt in dts:
            color = 'blue' if dt.region == 'FoVf' else \
                    'green' if dt.region == 'FoVb' else \
                    'yellow' if dt.region == 'Buf' else 'gray'
            rect = patches.Rectangle((dt.bt_x, dt.bt_y), dt.bt_width, dt.bt_height, 
                                     linewidth=1, edgecolor='black', facecolor=color, alpha=0.5)
            ax.add_patch(rect)
            
        plt.xlim(0, config.BASIC_TILE_COLS)
        plt.ylim(0, config.BASIC_TILE_ROWS)
        plt.gca().invert_yaxis()
        plt.title('VASTile Derived Tile Layout')
        
        # Add a clear legend for the regions
        legend_elements = [
            patches.Patch(facecolor='blue', alpha=0.5, edgecolor='black', label='FoVf (Front FoV)'),
            patches.Patch(facecolor='yellow', alpha=0.5, edgecolor='black', label='Buf (Buffer)'),
            patches.Patch(facecolor='green', alpha=0.5, edgecolor='black', label='FoVb (Background)')
        ]
        ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.25, 1))
        
        # Prevent the legend from being cut off by saving
        plt.tight_layout()
        self._save_plot('vastile_layout.png')
        
    def plot_tile_area_distribution(self, dts: List[DerivedTile]) -> None:
        areas = [dt.area for dt in dts]
        plt.figure(figsize=(8, 6))
        plt.hist(areas, bins=10, color=self.colors[4], edgecolor='black')
        plt.title('Tile Area Distribution (BTs)')
        plt.xlabel('Area (BT units)')
        plt.ylabel('Frequency')
        self._save_plot('tile_area_distribution.png')

    def plot_priority_preservation(self, priorities: Dict[str, float], final_representations: Dict[str, float]) -> None:
        tiles = list(priorities.keys())
        p_scores = [priorities[t] for t in tiles]
        bitrates = [final_representations[t] for t in tiles]
        
        plt.figure(figsize=(10, 6))
        plt.scatter(p_scores, bitrates, color=self.colors[0], alpha=0.7, edgecolors='w', s=80)
        
        # Sort points by priority for the trendline
        sorted_pairs = sorted(zip(p_scores, bitrates))
        sx = [p[0] for p in sorted_pairs]
        sy = [p[1] for p in sorted_pairs]
        
        # Plot a line connecting the points to show the monotonically non-decreasing trend
        plt.plot(sx, sy, color=self.colors[1], alpha=0.5, linestyle='--')
        
        plt.title('Priority Preservation')
        plt.xlabel('Normalized Priority Score')
        plt.ylabel('Final Allocated Bitrate (Mbps)')
        self._save_plot('priority_preservation.png')

    def generate_all(self, data: Dict[str, Any]) -> None:
        """
        Main entry point to generate all graphs.
        Requires a dictionary containing all necessary data.
        """
        print("[Graphs] Stage: Generating Output Graphs...")
        
        try:
            self.plot_priority_distribution(data['priorities'])
            self.plot_allocated_bitrate(data['allocated_bitrates'])
            self.plot_selected_representation(data['final_representations'])
            self.plot_residual_bandwidth(data['initial_residual'], data['final_residual'])
            self.plot_bandwidth_utilization(data['effective_bandwidth'], data['final_residual'])
            self.plot_before_vs_after_redistribution(data['initial_selected'], data['final_representations'])
            self.plot_upgrade_count(data['num_upgrades'])
            self.plot_average_bitrate(data['avg_allocated'], data['avg_selected'])
            self.plot_priority_preservation(data['priorities'], data['final_representations'])
            
            if 'dts' in data and data['dts']:
                self.plot_vastile_layout(data['dts'])
                self.plot_tile_area_distribution(data['dts'])
                
        except KeyError as e:
            raise KeyError(f"Missing required data for graph generation: {e}")
        except Exception as e:
            raise RuntimeError(f"Error during graph generation: {e}")
            
        print("[Graphs] Stage: Graph Generation Completed.")


# ==========================================================
# Demo Execution
# ==========================================================

if __name__ == "__main__":
    pass

