from pathlib import Path

import h5py
import numpy as np


def _decode_h5_value(value):
    if isinstance(value, (bytes, np.bytes_)):
        return value.decode("utf-8")

    if isinstance(value, np.generic):
        return value.item()

    return value


def _read_dataset(dataset):
    if h5py.check_string_dtype(dataset.dtype) is not None:
        return _decode_h5_value(dataset.asstr()[()])
    return _decode_h5_value(dataset[()])


def _read_group(group, reconstruct_list=True):
    result = {}
    for key, value in group.attrs.items():
        value = _decode_h5_value(value)
        result[key] = None if isinstance(value, str) and value == "None" else value
    for key, item in group.items():
        result[key] = (
            _read_dataset(item)
            if isinstance(item, h5py.Dataset)
            else _read_group(item)
        )
    if reconstruct_list and result:
        if set(result) == {f"item_{i}" for i in range(len(result))}:
            return [result[f"item_{i}"] for i in range(len(result))]
    return result


def _load_h5_file(filepath):
    with h5py.File(filepath, "r") as h5file:
        return _read_group(h5file, reconstruct_list=False)


def _load_config_dict(configs_directory):
    directory = Path(configs_directory).expanduser()
    if not directory.exists():
        raise FileNotFoundError(f"Config directory does not exist: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Expected a directory: {directory}")
    files = sorted(directory.glob("*.h5"))
    if not files:
        raise FileNotFoundError(f"No .h5 config files found in: {directory}")
    return {path.stem: _load_h5_file(path) for path in files}


def _load_stored_config(directory):
    """directory is the simulation root containing configs/ and Field/."""
    return _load_config_dict(Path(directory).expanduser() / "configs")
