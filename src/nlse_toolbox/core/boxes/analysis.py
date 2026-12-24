from copy import deepcopy
from pathlib import Path

import numpy as np

from .load_config.load_config import _load_stored_config


class AnalysisBox:
    """Construct analysis objects from saved configuration dictionaries.

    Pass classes for mesh, beams, media, model, storage and detector.
    Alternatively, storage may be an existing instance. data_directory is
    the simulation root, not its configs/ subdirectory. Mesh units remain
    physical; model.init computes model coefficients and scale factors only.
    """

    def __init__(
        self, mesh, beams, media, model, storage, load_config=True,
        detector=None, data_directory=None,
    ):
        self._mesh_cls = mesh
        self._beam_classes = dict(beams)
        self._media_cls = media
        self._model_cls = model
        self._storage_cls = storage if isinstance(storage, type) else type(storage)
        self._detector_cls = detector
        self.mesh = None
        self.beams = {}
        self.media = None
        self.model = None
        self.detector = None
        self.storage = None if isinstance(storage, type) else storage
        self.configs = None
        self.data_directory = None
        self.initialized = False
        self.stored_steps = None
        self.z_stored = None
        self.mesh_units = "physical"
        if load_config:
            if data_directory is None and self.storage is not None:
                data_directory = self.storage.home
            if data_directory is None:
                raise ValueError(
                    "Provide data_directory when load_config=True and storage "
                    "is a class, or use load_config=False then init(directory)."
                )
            self.load_config(data_directory)

    def load_config(self, directory):
        root = Path(directory).expanduser().resolve()
        configs = _load_stored_config(root)
        required = ("simulation_config", "beams_config", "crystal_config", "storage_config")
        missing = [name for name in required if name not in configs]
        if missing:
            raise KeyError(f"Missing configuration files: {', '.join(missing)}")
        for name in required:
            if not isinstance(configs[name], dict):
                raise TypeError(f"{name} must contain a dictionary")
        if set(configs["beams_config"]) != set(self._beam_classes):
            raise ValueError("Beam names in beams_config must match the supplied beam classes")
        self.configs = configs
        self.data_directory = root
        self.initialized = False
        self.stored_steps = None
        self.z_stored = None
        return self.configs

    def init(self, data_directory=None, init_beams=True, ref_beam="beam_1"):
        if data_directory is not None:
            self.load_config(data_directory)
        if self.configs is None:
            raise RuntimeError("Call load_config(directory) or init(directory) first")
        self.initialized = False
        self.stored_steps = None
        self.z_stored = None
        storage_config = deepcopy(self.configs["storage_config"])
        storage_config["home"] = str(self.data_directory)
        self.storage = self._storage_cls(storage_config)
        self.mesh = self._mesh_cls(deepcopy(self.configs["simulation_config"]))
        self.media = self._media_cls(deepcopy(self.configs["crystal_config"]))
        self.model = self._model_cls(**deepcopy(self.configs.get("model_config", {})))
        self.beams = {
            name: cls(**deepcopy(self.configs["beams_config"][name]))
            for name, cls in self._beam_classes.items()
        }
        self.model.init(self, ref_beam=ref_beam)
        self.detector = (
            self._detector_cls() if self._detector_cls is not None else None
        )
        if init_beams:
            self.init_beams()
        self.initialized = True
        return self

    def init_beams(self):
        """Generate configured fields; stored fields overwrite these on loading.

        This does not recreate unsaved random phase masks or other random state.
        Use init_beams=False in init() to skip generation for stored-field analysis.
        """
        for beam in self.beams.values():
            beam.init(self, prop_grad=False)
        return self.beams

    def load_simulation(self):
        if not self.initialized:
            raise RuntimeError("Call init(directory) before load_simulation()")
        self.storage._load_simulation(box=self)
        return self.beams

    def get_intensity(self, beam_name=None):
        """Intensity of current fields, without solver or additional noise."""
        if not self.initialized:
            raise RuntimeError("Call init(directory) first")
        names = self.beams if beam_name is None else [beam_name]
        result = {}
        for name in names:
            beam = self.beams[name]
            if not hasattr(beam, "field") or beam.field is None:
                raise RuntimeError(f"No field for {name}; call load_simulation() first")
            result[name] = np.abs(beam.field) ** 2
        return result if beam_name is None else result[beam_name]
