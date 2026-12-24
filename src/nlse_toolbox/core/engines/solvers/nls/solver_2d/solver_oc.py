import numpy as np
import h5py
from functools import wraps

from .solver import SplitStepSolver

    
def default_detected_beam(func):
    @wraps(func)
    def wrapper(
        *args,
        **kwargs,
    ):
        if ("detected_beam" not in kwargs.keys()):
            kwargs["detected_beam"] = ["beam_1"]
        elif (kwargs["detected_beam"] is None):
            kwargs["detected_beam"] = ["beam_1"]
        
        if type(kwargs["detected_beam"]) is not list:
            kwargs["detected_beam"] = [kwargs["detected_beam"]]
        
        return func(
            *args,
            **kwargs,
        )       
    return wrapper

def default_encoded_beam(func):
    @wraps(func)
    def wrapper(
        *args,
        **kwargs,
    ):
        if ("detected_beam" not in kwargs.keys()):
            kwargs["detected_beam"] = "beam_1"
        elif (kwargs["detected_beam"] is None):
            kwargs["detected_beam"] = "beam_1"
        return func(
            *args,
            **kwargs,
        )
    return wrapper

class HSplitStepSolver(
    SplitStepSolver,
):
    @default_detected_beam
    def solve_H(
        self,
        encoded_beam,
        detected_beam,
        features,  # [nsamples, nfeatures]
        box,
    ):
        nsamples, ___ = features.shape
        
        h_matrix = {
            beam_key: np.empty(
                (
                    nsamples,
                    *box.mesh.field_shape,
                ),
            ) for beam_key in detected_beam
        }
        
        for sample in range(nsamples):
            feature = features[sample]
            # encode
            box.beams[encoded_beam].encode_feature(
                feature = feature,
                box = box,
            )
            
            # solve
            box.solve()
            
            # detect onto h_matrix
            intensities = box.detector.detect(box)
            for beam_key in detected_beam:
                h_matrix[beam_key][sample] = intensities[beam_key]
                
        return h_matrix