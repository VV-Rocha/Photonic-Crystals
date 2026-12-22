from .base import introduce_noise

class WhitenoiseField:
    """ Method class to add white noise to a field."""
    def add_noise(
        self,
        noise,
        overwrite_field = True,
        solving = False,
    ):
        """ Add white noise to the field."""
        if overwrite_field:
            introduce_noise(
                self.field,
                noise,
                overwrite_field,
                solving,
                None if not hasattr(self, "gradient") else self.gradient,
            )
        else:
            field, gradient = introduce_noise(
                self.field,
                noise,
                overwrite_field,
                solving,
                None if not hasattr(self, "gradient") else self.gradient,
            )
            return field, gradient