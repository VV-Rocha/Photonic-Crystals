from .af_np_interface import AfNpInterface


class Iterator:
    """ Base iterator class for solvers."""    
    def _solve(
        self,
        box,
    ):
        """ Main solve method to iterate through steps."""
        box.solver.add_input_noise(box)
        box.storage.store_step(
                        box = box,
                        index = 0,
                    )
        
        if hasattr(self, "metadata"):
            metadata = self.compute_metadata(
                i = 0,
                box = box,
            )
            self.update_sampled_metadata(
                idx_z = 0,
                metadata = metadata,
                box=box,
            )
        
        if self.prop_grad:
            J = {}
            for beam_keys, beam_values in box.beams.items():
                J[beam_keys] = beam_values.gradient
        else:
            J = None
        for z in range(self.Nsteps):
            self.step_solver(box, J)  # solves (in place) for the next step

            if ((z+1)%box.storage.stride == 0):
                box.storage.store_step(
                    box = box,
                    index = z+1,
                )
            
            if hasattr(self, "metadata") and ((z+1) % 4==0):
                metadata = self.compute_metadata(
                    i=z+1,
                    box = box,
                )
                self.update_sampled_metadata(
                    z+1,
                    metadata,
                    box=box,
                )
            
            self._print_iteration(
                z,
                box = box,
            )
            
            ## if medium noise add medium noise
            if (z != self.Nsteps-1):
                self.add_medium_noise(box)

    def get_metadata_print(
        self,
        z,
        box,
    ):
        txt = ""
        for beam in box.metadata.keys():
            txt += "; "
            for function in box.metadata[beam].keys():
                txt += beam + ": "
                txt += function + f"-> {box.metadata[beam][function][z+1]}"
        return txt

    def _print_iteration(
        self,
        z,
        box,
    ):
        if (self.verbose==0):
            pass
        elif (self.verbose==1):
            print(f"{z + 1} / {box.solver.mesh.Nz}", end="\r")
        elif (self.verbose==2):
            if hasattr(self, "metadata"):
                txt = f"{z + 1} / {box.solver.mesh.Nz}"
                metadata_txt = self.get_metadata_print(
                    z = z,
                    box = box,
                )
                print(txt + metadata_txt)
            else:
                print(f"{z + 1} / {box.solver.mesh.Nz}; No metadata is called.", end="\r")


class AfIterator(Iterator):
    """ Iterator with arrayfire initialization."""
    def solve(self, box):
        self.init_af(box)
        super()._solve(box)
        self.end_af(box)


class AfTimeSpaceAnalogIterator(
    AfIterator,
    AfNpInterface,
):
    """ Iterator for time-analog solvers with arrayfire initialization."""
    @property
    def Nsteps(self,):
        if not hasattr(self, '_Nsteps'):
            self._Nsteps = self.mesh.Nz
        return self._Nsteps
    
    @Nsteps.setter
    def Nsteps(self, value):
        self._Nsteps = value