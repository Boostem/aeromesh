"""Solid (watertight) terrain mesh generation from a DEM grid."""

from __future__ import annotations

import numpy as np
import trimesh

from .dem import DemGrid


def build_solid_terrain_mesh(
    dem: DemGrid,
    lon_min: float,
    lat_min: float,
    scale_x: float,
    scale_y: float,
    scale_z: float,
    z_floor: float,
) -> trimesh.Trimesh:
    """Build the terrain as a closed solid: a heightmap top surface, a flat
    bottom cap at ``z_floor``, and vertical side walls stitching the two
    together. A bare heightmap (top surface only) is NOT watertight and
    most slicers, including Bambu Studio, will refuse or mis-slice it.
    """
    grid_lats, grid_lons = dem.grid_lats, dem.grid_lons
    elevation = dem.elevation_matrix
    nrows, ncols = dem.nrows, dem.ncols

    jj, ii = np.meshgrid(np.arange(ncols), np.arange(nrows))
    xs = (grid_lons[jj] - lon_min) * scale_x
    ys = (grid_lats[ii] - lat_min) * scale_y
    top_z = np.clip(elevation, 0, None) * scale_z + z_floor

    top_vertices = np.column_stack([xs.ravel(), ys.ravel(), top_z.ravel()])
    bottom_vertices = np.column_stack([xs.ravel(), ys.ravel(), np.full(xs.size, z_floor)])
    vertices = np.vstack([top_vertices, bottom_vertices])
    n = nrows * ncols

    idx = np.arange(n).reshape(nrows, ncols)
    v0, v1 = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel()
    v2, v3 = idx[1:, :-1].ravel(), idx[1:, 1:].ravel()

    top_faces = np.empty((2 * len(v0), 3), dtype=np.int64)
    top_faces[0::2] = np.column_stack([v0, v1, v2])
    top_faces[1::2] = np.column_stack([v1, v3, v2])

    b0, b1, b2, b3 = v0 + n, v1 + n, v2 + n, v3 + n
    bottom_faces = np.empty((2 * len(v0), 3), dtype=np.int64)
    bottom_faces[0::2] = np.column_stack([b0, b2, b1])
    bottom_faces[1::2] = np.column_stack([b2, b3, b1])

    top_row, right_col = idx[0, :], idx[:, -1]
    bottom_row, left_col = idx[-1, :][::-1], idx[:, 0][::-1]
    perimeter = np.concatenate([top_row, right_col[1:], bottom_row[1:], left_col[1:-1]])

    side_faces = []
    n_perim = len(perimeter)
    for k in range(n_perim):
        a, b = perimeter[k], perimeter[(k + 1) % n_perim]
        side_faces.append([a, b + n, b])
        side_faces.append([a, a + n, b + n])

    faces = np.vstack([top_faces, bottom_faces, np.array(side_faces, dtype=np.int64)])
    return trimesh.Trimesh(vertices=vertices, faces=faces)
