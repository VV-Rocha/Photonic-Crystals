import numpy as np
from pathlib import Path
import h5py

from ..iterators.solver import AfTimeSpaceAnalogIterator
from .step_methods.step_methods import StepMethods
from .solver_init import SolverInit
from .solver_noise import NoiseMethods

        
class MetadataSplitStepSolver:    
    def compute_metadata(
        self,
        i,
        box,
    ):
        metadata = {}
        sampled_metadata = {}
        store_bool = False
        for beam in self.metadata.keys():
            metadata[beam] = {}
            sampled_metadata[beam] = {}
            for function in self.metadata[beam].keys():
                if (self.metadata[beam][function]["store"]=="last") and (i==box.mesh.Nz):
                    _metadata = self.metadata[beam][function]["function"](
                        beam = beam,
                        box = box,
                    )
                    if _metadata is not None:
                        metadata[beam][function] = _metadata
                        store_bool = True
                elif (self.metadata[beam][function]["store"] == "stride") and (i%self.metadata[beam][function]["stride"]==0):
                    _metadata = self.metadata[beam][function]["function"](
                                            beam = beam,
                                            box = box,
                                        )
                    if _metadata is not None:
                        metadata[beam][function] = _metadata
                        store_bool = True
                elif (self.metadata[beam][function]["store"] == "sampled") and (i%self.metadata[beam][function]["stride"]==0):
                    _metadata = self.metadata[beam][function]["function"](
                        beam = beam,
                        box = box,
                    )
                    if _metadata is not None:
                        sampled_metadata[beam][function] = _metadata
        if ((store_bool) and (self.metadata[beam][function]["store"] in ["stride", "last"])):
            box.storage.store_metadata(
                metadata,
                index = i,
            )
        return sampled_metadata
    
    def check_file(
        self,
        home,
        filename,
    ):
        home_path = Path(home)
        if (not home_path.exists()):
            home_path.mkdir(parents=True)
        
        file_path = Path(home + filename)
        
        file_exists = file_path.exists()
        
        return not file_exists
    
    def create_metadata_datasets(
        self,
        data,
        quantity,
        group,
        file,
    ):
        _group = file.require_group(group + "/" +  quantity)
        
        _group.create_dataset("data", data=data)
        _group.create_dataset("count", data=1)
        
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(1)
        im = axs.imshow(data)
        fig.colorbar(im, ax=axs)
        fig.savefig("./tmp_FI.png", dpi=300)
        plt.close()

    def update_metadata_datasets(
        self,
        data,
        quantity,
        group,
        file,
    ):
        _group = file[group + "/" + quantity]
        
        _data = _group["data"][:]
        _data += data
        _group["data"][()] = _data
        
        count = _group["count"][()]
        count += 1
        _group["count"][()] = count
        
    
    def update_sampled_metadata(
        self,
        idx_z,
        metadata,
        box,
    ):        
        create_file = self.check_file(
            home = box.storage.home + "metadata/",
            filename = f"sampled_metadata_{idx_z}.h5",
        )  # verifies if file exists, if not tag to create
        path = box.storage.home + "metadata/" + f"sampled_metadata_{idx_z}.h5"

        for beam_key in self.metadata.keys():
            for quantity in self.metadata[beam_key].keys():
                if (self.metadata[beam_key][quantity]["store"] == "sampled") and (idx_z%self.metadata[beam_key][quantity]["stride"]==0):
                    with h5py.File(path, "w" if create_file else "r+") as file:
                        if create_file:
                            self.create_metadata_datasets(
                                data = metadata[beam_key][quantity],
                                quantity = quantity,
                                group = beam_key,
                                file = file,
                            )
                        else:
                            self.update_metadata_datasets(
                                data = metadata[beam_key][quantity],
                                quantity = quantity,
                                group = beam_key,
                                file = file,
                            )
                    file.close()


class SplitStepSolver(
    SolverInit,
    StepMethods,
    AfTimeSpaceAnalogIterator,
    NoiseMethods,
    MetadataSplitStepSolver,
):
    pass