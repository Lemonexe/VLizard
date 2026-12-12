from typing import Annotated, Self
from pydantic import Field, model_validator
from .helpers.schema_validation import RequestBody

DataColumn = Annotated[list[float], Field(min_length=1)]
# Existing fit callers can also supply initial parameters in model order.
InitialParams = dict[str, float] | list[float]


class CompoundRequest(RequestBody):
    compound: str


class VaporModelRequest(CompoundRequest):
    model_name: str


class VaporQueryRequest(CompoundRequest):
    T: float | None = None
    p: float | None = None

    @model_validator(mode='after')
    def require_query_input(self) -> Self:
        if not (self.T or self.p):
            raise ValueError('Enter a temperature (T) or pressure (p)')
        return self


class UpdateVaporModelRequest(VaporModelRequest):
    T_min: float
    T_max: float
    nparams: dict[str, float]


class SystemRequest(RequestBody):
    compound1: str
    compound2: str


class DatasetRequest(SystemRequest):
    dataset: str


class DeleteVLERequest(SystemRequest):
    dataset: Annotated[str, Field(min_length=1)] | None = None


class UpsertVLERequest(DatasetRequest):
    p: DataColumn
    T: DataColumn
    x_1: DataColumn
    y_1: DataColumn

    @model_validator(mode='after')
    def check_column_lengths(self) -> Self:
        if len({len(self.p), len(self.T), len(self.x_1), len(self.y_1)}) != 1:
            raise ValueError('The p, T, x_1 and y_1 columns must have the same number of rows')
        return self


class GammaTestRequest(DatasetRequest):
    const_param_names: list[str]
    c_12: float | None = None


class FredenslundTestRequest(DatasetRequest):
    legendre_order: int | None = None


class VanNessTestRequest(DatasetRequest):
    model_name: str


class VLEModelRequest(SystemRequest):
    model_name: str


class VLEFitRequest(VLEModelRequest):
    datasets: list[str] | str  # The API also supports comma-separated dataset names.
    nparams0: InitialParams | None = None
    const_param_names: list[str] | None = None
    skip_optimization: bool | None = None


class VaporFitRequest(VaporModelRequest):
    p_data: DataColumn
    T_data: DataColumn
    nparams0: InitialParams | None = None

    @model_validator(mode='after')
    def check_column_lengths(self) -> Self:
        if len(self.p_data) != len(self.T_data):
            raise ValueError('The p_data and T_data columns must have the same number of rows')
        return self


class TabulateVLEFitRequest(VLEModelRequest):
    p_spec: float | None = None
    T_spec: float | None = None

    @model_validator(mode='after')
    def require_single_specification(self) -> Self:
        if (self.p_spec is None) == (self.T_spec is None):
            raise ValueError('Specify either pressure (p_spec) or temperature (T_spec) for VLE tabulation')
        return self
