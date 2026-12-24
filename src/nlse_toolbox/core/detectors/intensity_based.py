import numpy as np
import arrayfire as af


def detection_function(
    fields,
):
    intensity = {}
    for beam_key, field_value in fields.items():
        intensity[beam_key] = np.abs(field_value)**2
    return intensity

def detection_function_af(
    fields,
):
    intensity = {}
    for beam_key, field_value in fields.items():
        intensity[beam_key] = af.abs(field_value)**2
    return intensity

class IntensityDetection:
    def _detect(
        self,
        field,
        box,
    ):
        if box.solver.solving:
            return detection_function_af(
                field,
            )
        else:
            return detection_function(
                field,
            )
    
    def detect(
        self,
        box,
    ):
        fields, ___ = box.solver.add_detection_noise(
            box,
        )
    
        intensity = self._detect(
            fields,
            box,
        )
        
        return intensity
    
    def _gradient(
        self,
        fields,
        gradients,
    ):
        _gradients = {}
        for beam_key in fields.keys():
            _gradients[beam_key] = 2 * np.real(np.conjugate(fields[beam_key]) * gradients[beam_key])
        return _gradients
    
    def _gradient_af(
        self,
        fields,
        gradients,
    ):
        _gradients = {}
        for beam_key in fields.keys():
            _gradients[beam_key] = 2 * af.real(af.conjg(fields[beam_key]) * gradients[beam_key])
        return _gradients
    
    def detect_gradient(
        self,
        box,
    ):
        # add detection noise
        fields, gradients = box.solver.add_detection_noise(
            box,
        )
        
        intensity = self._detect(
            fields,
            box,
        )
        
        # 
        if not box.solver.solving:
            gradients = self._gradient(
                fields,
                gradients,
            )
        else:
            gradients = self._gradient_af(
                fields,
                gradients,
            )
        return intensity, gradients