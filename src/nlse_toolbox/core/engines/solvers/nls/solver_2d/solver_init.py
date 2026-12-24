from .....arrayfire_utils.device import set_device

from .solver_grid import SolverMeshGrid


class SolverInit:
    def __init__(
        self,
        solver_config,
        *args,
        **kwargs,
    ):
        if ("device" in solver_config.keys()):
            self.device = solver_config["device"]
        if ("backend" in solver_config.keys()):
            self.backend = solver_config["backend"]
        
        if ("input_noise" in solver_config.keys()):
            self.input_noise = solver_config["input_noise"]
        else:
            self.input_noise = 0.
            
        if ("detection_noise" in solver_config.keys()):
            self.detection_noise = solver_config["detection_noise"]
        else:
            self.detection_noise = 0.
            
        if ("metadata" in solver_config.keys()):
            self.metadata = solver_config["metadata"]
        
        if ("verbose") in solver_config.keys():
            self.verbose = solver_config["verbose"]
        else:
            self.verbose = 1
            
        if ("prop_grad") in solver_config.keys():
            self.prop_grad = solver_config["prop_grad"]
        else:
            self.prop_grad = False
            
        if ("medium_noise") in solver_config.keys():
            self.medium_noise = solver_config["medium_noise"]
        
        self.solving = False
        
        super().__init__(*args, **kwargs,)
    
    def init(self, box):
        set_device(self.device)
        
        self.mesh = SolverMeshGrid(box)
        self.mesh.init()