from .store_config.store import store_config
from .detection.noise import Detection


class AnalogousTime2DSimulationBox(Detection):
    def __init__(
        self,
        beams: dict,
        media: object,
        model: object,
        mesh: object,
        solver: object,
        storage: object,
        detector: object = None,
    ):
        self.mesh = mesh
        self.beams = beams
        self.media = media
        self.model = model
        self.solver = solver
        self.detector = detector
        self.storage = storage
    
    def init(
        self,
        config_module,
        init_beams = True,
        *args,
        **kwargs,
    ):
        self._store_config(config_module)
        
        self.mesh.init()
        self.model.init(self, *args, **kwargs)
        if init_beams:
            self.init_beams()
        self.solver.init(self)
    
    def init_beams(self,):
        for beam in self.beams.values():
            beam.init(
                self,
                prop_grad = self.solver.prop_grad,
            )
            self.random_phase(
                beam = beam,
            )
        
    def random_phase(
        self,
        beam,
    ):
        if hasattr(beam, "random_phase"):
            if beam.random_phase:
                if ((not beam.fixed_phase_mask) or (not hasattr(beam, "random_phase_mask"))):
                    print("Generating Speckle")
                    beam.gen_random_phase_mask(
                        self,
                        beam.speckle_size,
                        rng = beam.rng_seed,
                    )
                beam.add_random_phase()

    def solve(self,):
        self.storage.store_step(
                box = self,
                index = 0,
            )
        self.solver.solve(self)
        
    def _store_config(self, config_module):
        store_config(self.storage.config, config_module)