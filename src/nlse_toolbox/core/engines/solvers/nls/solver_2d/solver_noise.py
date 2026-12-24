import numpy as np



class NoiseMethods:
    def add_input_noise(
        self,
        box,
    ):
        if (type(self.input_noise) in [float, int]) and (self.input_noise!=0.):
            for beam_key, beam_value in box.beams.items():
                beam_value.field, beam_value.gradient = beam_value.add_noise(
                    self.input_noise,
                    overwrite_field = False,
                    solving = box.solver.solving,
                )

    def add_medium_noise(
        self,
        box,
    ):
        if hasattr(self, "medium_noise"):
            if (type(self.medium_noise) in [float, int]) and (self.medium_noise!=0.):
                for beam_key, beam_value in box.beams.items():
                    beam_value.field, beam_value.gradient = beam_value.add_noise(
                        noise = self.medium_noise,
                        overwrite_field = False,
                        solving = box.solver.solving,
                    )

    def add_detection_noise(
        self,
        box,
    ):
        if hasattr(self, "detection_noise"):
            if (type(self.detection_noise) in [float, int, np.float64]):
                fields = {}
                gradients = {}
                for beam_key, beam_value in box.beams.items():
                    fields[beam_key], gradients[beam_key] = beam_value.add_noise(
                        self.detection_noise,
                        solving = box.solver.solving,
                        overwrite_field = False,
                    )
                return fields, gradients