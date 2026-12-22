import numpy as np
import arrayfire as af


def whitenoise_field(
    A: float,
    shape,
    ) -> np.ndarray:
    """ Generate a white noise field with given amplitude and shape.

    Args:
        A (float): Amplitude of the noise.
        shape (int | tuple): Shape of the noise array.

    Returns:
        np.ndarray: Generated white noise array.
    """
    new_field = A*np.random.normal(0,
                       scale=1,
                       size=shape,
                       )
    return new_field

def whitenoise_field_af(
    A: float,
    shape,
    ) -> np.ndarray:
    """ Generate a white noise field with given amplitude and shape.

    Args:
        A (float): Amplitude of the noise.
        shape (int | tuple): Shape of the noise array.

    Returns:
        np.ndarray: Generated white noise array.
    """
    new_field = A*af.randn(
        *shape,
    )
    return new_field

def introduce_noise(
    field: np.ndarray,
    A: float,
    overwrite_field: bool,
    solving: bool,
    gradient=None,
) -> None:
    """ Introduce white noise into the given field.

    Args:
        field (np.ndarray): Field to which noise will be added.
        A (float): Amplitude of the noise.
    """
    if not solving:
        noise = whitenoise_field(A, field.shape)
    elif solving:
        noise = whitenoise_field_af(A, field.shape)
    
    if overwrite_field:
        field *= (1. + noise)
    else:
        field = field * (1. + noise)
    
    if gradient is not None:
        gradient = introduce_gradient_noise(
            gradient,
            noise,
            overwrite_field,
        )
        return field, gradient
    return field, None
    

def introduce_gradient_noise(
    gradient,
    noise,
    overwrite_field
):
    if overwrite_field:
        gradient *= (1. + noise)
    else:
        gradient = gradient * (1. + noise)
    return gradient