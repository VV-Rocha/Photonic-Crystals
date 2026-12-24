import arrayfire as af

from .step_functions import _linear_step, _nonlinear_step, _absorption_step


def sum_fields(_fields):
    """Total local intensity: I = sum_b |psi_b|^2."""
    total_intensity = None

    for field in _fields.values():
        intensity = af.abs(field)**2

        if total_intensity is None:
            total_intensity = intensity
        else:
            total_intensity += intensity

    if total_intensity is None:
        raise ValueError("Cannot compute intensity from an empty field dictionary.")

    return total_intensity


class GradientStepMethods:
    def _gradient_linear_step(self, gradient_fields, box):
        """Apply the linear half-step to gradients of dynamic beams."""
        for beam_key, gradient in gradient_fields.items():
            if not box.beams[beam_key].dynamics:
                continue

            _linear_step(
                gradient,
                box.model.beam_coefs[beam_key].kinetic,
                self.mesh.kxx,
                self.mesh.kyy,
                self.mesh.dz,
            )

    def _gradient_absorption_step(
        self,
        gradient_fields,
    ):
        for beam_key, gradient in gradient_fields.items():
            _absorption_step(
                gradient,
                self.exp_absorption,
            )

    def _get_nonlinear(self, _fields, box):
        """Compute N(I) and dN/dI at the saved half-step fields."""
        intensity = sum_fields(_fields)
        Isat = box.media.shared_properties.Isat

        N = {}
        dN_dI = {}

        for beam_key in _fields:
            potential = box.model.beam_coefs[beam_key].potential

            N[beam_key] = (
                potential * intensity / (intensity + Isat)
            )

            dN_dI[beam_key] = (
                potential * Isat / (intensity + Isat)**2
            )

        return N, dN_dI

    def _propagate_gradient(self, _fields, box):
        """
        Propagate dpsi/dX through one Strang step for real X.

        _fields:
            Independent snapshots of psi' = U psi, after the forward
            first linear half-step.

        box.beams[key].gradient:
            Initially dpsi/dX at the beginning of this full step.
            Updated to dpsi/dX at the end of this full step.
        """

        # Work with independent gradient arrays.
        # Every beam needs an initialized gradient; use zero for an
        # X-independent background, including a static background.
        gradient_fields = {}

        for beam_key, beam in box.beams.items():
            gradient = getattr(beam, "gradient", None)

            if gradient is None:
                raise ValueError(
                    f"Beam {beam_key!r} has no initialized gradient. "
                    "Initialize it to dpsi_0/dX, or zero if its field "
                    "is independent of X."
                )

            gradient_fields[beam_key] = gradient.copy()

        # 1. First linear half-step:
        #    Lambda'_b = U_b Lambda_b.
        #
        # Static beams retain their prescribed field and gradient.
        self._gradient_linear_step(gradient_fields, box)
        self._gradient_absorption_step(gradient_fields)
        
        # Evaluate all nonlinear quantities at the saved psi'.
        # Do not propagate _fields again.
        N, dN_dI = self._get_nonlinear(_fields, box)

        # 2. Shared local intensity derivative:
        #    dI'/dX = 2 Re(sum_b conj(psi'_b) Lambda'_b).
        #
        # Compute this before updating any nonlinear gradients.
        dI_dX = None

        for beam_key, field in _fields.items():
            contribution = 2 * af.real(
                af.conjg(field) * gradient_fields[beam_key]
            )

            if dI_dX is None:
                dI_dX = contribution
            else:
                dI_dX = dI_dX + contribution

        # Construct every nonlinear gradient before replacing the
        # half-step gradients.
        nonlinear_gradients = {}

        for beam_key, beam in box.beams.items():
            if not beam.dynamics:
                continue

            # Before multiplying by the nonlinear phase:
            #
            # Lambda'_b
            # - i dz psi'_b (dN_b/dI') (dI'/dX).
            nonlinear_gradients[beam_key] = (
                gradient_fields[beam_key]
                - 1j
                * self.mesh.dz
                * _fields[beam_key]
                * dN_dI[beam_key]
                * dI_dX
            )

        for beam_key, gradient in nonlinear_gradients.items():
            # Lambda''_b = exp(-i N_b dz) * [ ... ].
            _nonlinear_step(
                gradient,
                N[beam_key],
                self.mesh.dz,
            )

        # 3. Final linear half-step:
        #    Lambda_new = U Lambda''.
        self._gradient_absorption_step(nonlinear_gradients)
        self._gradient_linear_step(nonlinear_gradients, box)

        # Store completed gradients. Static beam gradients are unchanged.
        for beam_key, gradient in nonlinear_gradients.items():
            box.beams[beam_key].gradient = gradient


class StepMethods(GradientStepMethods):
    def _step_solver(self, box):
        """Advance fields by one Strang step, with zero absorption."""
        self.linear_step(box)
        self.absorption_step(box)
        self.nonlinear_step(box)
        self.absorption_step(box)
        self.linear_step(box)

    def _step_solver_gradient(self, box):
        """Advance fields and their input derivatives by one Strang step."""

        # Forward first linear half-step.
        self.linear_step(box)
        self.absorption_step(box)
        # Independent snapshots of psi' for the nonlinear derivative.
        _fields = {
            beam_key: beam.field.copy()
            for beam_key, beam in box.beams.items()
        }

        # Complete forward propagation.
        self.nonlinear_step(box)
        self.absorption_step(box)
        self.linear_step(box)

        # Gradients still refer to the beginning of this full step.
        self._propagate_gradient(_fields, box)

    def step_solver(self, box, J=None):
        # Preserve your existing dispatch:
        # J acts as a flag; gradients are stored in box.beams.
        if J is None:
            self._step_solver(box)
        else:
            self._step_solver_gradient(box)

    def linear_step(self, box):
        """Apply one linear half-step to each dynamic field."""
        for beam_key, beam in box.beams.items():
            if not beam.dynamics:
                continue

            _linear_step(
                beam.field,
                box.model.beam_coefs[beam_key].kinetic,
                self.mesh.kxx,
                self.mesh.kyy,
                self.mesh.dz,
            )

    def af_get_intensity(self, box):
        """Include both dynamic and static fields in the intensity."""
        return sum_fields({
            beam_key: beam.field
            for beam_key, beam in box.beams.items()
        })

    def _potential(self, potential, total_intensity_field, Isat):
        return (
            potential
            * total_intensity_field
            / (Isat + total_intensity_field)
        )

    def nonlinear_step(self, box):
        """Apply the nonlinear full-step using the shared intensity."""

        # Compute once, before modifying any beam fields.
        total_intensity = self.af_get_intensity(box)
        Isat = box.media.shared_properties.Isat

        for beam_key, beam in box.beams.items():
            if not beam.dynamics:
                continue

            potential_field = self._potential(
                box.model.beam_coefs[beam_key].potential,
                total_intensity,
                Isat,
            )

            _nonlinear_step(
                beam.field,
                potential_field,
                self.mesh.dz,
            )
    
    def _init_absorption_exp(
        self,
        box,
    ):
        # print(type(box.model.beam_coefs["beam_1"].absorption), type(self.mesh.dz))
        # sss
        import numpy as np
        self.exp_absorption = np.exp(
                - 0.5 *
                box.model.beam_coefs["beam_1"].absorption *
                self.mesh.dz,
        )
    
    def absorption_step(
        self,
        box,
    ):
        if not hasattr(self, "exp_absorption"):
            self._init_absorption_exp(box)
        
        for beam_key, beam in box.beams.items():
            if not beam.dynamics:
                continue
            _absorption_step(
                beam.field,
                self.exp_absorption,
            )