import numpy as np

from .config import FeaturesConfig
from .macropixels.macropixels import continuous_macropixels, continuous_macropixel_gradients
from .macropixels.tile_macropixels import _tile_macropixels, _tile_gradient_macropixels
from .random_phase.continuous_random_phase import ContinuousRandomSpecklePhaseMask

class ContinuousFeatureEmbeddings(
    FeaturesConfig,
    ContinuousRandomSpecklePhaseMask,
):
    def landscape_function(self, mesh):
        # get individual macropixels
        macropixels = continuous_macropixels(
            mesh = mesh,
            fs = self.f,
            sizes = self.feature_size,
            encodings = self.encoding,
        )
        
        mask = _tile_macropixels(
            macropixels,
            mesh.field_shape,
        )
        
        return mask
    
    def gradient_function(
        self,
        mesh,
    ):
        macropixels = continuous_macropixel_gradients(
            mesh = mesh,
            fs = self.f,
            sizes = self.feature_size,
            encodings = self.encoding,
        )
                
        mask = _tile_gradient_macropixels(
            macropixels,
            mesh.field_shape,
        )
        
        return mask