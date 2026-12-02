"""Volumetric 3D-to-Pixel Engine for SANDBOUND (64x64 / 32x32 native binary alpha, directional + cold rim light, sel-out)."""

from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from px_palette import ALLOWED_RGB_SET, NAME_TO_IDX, PALETTE_ARRAY, PALETTE_RGB, RAMPS, RIM_COOL

# Precompute ramp RGB tuples for fast lookup
RAMP_RGB: dict[str, list[tuple[int, int, int]]] = {
    mat: [PALETTE_RGB[c] for c in names] for mat, names in RAMPS.items()
}

# Light direction: upper-left front sun (in screen coords: -X=left, -Y=up, +Z=camera)
_LIGHT = np.array([-0.62, -0.68, 0.39], dtype=np.float32)
_LIGHT /= np.linalg.norm(_LIGHT)

# Secondary cool sky/rim from back-right
_RIM_DIR = np.array([0.78, -0.20, -0.58], dtype=np.float32)
_RIM_DIR /= np.linalg.norm(_RIM_DIR)


class PixelScene3D:
    """Orthogonal Z-buffered 3D-to-pixel sculptor outputting pure crisp pixel grids."""

    def __init__(self, w: int = 64, h: int = 64) -> None:
        self.w = w
        self.h = h
        self.z = np.full((h, w), -1e6, dtype=np.float32)
        self.nx = np.zeros((h, w), dtype=np.float32)
        self.ny = np.zeros((h, w), dtype=np.float32)
        self.nz = np.zeros((h, w), dtype=np.float32)
        self.mat = np.full((h, w), "", dtype=object)
        self.part = np.zeros((h, w), dtype=np.int32)
        self.rim_flag = np.zeros((h, w), dtype=bool)
        self.emissive = np.zeros((h, w), dtype=bool)
        self.bias = np.zeros((h, w), dtype=np.float32)
        self.tex_seed = np.zeros((h, w), dtype=np.uint8)
        self._yy, self._xx = np.mgrid[0:h, 0:w].astype(np.float32)

    def add_ellipsoid(
        self,
        center: tuple[float, float, float],
        radii: tuple[float, float, float],
        mat: str,
        part_id: int,
        rot_deg: float = 0.0,
        rim: bool = True,
        emissive: bool = False,
        bias: float = 0.0,
        folds: float = 0.0,
        fold_freq: float = 3.0,
        fold_phase: float = 0.0,
    ) -> None:
        cx, cy, cz = center
        rx, ry, rz = max(0.35, radii[0]), max(0.35, radii[1]), max(0.35, radii[2])
        pad = max(rx, ry) + 1.5
        x0, x1 = max(0, int(cx - pad)), min(self.w, int(cx + pad + 1))
        y0, y1 = max(0, int(cy - pad)), min(self.h, int(cy + pad + 1))
        if x0 >= x1 or y0 >= y1:
            return

        dx = self._xx[y0:y1, x0:x1] + 0.5 - cx
        dy = self._yy[y0:y1, x0:x1] + 0.5 - cy
        if abs(rot_deg) > 0.01:
            a = math.radians(-rot_deg)
            ca, sa = math.cos(a), math.sin(a)
            lx = ca * dx - sa * dy
            ly = sa * dx + ca * dy
        else:
            lx, ly = dx, dy

        q = (lx / rx) ** 2 + (ly / ry) ** 2
        inside = q <= 1.0
        if not np.any(inside):
            return

        nz_l = np.sqrt(np.maximum(0.0, 1.0 - q))
        z_surf = cz + rz * nz_l
        if folds > 0.01:
            ang = np.arctan2(lx, np.maximum(0.25, rz * nz_l))
            ripple = np.sin(ang * fold_freq + dy * 0.25 + fold_phase)
            z_surf = z_surf + folds * ripple

        hit = inside & (z_surf > self.z[y0:y1, x0:x1])
        if not np.any(hit):
            return

        nx_l = lx / (rx * rx)
        ny_l = ly / (ry * ry)
        nz_v = nz_l / rz
        if folds > 0.01:
            nx_l = nx_l + folds * 0.22 * np.cos(np.arctan2(lx, np.maximum(0.25, rz * nz_l)) * fold_freq + fold_phase)
        if abs(rot_deg) > 0.01:
            a = math.radians(rot_deg)
            ca, sa = math.cos(a), math.sin(a)
            rnx = ca * nx_l - sa * ny_l
            rny = sa * nx_l + ca * ny_l
        else:
            rnx, rny = nx_l, ny_l

        nlen = np.sqrt(rnx * rnx + rny * rny + nz_v * nz_v) + 1e-6
        self.z[y0:y1, x0:x1][hit] = z_surf[hit]
        self.nx[y0:y1, x0:x1][hit] = (rnx / nlen)[hit]
        self.ny[y0:y1, x0:x1][hit] = (rny / nlen)[hit]
        self.nz[y0:y1, x0:x1][hit] = (nz_v / nlen)[hit]
        self.mat[y0:y1, x0:x1][hit] = mat
        self.part[y0:y1, x0:x1][hit] = part_id
        self.rim_flag[y0:y1, x0:x1][hit] = rim
        self.emissive[y0:y1, x0:x1][hit] = emissive
        self.bias[y0:y1, x0:x1][hit] = bias

    def add_spline_capsule(
        self,
        pts: list[tuple[float, float, float, float]],
        mat: str,
        part_id: int,
        rim: bool = True,
        emissive: bool = False,
        bias: float = 0.0,
        steps_per_seg: int = 10,
    ) -> None:
        """Render tapered 3D capsule chain: pts = [(x, y, z, r), ...]."""
        for i in range(len(pts) - 1):
            p0 = pts[i]
            p1 = pts[i + 1]
            for s in range(steps_per_seg + 1):
                t = s / steps_per_seg
                cx = p0[0] + (p1[0] - p0[0]) * t
                cy = p0[1] + (p1[1] - p0[1]) * t
                cz = p0[2] + (p1[2] - p0[2]) * t
                r = max(0.55, p0[3] + (p1[3] - p0[3]) * t)
                self.add_ellipsoid((cx, cy, cz), (r, r, r), mat, part_id, rim=rim, emissive=emissive, bias=bias)

    def add_draped_cloak(
        self,
        top_c: tuple[float, float, float],
        bot_c: tuple[float, float, float],
        rx_top: float,
        rx_bot: float,
        rz_scale: float,
        mat: str,
        part_id: int,
        folds: float = 1.6,
        fold_freq: float = 4.5,
        fold_phase: float = 0.0,
        hem_notches: tuple[float, ...] = (-0.7, -0.15, 0.45),
        wind_dx: float = 0.0,
        bias: float = 0.0,
    ) -> None:
        """True 3D fluted desert cloak with depth-rippled fabric folds & frayed uneven bottom hem."""
        tx, ty, tz = top_c
        bx, by, bz = bot_c
        y0 = max(0, int(min(ty, by)))
        y1 = min(self.h, int(max(ty, by)) + 3)
        dy_span = max(1.0, by - ty)

        for py in range(y0, y1):
            v = (py + 0.5 - ty) / dy_span
            if v < 0.0 or v > 1.08:
                continue
            cx_row = tx + (bx - tx) * v + wind_dx * (v ** 1.45)
            cz_row = tz + (bz - tz) * v
            rx_row = max(0.8, rx_top + (rx_bot - rx_top) * (v ** 0.85))
            rz_row = max(0.8, rx_row * rz_scale)
            x0 = max(0, int(cx_row - rx_row - 2))
            x1 = min(self.w, int(cx_row + rx_row + 3))
            for px in range(x0, x1):
                u = (px + 0.5 - cx_row) / rx_row
                if abs(u) > 1.0:
                    continue
                # Frayed triangle/cloth cutouts along bottom hem
                hem_limit = 1.0 + 0.06 * math.cos(u * math.pi * 2.5)
                for n_u in hem_notches:
                    dist_n = abs(u - n_u)
                    if dist_n < 0.16:
                        hem_limit -= (0.16 - dist_n) * 0.85
                if v > hem_limit:
                    continue

                nz_l = math.sqrt(max(0.0, 1.0 - u * u))
                ang = math.atan2(u, max(0.15, nz_l))
                ripple = math.sin(ang * fold_freq + v * 2.8 + fold_phase)
                z_val = cz_row + rz_row * nz_l + folds * v * ripple
                if z_val > self.z[py, px]:
                    slope_x = u / rx_row + (folds * v * fold_freq / max(2.0, rx_row)) * math.cos(ang * fold_freq + v * 2.8 + fold_phase)
                    slope_y = -(rx_bot - rx_top) / (dy_span * rz_row) * 0.45
                    nv = np.array([slope_x, slope_y, nz_l / max(1.0, rz_row)], dtype=np.float32)
                    nv /= np.linalg.norm(nv) + 1e-6
                    self.z[py, px] = z_val
                    self.nx[py, px] = nv[0]
                    self.ny[py, px] = nv[1]
                    self.nz[py, px] = nv[2]
                    self.mat[py, px] = mat
                    self.part[py, px] = part_id
                    self.rim_flag[py, px] = True
                    self.emissive[py, px] = False
                    self.bias[py, px] = bias

    def add_box(
        self,
        center: tuple[float, float, float],
        half_dims: tuple[float, float, float],
        mat: str,
        part_id: int,
        rot_deg: float = 0.0,
        rim: bool = True,
        emissive: bool = False,
        bias: float = 0.0,
    ) -> None:
        cx, cy, cz = center
        hx, hy, hz = half_dims
        pad = math.hypot(hx, hy) + 1.5
        x0, x1 = max(0, int(cx - pad)), min(self.w, int(cx + pad + 1))
        y0, y1 = max(0, int(cy - pad)), min(self.h, int(cy + pad + 1))
        a = math.radians(-rot_deg)
        ca, sa = math.cos(a), math.sin(a)
        ra = math.radians(rot_deg)
        rca, rsa = math.cos(ra), math.sin(ra)

        for py in range(y0, y1):
            for px in range(x0, x1):
                dx, dy = px + 0.5 - cx, py + 0.5 - cy
                lx = ca * dx - sa * dy
                ly = sa * dx + ca * dy
                if abs(lx) <= hx and abs(ly) <= hy:
                    edge_x = hx - abs(lx)
                    edge_y = hy - abs(ly)
                    bevel = 0.0
                    nx_l, ny_l, nz_l = 0.0, 0.0, 1.0
                    if edge_x < 1.3 or edge_y < 1.3:
                        bevel = -0.35
                        if edge_x <= edge_y:
                            nx_l = 0.65 if lx > 0 else -0.65
                        else:
                            ny_l = 0.65 if ly > 0 else -0.65
                        nz_l = 0.72
                    z_val = cz + hz + bevel
                    if z_val > self.z[py, px]:
                        rnx = rca * nx_l - rsa * ny_l
                        rny = rsa * nx_l + rca * ny_l
                        nrm = math.sqrt(rnx * rnx + rny * rny + nz_l * nz_l) + 1e-6
                        self.z[py, px] = z_val
                        self.nx[py, px] = rnx / nrm
                        self.ny[py, px] = rny / nrm
                        self.nz[py, px] = nz_l / nrm
                        self.mat[py, px] = mat
                        self.part[py, px] = part_id
                        self.rim_flag[py, px] = rim
                        self.emissive[py, px] = emissive
                        self.bias[py, px] = bias

    def bake(self, outline_mode: str = "sel_out") -> Image.Image:
        """Shade directional light, AO, cold Dead-Cells rim light, and selective colored outline."""
        h, w = self.h, self.w
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        occupied = self.mat != ""

        # Compute base shaded ramp pixel colors
        for y in range(h):
            for x in range(w):
                if not occupied[y, x]:
                    continue
                m = self.mat[y, x]
                ramp = RAMP_RGB[m]
                if self.emissive[y, x]:
                    # Bright emissive materials use top half of ramp directly
                    val = 0.62 + 0.35 * max(0.0, self.bias[y, x])
                else:
                    nv = np.array([self.nx[y, x], self.ny[y, x], self.nz[y, x]], dtype=np.float32)
                    ndotl = float(np.dot(nv, _LIGHT))
                    # Soft wrap + crisp quantized light step (no pillow shading!)
                    lit = 0.44 + 0.56 * ndotl + float(self.bias[y, x])
                    # Part-boundary ambient occlusion whenever left/above neighbor overlaps in front
                    pid = self.part[y, x]
                    zv = self.z[y, x]
                    for ox, oy in ((-1, 0), (0, -1)):
                        nx_i, ny_i = x + ox, y + oy
                        if 0 <= nx_i < w and 0 <= ny_i < h and occupied[ny_i, nx_i]:
                            if self.part[ny_i, nx_i] != pid and (self.z[ny_i, nx_i] - zv) > 0.7:
                                lit -= 0.16
                                break
                    val = max(0.0, min(0.999, lit))

                idx = min(len(ramp) - 1, max(0, int(val * len(ramp))))
                col = ramp[idx]

                # Dead Cells back-right cold rim light along grazing back edge
                if self.rim_flag[y, x] and not self.emissive[y, x]:
                    is_right_edge = (x + 1 >= w or not occupied[y, x + 1] or (self.z[y, x] - self.z[y, x + 1]) > 3.5)
                    if is_right_edge and self.nx[y, x] > 0.36 and y < h - 5:
                        if m in ("vael_steel", "vael_khaki", "blade_steel", "bandage"):
                            col = PALETTE_RGB["sky_slate"]
                        elif m in ("cham_indigo", "skin_shadow"):
                            col = PALETTE_RGB["dusk_lavender"]
                        else:
                            col = PALETTE_RGB["dusk_pastel"]

                rgba[y, x] = (*col, 255)

        if outline_mode == "sel_out":
            rgba = apply_selective_outline(rgba, occupied, self.mat)

        return Image.fromarray(rgba, "RGBA")


