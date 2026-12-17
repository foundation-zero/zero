import shutil
import weakref
from collections.abc import Callable, Iterable
from datetime import timedelta
from pathlib import Path
from tempfile import mkdtemp
from types import TracebackType
from typing import Any, Protocol, Self, runtime_checkable

import structlog
from fmpy import extract
from fmpy.fmi2 import FMU2Slave
from fmpy.model_description import ModelDescription, read_model_description


@runtime_checkable
class FmuLike(Protocol):
    def tick(self, inputs: dict[str, Any], duration: timedelta) -> dict[str, Any]: ...

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        type_: type[BaseException] | None,
        value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool: ...

    @property
    def solver_time(self) -> float: ...


def _var_mapper(
    model_description: ModelDescription,
) -> Callable[[Iterable[str]], list[int]]:
    _var_name_to_ref = {
        variable.name: variable.valueReference
        for variable in model_description.modelVariables
    }
    return lambda names: [_var_name_to_ref[name] for name in names]


logger = structlog.stdlib.get_logger(__name__)


class Fmu:
    def __init__(
        self,
        file: str,
    ) -> None:
        self._model_description = read_model_description(file)

        # Each instance extracts the .fmu itself and loads its binaries from there: it
        # never locks another's, and no process (e.g. a pytest worker) can read an
        # extraction another is still writing.
        self._temp_unzip_dir = mkdtemp(prefix=f"fmu_instance_{Path(file).stem}_")
        # The extraction lives as long as this Fmu, which is entered many times.
        weakref.finalize(self, shutil.rmtree, self._temp_unzip_dir, ignore_errors=True)

        extract(file, self._temp_unzip_dir)

        self._fmu_instance: FMU2Slave | None = None
        self._var_mapper = _var_mapper(self._model_description)
        self._time = 0.0
        self._output_names = [
            var.name
            for var in self._model_description.modelVariables
            if var.causality == "output"
        ]

    def initialize(self, inputs: dict[str, Any]) -> FMU2Slave:
        fmu = FMU2Slave(
            guid=self._model_description.guid,
            unzipDirectory=self._temp_unzip_dir,
            modelIdentifier=self._model_description.coSimulation.modelIdentifier
            if self._model_description.coSimulation
            else None,
        )
        fmu.instantiate()
        try:
            fmu.setupExperiment(tolerance=1e-6, startTime=0.0)
            fmu.enterInitializationMode()
            fmu.setReal(self._var_mapper(inputs.keys()), list(inputs.values()))
            fmu.exitInitializationMode()
        except BaseException:
            # Not stored in _fmu_instance yet, so no exit would free it.
            fmu.freeInstance()
            raise
        return fmu

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        type_: type[BaseException] | None,
        value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        if self._fmu_instance:
            # Reset first: the next `with` must start a fresh instance even when
            # terminating this one fails.
            instance = self._fmu_instance
            self._fmu_instance = None
            self._time = 0.0
            try:
                instance.terminate()
            except Exception:
                # A body that failed often leaves the FMU unable to terminate; its
                # own error is the one to report.
                if value is None:
                    raise
                logger.exception("Terminating the FMU failed after an earlier error")
            finally:
                instance.freeInstance()
        return False

    def tick(
        self,
        inputs: dict[str, Any],
        duration: timedelta,
    ) -> dict[str, Any]:
        if self._fmu_instance is None:
            self._fmu_instance = self.initialize(inputs)
        else:
            self._fmu_instance.setReal(
                self._var_mapper(inputs.keys()), list(inputs.values())
            )

        self._fmu_instance.doStep(
            currentCommunicationPoint=self._time,
            communicationStepSize=duration.total_seconds(),
        )

        self._time += duration.total_seconds()

        return dict(
            zip(
                self._output_names,
                self._fmu_instance.getReal(self._var_mapper(self._output_names)),
                strict=False,
            )
        )

    @property
    def solver_time(self) -> float:
        return self._time
