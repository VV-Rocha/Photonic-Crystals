import numpy as np
import h5py
from pathlib import Path

from .directories import FieldDirectories


def _saved_indices(box):
    """Returns list of indices of saved field files, based on the storage mode."""
    mode = box.storage.store.lower()
    if mode == "last":
        return [0, -1]
    if mode == "stride":
        stride = box.storage.stride
        if isinstance(stride, (bool, np.bool_)) or not isinstance(stride, (int, np.integer)) or stride <= 0:
            raise ValueError("storage.stride must be a positive integer")
        return list(range(0, box.mesh.Nz + 1, int(stride)))
    raise ValueError(f"Unsupported storage mode: {box.storage.store!r}")


def init_array(box, spatial_shape=None):
    """Allocate a field stack; loading supplies the actual on-disk shape."""
    if spatial_shape is None:
        spatial_shape = (box.mesh.Nx, box.mesh.Ny)
    return np.empty((len(_saved_indices(box)), *spatial_shape), dtype=np.complex128)


class LoadSimulation(FieldDirectories):
    @staticmethod
    def _field_path(folder_dir, i):
        suffix = "last" if i == -1 else str(i)
        return Path(folder_dir) / f"field_{suffix}.h5"

    @staticmethod
    def _read_field(h5file, beam, box):
        """Read a single beam field from an HDF5 file, checking that the shape matches the box."""
        if beam not in h5file:
            raise KeyError(f"Beam {beam!r} missing from {h5file.filename}")
        field = h5file[beam][()]
        allowed = {(box.mesh.Nx, box.mesh.Ny), (box.mesh.Ny, box.mesh.Nx)}
        if field.shape not in allowed:
            raise ValueError(
                f"Unexpected shape {field.shape} for {beam} in {h5file.filename}; "
                f"expected one of {allowed}"
            )
        # Preserve the writer's axis order; do not silently transpose old files.
        return field

    def _load_single_beam(self, i, idx, folder_dir, box, beam="beam_1"):
        """Load a single beam field from an HDF5 file, checking that the shape matches the box."""
        with h5py.File(self._field_path(folder_dir, i), "r") as h5file:
            box.beams[beam].field = self._read_field(h5file, beam, box)
        return box.beams[beam].field

    def _load_file(self, i, idx, folder_dir, box):
        """Load all beam fields from an HDF5 file, checking that the shape matches the box."""
        with h5py.File(self._field_path(folder_dir, i), "r") as h5file:
            for name, beam in box.beams.items():
                field = self._read_field(h5file, name, box)
                if idx == 0:
                    beam.field = init_array(box, spatial_shape=field.shape)
                if field.shape != beam.field.shape[1:]:
                    raise ValueError(f"Field shape changed for {name} at step {i}")
                beam.field[idx] = field
        return box.beams

    def _load_simulation(self, box):
        indices = _saved_indices(box)
        folder = self.get_directory("Field/")
        # Check all paths before replacing any existing beam fields.
        for i in indices:
            path = self._field_path(folder, i)
            if not path.is_file():
                raise FileNotFoundError(f"Missing simulation field file: {path}")
        for idx, i in enumerate(indices):
            self._load_file(i, idx, folder, box)
        box.stored_steps = np.asarray(
            [box.mesh.Nz if i == -1 else i for i in indices], dtype=int
        )
        box.z_stored = np.asarray(box.mesh.z)[box.stored_steps].copy()
        return box.beams