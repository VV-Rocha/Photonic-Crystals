import numpy as np
from functools import wraps


def reset_field(func):
    @wraps(func)
    def wrapper(self, box):
        self.init_field(box)
        return func(self, box)
    return wrapper


def reset_landscape(
    landscape_arr,
    mesh,
):
    if landscape_arr is None:
        landscape_arr = np.zeros(
            mesh.field_shape,
            dtype=np.complex128,
        )
    else:
        landscape_arr *= 0.
    return landscape_arr


class Modulation:
    """ Base Modulation Class."""
    def init(
        self,
        box,
        prop_grad,
    ):
        """Initialize Field"""
        self.modulate(box.mesh)
        
        if prop_grad:
            self.get_encoding_gradient(box.mesh)
    
    @reset_field
    def modulate(
        self,
        mesh,
    ):
        """ Modulate the field with envelope and landscape functions."""
        self.field += self.envelope_function(mesh)
        self.field *= self.landscape_function(mesh)
    
    def get_encoding_gradient(
        self,
        mesh,
    ):
        self.gradient = reset_landscape(
            None if not hasattr(self, "gradient") else self.gradient,
            mesh,
        )

        self.gradient += self.envelope_function(mesh)
        self.gradient *= self.gradient_function(mesh)