from typing import Literal

import polars as pl
from pydantic import BaseModel, Field

from crucible.errors import (
    ColumnsTypeGuard,
    LazyFrameInstanceGuard,
    MissingColumnsGuard,
)
from crucible.models import (
    ColumnName,
    FrameContext,
    Step,
    StepExecutionContext,
    StepGuardProtocol,
)
from crucible.schema import build_schema


class ParseDateTimeConfig(BaseModel):
    """Configuration for parsing a string column into `Date`, `Datetime`, or `Time` values.

    When `format` is left unset, Polars auto-detects the format; `strict`
    controls whether unparseable values raise or are converted to null.
    """

    column: ColumnName = Field(
        description="Column with datetime values to parse",
        json_schema_extra=build_schema(
            type_='column-name',
            role='input-column',
            source='input-schema',
            editor='column-select'
        )
    )
    target_type: Literal["date", "datetime", "time"] = Field(
        description="What type of value the column holds",
        json_schema_extra=build_schema(
            type_='literal-value',
            editor='select',
            source='enum'
        )
    )

    format: str | None = Field(
        default=None,
        description="Datetime string format to parse",
        json_schema_extra=build_schema(
            editor='text'
        )
    )
    output_column: ColumnName | None = Field(
        default=None,
        description="Column with datetime values to parse",
        json_schema_extra=build_schema(
            type_='column-name',
            role='output-column',
            editor='text'
        )
    )

    strict: bool = Field(
        default=False,
        description="Enable strict mode",
        json_schema_extra=build_schema(
            editor='checkbox'
        )
    )


class ParseDateTimeStep(Step):
    """Parse a `String` column into `Date`, `Datetime`, or `Time` values via `Expr.str.strptime`.

    The target dtype and the optional `chrono`-style `format` string used for
    parsing are taken from the config; when `strict` is true, values that
    fail to parse raise an error instead of becoming null. When
    `output_column` is not set, the source column is overwritten in place.
    """

    key = "parse_datetime"
    name = "Parse Date/Time"
    description = "Parse a text column into date, datetime, or time."
    config_model = ParseDateTimeConfig

    def guards(self) -> list[StepGuardProtocol]:
        """Guard against a non-lazy frame, a missing input column, or a non-`String` column.

        Returns:
            List containing a [`LazyFrameInstanceGuard`][crucible.errors.LazyFrameInstanceGuard],
            a [`MissingColumnsGuard`][crucible.errors.MissingColumnsGuard] for the configured
            column, and a [`ColumnsTypeGuard`][crucible.errors.ColumnsTypeGuard] requiring it to
            be `String`.
        """
        return [
            LazyFrameInstanceGuard(),
            MissingColumnsGuard([self.config.column]),
            ColumnsTypeGuard({self.config.column: ["String"]}),
        ]

    def execute(
        self,
        data: FrameContext,
        context: StepExecutionContext = None,
    ) -> FrameContext:
        """Parse the configured string column and write the result to the output column.

        Args:
            data:
                Current frame context whose `df` must contain the configured
                `column` as a `String` column.

            context:
                Unused execution context.

        Returns:
            Updated frame context with the resulting lazy frame.
        """
        dtype = self._get_dtype()
        output_column = self.config.output_column or self.config.column

        expression = (
            pl.col(self.config.column)
            .str.strptime(
                dtype=dtype,
                format=self.config.format,
                strict=self.config.strict,
            )
            .alias(output_column)
        )

        result = data.df.with_columns(expression)
        return FrameContext(df=result)

    def _get_dtype(self) -> type[pl.Date] | type[pl.Datetime] | type[pl.Time]:
        match self.config.target_type:
            case "date":
                return pl.Date
            case "datetime":
                return pl.Datetime
            case "time":
                return pl.Time
            case _:
                raise ValueError(
                    f"Unsupported target_type: {self.config.target_type}"
                )