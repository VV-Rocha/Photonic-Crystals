import numpy as np


def sinc(x_min, x_max, scale, nfeatures):
    x = np.linspace(x_min, x_max, nfeatures)
    
    problem = {
        "x": x[:, np.newaxis],
        "scale": scale,
        "y": np.sinc(x * scale),
    }
        
    return problem