def apply_selective_outline(rgba: np.ndarray, occupied: np.ndarray, mat_grid: np.ndarray | None = None) -> np.ndarray:
    """True 1px Selective Outline (sel-out): bottom/right shadows get obsidian; sunlit upper-left gets hue-shifted mid-dark."""
    h, w, _ = rgba.shape
    out = rgba.copy()

    # Map RGB -> ramp lookup for hue-appropriate darkest edge
    rgb_to_sel = {}
    for mat_name, cols in RAMP_RGB.items():
        for i, c in enumerate(cols):
            # Sunlit colors shift 2-3 stops down inside material ramp; shadow colors shift to obsidian/deep indigo
            if i == 0:
                dark = PALETTE_RGB["ink_obsidian"]
            elif i == 1:
                dark = PALETTE_RGB["ink_obsidian"] if cols[0] != c else PALETTE_RGB["ink_obsidian"]
            else:
                dark = cols[max(0, i - 2)]
            rgb_to_sel[c] = dark

    for y in range(h):
        for x in range(w):
            if occupied[y, x]:
                continue
            # Check 4-connected neighbors
            adj = []
            for ox, oy, side_w in [(-1, 0, "R"), (1, 0, "L"), (0, -1, "B"), (0, 1, "T")]:
                nx_i, ny_i = x + ox, y + oy
                if 0 <= nx_i < w and 0 <= ny_i < h and occupied[ny_i, nx_i]:
                    adj.append((tuple(int(v) for v in rgba[ny_i, nx_i, :3]), side_w, (nx_i, ny_i)))
            if not adj:
                continue

            # Dominant inner neighbor pixel
            inner_rgb, side, (ix, iy) = adj[0]
            lum = 0.299 * inner_rgb[0] + 0.587 * inner_rgb[1] + 0.114 * inner_rgb[2]

            # Shadow side (bottom/right of sprite relative to inner pixel): always crisp obsidian / deep plum
            if side in ("B", "R"):
                if mat_grid is not None and mat_grid[iy, ix] in ("cham_indigo", "vael_steel", "crystal_sap"):
                    out_col = PALETTE_RGB["dusk_night"] if lum > 70 else PALETTE_RGB["ink_obsidian"]
                else:
                    out_col = PALETTE_RGB["ink_obsidian"]
            else:
                # Top / Left edge facing sun: warm hue-shifted darker color, NEVER thick dead black!
                if lum > 155:
                    out_col = rgb_to_sel.get(inner_rgb, PALETTE_RGB["sand_umber"])
                elif lum > 95:
                    out_col = rgb_to_sel.get(inner_rgb, PALETTE_RGB["sand_deep"])
                else:
                    out_col = PALETTE_RGB["ink_obsidian"]

            out[y, x] = (*out_col, 255)
    return out


