import arrayfire as af
import numpy as np


def copy_fields(
    box,
):
    _fields = {}
    for beams_key, beams_values in box.beams.items():
        _fields[beams_key] = beams_values.field.copy()#af.copy(beams_values.field)
    return _fields


def exp_coefficient(absorption, dz):
    return af.exp(af.constant(-absorption*dz, 1, 1, dtype=af.Dtype.c64))