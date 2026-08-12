"""
vastile_tiler.py
----------------

Implements the true VAD360/VASTile Variable-Sized Tile methodology:
- BT grid representation
- Visual Attention Maps
- Hierarchical Thresholding (Algorithm 1)
- Blob Detection (Algorithm 2)
- Rectilinear Polygon Construction
- Minimal Non-overlapping Cover (MNC)
- Gamma-constrained Post-processing
- Derived Tile (DT) generation

Author: Simulation Extension
"""

import math
import numpy as np
import pandas as pd
from typing import List, Tuple
from dataclasses import dataclass
from scipy.ndimage import label
import config
from heatmap import HeatmapGenerator

@dataclass
class DerivedTile:
    tile_id: str
    region: str
    bt_x: int
    bt_y: int
    bt_width: int
    bt_height: int
    area: int
    heat: float = 0.0
    priority: float = 0.0

class VASTileGenerator:
    def __init__(self, trace_files: List[str]):
        self.trace_files = trace_files
        self.rows = config.BASIC_TILE_ROWS
        self.cols = config.BASIC_TILE_COLS
        self.gamma = config.GAMMA

        self.vms = []
        self.avg_vm = None
        self.norm_vm = None
        
        self.dt_list: List[DerivedTile] = []
        
    def _sample_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Frame sampling using gap from config"""
        gap = config.FRAME_SAMPLE_GAP_SEC
        df_sorted = df.sort_values(by=1)
        sampled_rows = []
        last_time = -1.0
        for _, row in df_sorted.iterrows():
            if row[1] - last_time >= gap:
                sampled_rows.append(row)
                last_time = row[1]
        return pd.DataFrame(sampled_rows)
        
    def generate_vms(self):
        """Generate Individual VMs, Average VM, and Normalized VM"""
        print("[VASTile] Generating Viewport Maps...")
        for file in self.trace_files:
            try:
                df = pd.read_csv(file, header=None)
                df = self._sample_dataframe(df)
                hg = HeatmapGenerator(csv_path=file)
                vm = hg.generate_matrix(df)
                
                bt_matrix = self._downsample_to_bt(vm)
                self.vms.append(bt_matrix)
            except Exception as e:
                print(f"Failed processing {file}: {e}")
                
        if not self.vms:
            raise RuntimeError("No VMs generated.")
            
        self.avg_vm = np.mean(self.vms, axis=0)
        self.norm_vm = self._histogram_equalization(self.avg_vm)

    def _downsample_to_bt(self, vm: np.ndarray) -> np.ndarray:
        """Downsample the fine heatmap matrix to the BT grid."""
        h, w = vm.shape
        bt_h = max(1, h // self.rows)
        bt_w = max(1, w // self.cols)
        
        bt_matrix = np.zeros((self.rows, self.cols))
        for r in range(self.rows):
            for c in range(self.cols):
                sub = vm[r*bt_h:(r+1)*bt_h, c*bt_w:(c+1)*bt_w]
                bt_matrix[r, c] = np.sum(sub)
        return bt_matrix
        
    def _histogram_equalization(self, img_array: np.ndarray) -> np.ndarray:
        flat = img_array.flatten()
        sorted_flat = np.sort(flat)
        cdf = np.arange(len(sorted_flat)) / float(len(sorted_flat) - 1)
        return np.interp(flat, sorted_flat, cdf).reshape(img_array.shape)

    def algorithm_1_tha(self) -> float:
        print("[VASTile] Selecting Th_a...")
        best_th = 0.4
        for th in config.TH_A_CANDIDATES:
            mask = (self.norm_vm >= th).astype(int)
            overlaps = []
            for vm in self.vms:
                user_mask = (vm > 0).astype(int)
                intersection = np.sum(mask * user_mask)
                total_user = np.sum(user_mask)
                if total_user > 0:
                    overlaps.append(intersection / total_user)
                else:
                    overlaps.append(0)
            avg_overlap = np.mean(overlaps)
            if avg_overlap >= config.TARGET_FOV_COVERAGE:
                best_th = th
            else:
                break
        return best_th

    def algorithm_1_thbuf(self, buffer_maps: List[np.ndarray]) -> float:
        print("[VASTile] Selecting Th_buf...")
        best_th = 0.1
        for th in config.TH_BUF_CANDIDATES:
            mask = (self.norm_vm >= th).astype(int)
            overlaps = []
            for vm in buffer_maps:
                user_mask = (vm > 0).astype(int)
                intersection = np.sum(mask * user_mask)
                total_user = np.sum(user_mask)
                if total_user > 0:
                    overlaps.append(intersection / total_user)
                else:
                    overlaps.append(0)
            avg_overlap = np.mean(overlaps)
            if avg_overlap >= config.TARGET_FOV_COVERAGE:
                best_th = th
            else:
                break
        return best_th
        
    def algorithm_2_blob(self, mask: np.ndarray) -> np.ndarray:
        labeled, num_features = label(mask)
        if num_features == 0:
            return mask
            
        blobs = []
        for i in range(1, num_features + 1):
            area = np.sum(labeled == i)
            blobs.append((area, i))
            
        blobs.sort(reverse=True)
        total_area = np.sum(mask)
        if total_area == 0:
            return mask
            
        cum_area = 0
        final_mask = np.zeros_like(mask)
        
        for area, idx in blobs:
            cum_area += area
            final_mask[labeled == idx] = 1
            if cum_area / total_area >= config.BLOB_AREA_PERCENTILE:
                break
        return final_mask
        
    def mnc_partition(self, region_mask: np.ndarray, region_name: str) -> List[DerivedTile]:
        """
        Minimal Non-overlapping Cover (MNC).
        Splits rectilinear polygons into minimum non-overlapping rectangles via chord cuts.
        """
        labeled, num_features = label(region_mask)
        dt_list = []
        dt_idx = 1
        
        for i in range(1, num_features + 1):
            comp_mask = (labeled == i).astype(int)
            rects = self._recursive_split(comp_mask)
            for r in rects:
                r_y, r_x, r_h, r_w = r
                dt = DerivedTile(
                    tile_id=f"{region_name}_{dt_idx}",
                    region=region_name,
                    bt_x=r_x,
                    bt_y=r_y,
                    bt_width=r_w,
                    bt_height=r_h,
                    area=r_w * r_h
                )
                dt_list.append(dt)
                dt_idx += 1
        return dt_list

    def _recursive_split(self, mask: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Splits a binary mask into rectangles using orthogonal chords to resolve concavities and holes.
        """
        ys, xs = np.nonzero(mask)
        if len(ys) == 0:
            return []
            
        min_y, max_y = np.min(ys), np.max(ys)
        min_x, max_x = np.min(xs), np.max(xs)
        
        sub_mask = mask[min_y:max_y+1, min_x:max_x+1]
        if np.all(sub_mask == 1):
            return [(min_y, min_x, max_y - min_y + 1, max_x - min_x + 1)]
            
        # Try horizontal cuts
        for y in range(min_y + 1, max_y + 1):
            if np.any(mask[y, min_x:max_x+1] == 0) or np.any(mask[y-1, min_x:max_x+1] == 0):
                mask1 = np.copy(mask)
                mask2 = np.copy(mask)
                mask1[y:, :] = 0
                mask2[:y, :] = 0
                if np.sum(mask1) > 0 and np.sum(mask2) > 0:
                    return self._recursive_split(mask1) + self._recursive_split(mask2)
                
        # Try vertical cuts
        for x in range(min_x + 1, max_x + 1):
            if np.any(mask[min_y:max_y+1, x] == 0) or np.any(mask[min_y:max_y+1, x-1] == 0):
                mask1 = np.copy(mask)
                mask2 = np.copy(mask)
                mask1[:, x:] = 0
                mask2[:, :x] = 0
                if np.sum(mask1) > 0 and np.sum(mask2) > 0:
                    return self._recursive_split(mask1) + self._recursive_split(mask2)
                    
        # Fallback to 1x1 if unable to split orthogonally (should not happen for rectilinear)
        rects = []
        for i in range(len(ys)):
            rects.append((ys[i], xs[i], 1, 1))
        return rects
        
    def ht_max(self, y: int) -> int:
        """
        Maximum allowable horizontal tile size based on ERP distortion.
        TODO: Insert exact VAD360 HT_max(y) formula here. Currently flagged as unavailable.
        Using approximation of latitude stretching.
        """
        lat = (y - (self.rows / 2 - 0.5)) / (self.rows / 2) * (math.pi / 2)
        stretch = 1.0 / max(math.cos(lat), 0.1)
        base_w = 4 # BT units
        return max(1, min(self.cols, int(base_w * stretch * self.gamma)))
        
    def vt_max(self, y: int) -> int:
        """
        Maximum allowable vertical tile size based on ERP distortion.
        TODO: Insert exact VAD360 VT_max(y) formula here. Currently flagged as unavailable.
        """
        base_h = 4
        return max(1, min(self.rows, int(base_h * self.gamma)))
        
    def apply_gamma_constraint(self, dts: List[DerivedTile]) -> List[DerivedTile]:
        """Ensures tiles do not exceed HT_max and VT_max"""
        final_dts = []
        for dt in dts:
            max_w = self.ht_max(dt.bt_y)
            max_h = self.vt_max(dt.bt_y)
            
            if dt.bt_width > max_w or dt.bt_height > max_h:
                splits_y = math.ceil(dt.bt_height / max_h)
                splits_x = math.ceil(dt.bt_width / max_w)
                
                h_step = math.ceil(dt.bt_height / splits_y)
                w_step = math.ceil(dt.bt_width / splits_x)
                
                idx = 1
                for r in range(splits_y):
                    for c in range(splits_x):
                        cy = dt.bt_y + r * h_step
                        cx = dt.bt_x + c * w_step
                        ch = min(h_step, dt.bt_y + dt.bt_height - cy)
                        cw = min(w_step, dt.bt_x + dt.bt_width - cx)
                        
                        if ch > 0 and cw > 0:
                            sub_dt = DerivedTile(
                                tile_id=f"{dt.tile_id}_{idx}",
                                region=dt.region,
                                bt_x=cx,
                                bt_y=cy,
                                bt_width=cw,
                                bt_height=ch,
                                area=cw*ch
                            )
                            final_dts.append(sub_dt)
                            idx += 1
            else:
                final_dts.append(dt)
        return final_dts

    def run(self) -> List[DerivedTile]:
        print("[VASTile] Running VAD360 Pipeline...")
        self.generate_vms()
        
        tha = self.algorithm_1_tha()
        fov_mask = (self.norm_vm >= tha).astype(int)
        fov_mask = self.algorithm_2_blob(fov_mask)
        
        fovf_mask = (self.norm_vm >= config.TH_F).astype(int)
        fovf_mask = (fovf_mask & fov_mask)
        fovb_mask = fov_mask ^ fovf_mask 
        
        fov_dt_mask = fov_mask
        
        # Buffer region construction
        # Mask out area not covered by FoV DTs
        buffer_vms = [vm * (1 - fov_dt_mask) for vm in self.vms]
        th_buf = self.algorithm_1_thbuf(buffer_vms)
        buf_mask = (self.norm_vm >= th_buf).astype(int) & (1 - fov_dt_mask)
        buf_mask = self.algorithm_2_blob(buf_mask)
        
        buf_dt_mask = buf_mask
        
        # OoV region construction
        oov_mask = 1 - (fov_dt_mask | buf_dt_mask)
        
        all_dts = []
        all_dts.extend(self.mnc_partition(fovf_mask, "FoVf"))
        all_dts.extend(self.mnc_partition(fovb_mask, "FoVb"))
        all_dts.extend(self.mnc_partition(buf_mask, "Buf"))
        all_dts.extend(self.mnc_partition(oov_mask, "OoV"))
        
        final_dts = self.apply_gamma_constraint(all_dts)
        self.dt_list = final_dts
        print(f"[VASTile] Derived Tiles generated: {len(self.dt_list)}")
        return self.dt_list