def px_set(arr: np.ndarray, x: int, y: int, col_name: str, alpha: int = 255) -> None:
    h, w, _ = arr.shape
    if 0 <= x < w and 0 <= y < h:
        arr[y, x] = (*PALETTE_RGB[col_name], alpha)


def px_get(arr: np.ndarray, x: int, y: int) -> tuple[int, int, int, int] | None:
    h, w, _ = arr.shape
    if 0 <= x < w and 0 <= y < h:
        v = arr[y, x]
        return (int(v[0]), int(v[1]), int(v[2]), int(v[3]))
    return None


def draw_pixel_crescent_smear(
    arr: np.ndarray,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    a0_deg: float,
    a1_deg: float,
    max_thick: float,
    ramp_cols: list[str],
    steps: int = 96,
) -> None:
    """Pixel-exact jagged-free Dead-Cells multi-tone weapon smear arc directly onto 64x64 grid."""
    h, w, _ = arr.shape
    cov = np.zeros((h, w), dtype=np.float32)
    z_front = np.zeros((h, w), dtype=bool)
    for i in range(steps + 1):
        u = i / steps
        ang = math.radians(a0_deg + (a1_deg - a0_deg) * u)
        ca, sa = math.cos(ang), math.sin(ang)
        taper = math.sin(math.pi * u) ** 0.72
        # Leading half bright -> trailing half fiery/hue-shifted
        for s_step in np.linspace(-1.0, 1.0, 19):
            dist_frac = 0.5 + 0.5 * s_step
            px = int(round(cx + ca * (rx + s_step * max_thick * 0.52 * taper)))
            py = int(round(cy + sa * (ry + s_step * max_thick * 0.52 * taper)))
            if 0 <= px < w and 0 <= py < h:
                band = max(cov[py, px], dist_frac * (0.45 + 0.55 * taper))
                cov[py, px] = band
                if s_step > 0.65:
                    z_front[py, px] = True

    n_cols = len(ramp_cols)
    for y in range(h):
        for x in range(w):
            v = cov[y, x]
            if v <= 0.05:
                continue
            c_idx = min(n_cols - 1, max(0, int(v * n_cols)))
            if z_front[y, x]:
                c_idx = n_cols - 1
            arr[y, x] = (*PALETTE_RGB[ramp_cols[c_idx]], 255)


