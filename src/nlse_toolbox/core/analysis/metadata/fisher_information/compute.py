import arrayfire as af


def compute_FI_score_af(
    beam,
    box,
):
    intensity, gradient = box.detector.detect_gradient(
        box
    )
    
    intensity_normalization = af.sum(
        intensity[beam] *
        box.solver.mesh.dx*box.solver.mesh.dy
    )
    gradient_normalization = af.sum(
            gradient[beam] *
            box.solver.mesh.dx*box.solver.mesh.dy
        )
    
    dln_dX = (intensity_normalization*gradient[beam] - intensity[beam]*gradient_normalization) / (intensity_normalization * gradient_normalization)
    
    if box.solver.solving:
        dln_dX = dln_dX.to_ndarray()
    
    return dln_dX**2


def FI_detection_sampler(
    beam,
    box,
    Nnoise_detection = 1,
):
    FI = 0
    for detection_sample in range(Nnoise_detection):
        FI += compute_FI_score_af(
            beam = beam,
            box = box,
        )
    FI /= Nnoise_detection
    
    return FI