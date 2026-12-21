from thrs.input_output.definitions.controllers import PidControllerValues


def integral(controller_values: PidControllerValues) -> float:
    _, integral_term, _ = controller_values.components.value
    return integral_term


def integral_after_one_second(
    start: float, controller_values: PidControllerValues
) -> float:
    """The integral one second after a controller started from `start`, clamped to 0..1."""
    _, ki, _ = controller_values.tuning.value
    error = controller_values.error.value
    assert error is not None
    return min(max(start + ki * error, 0), 1)