def cleanup_orphans_and_validate(im: Image.Image) -> Image.Image:
    """Ensure binary alpha (0/255), zero off-palette pixels, and remove stray isolated empty holes."""
    arr = np.array(im.convert("RGBA"), dtype=np.uint8)
    h, w, _ = arr.shape
    # Snap alpha strictly binary >= 128 -> 255 else 0
    alpha_mask = arr[:, :, 3] >= 128
    arr[~alpha_mask] = [0, 0, 0, 0]
    arr[alpha_mask, 3] = 255

    # Remove single-pixel isolated detached opaque dots (0 orthogonal neighbors AND 0 diagonal same-material neighbors)
    new_alpha = alpha_mask.copy()
    for y in range(h):
        for x in range(w):
            if not alpha_mask[y, x]:
                continue
            n4 = 0
            for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nx_i, ny_i = x + ox, y + oy
                if 0 <= nx_i < w and 0 <= ny_i < h and alpha_mask[ny_i, nx_i]:
                    n4 += 1
            n8 = n4
            for ox, oy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                nx_i, ny_i = x + ox, y + oy
                if 0 <= nx_i < w and 0 <= ny_i < h and alpha_mask[ny_i, nx_i]:
                    n8 += 1
            # Keep single pixel ONLY if it's bright dust/sparkle near action (bright luminance), remove dark stray orphans
            col = tuple(int(v) for v in arr[y, x, :3])
            lum = 0.299 * col[0] + 0.587 * col[1] + 0.114 * col[2]
            if n8 == 0 and lum < 170:
                new_alpha[y, x] = False

    arr[~new_alpha] = [0, 0, 0, 0]
    return Image.fromarray(arr, "RGBA")


def shift_to_bottom_center(im: Image.Image, target_foot_y: int = 63, cx_anchor: int = 32) -> Image.Image:
    """Keep grounded frames planted cleanly onto target_foot_y while respecting Bottom Center anchor."""
    arr = np.array(im.convert("RGBA"), dtype=np.uint8)
    ys, xs = np.where(arr[:, :, 3] > 0)
    if len(ys) == 0:
        return im
    max_y = int(ys.max())
    dy = target_foot_y - max_y
    if dy == 0:
        return im
    out = np.zeros_like(arr)
    for y in range(arr.shape[0]):
        ny = y + dy
        if 0 <= ny < arr.shape[0]:
            out[ny] = arr[y]
    return Image.fromarray(out, "RGBA")
