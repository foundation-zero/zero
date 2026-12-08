from typing import Any

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import polars as pl
import seaborn as sns
from matplotlib.figure import Figure
from numpy import ndarray


def strip_names(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(
        columns={
            col: col.split("__")[0].split("_", 1)[-1] for col in df.columns
        }  # removes module name, variable name and unit. So 'thrusters_mix_aft__position_rel__ratio' becomes 'mix_aft'
    )


def plot_frames(frames: list[pd.DataFrame], path: str) -> tuple[Figure, Any]:
    sns.set_style("whitegrid")
    plt.rcParams["axes.grid"] = True
    plt.rcParams["axes.grid.axis"] = "y"

    fig, axes = plt.subplots(len(frames), 1, figsize=(10, len(frames) * 2), sharex=True)

    for i, df in enumerate(frames):
        sns.lineplot(df, linewidth=2.5, ax=axes[i])
        axes[i].legend(loc="center left", bbox_to_anchor=(1, 0.5))

    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))

    plt.tight_layout()
    plt.savefig(
        path,
        bbox_inches="tight",
        dpi=300,
    )

    return fig, axes


def plot_result_by_variables(
    result: pl.DataFrame,
    variable_names: dict[str, str],
    name_styles: dict[str, tuple[tuple[float, float, float], str]],
    control_mode_styles: dict[str, tuple[float, float, float]],
    selected_keys: list[tuple[list[str], str]],
    path: str,
    figure_width: float = 10,
) -> tuple[Figure, Any]:
    result_frames = [
        result.select(
            [col for col in result.columns if (col in keys[0]) or col == "time"]
        )
        .to_pandas()
        .set_index("time")
        for keys in selected_keys
    ]

    sns.set_style("whitegrid")
    plt.rcParams["axes.grid"] = True
    plt.rcParams["axes.grid.axis"] = "y"

    nrows = len(selected_keys)

    fig, axes = plt.subplots(nrows, 1, figsize=(figure_width, nrows * 2.5), sharex=True)

    for i in range(len(selected_keys)):
        df = result_frames[i]
        df = df.rename(columns={col: variable_names[col] for col in df.columns})
        ax = axes[i]
        for col in df.columns:
            sns.lineplot(
                x=df.index,
                y=df[col],
                alpha=0.6,
                linewidth=2.5,
                ax=ax,
                color=name_styles[col][0],
                ls=name_styles[col][1],
                label=col,
            )
        ax.legend(
            loc="center left",
            bbox_to_anchor=(1.01, 0.5),
            fontsize="small",
            frameon=False,
        )
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))

    # Shade background by control_mode
    if len(result.select("control_mode").drop_nulls()) > 0:
        control_modes = (
            result.select(["time", "control_mode"])
            .to_pandas()
            .set_index("time")
            .squeeze()
        )

        last_modes = control_modes[control_modes != control_modes.shift(-1)]  # pyrefly: ignore[bad-index, missing-attribute]
        start = control_modes.index[0]  # pyrefly: ignore[missing-attribute]
        for end, mode in last_modes.items():  # pyrefly: ignore[missing-attribute]
            for ax in axes.flatten():
                ax.axvspan(start, end, color=control_mode_styles[mode], alpha=0.1)

            for ax in axes:
                ax.annotate(
                    mode,
                    xy=(start + (end - start) / 4, 1.02),
                    xycoords=("data", "axes fraction"),
                    ha="center",
                    va="bottom",
                    fontsize="small",
                    color="black",
                    alpha=0.8,
                )
            start = end

    for i, key in enumerate(selected_keys):
        axes[i].set_ylabel(key[1])

    plt.tight_layout()
    plt.savefig(
        path,
        bbox_inches="tight",
        dpi=300,
    )

    return fig, axes


def plot_result_no_signal(
    result: pl.DataFrame,
    variable_names: dict[str, str],
    name_styles: dict[str, tuple[tuple[float, float, float], str]],
    control_mode_styles: dict[str, tuple[float, float, float]],
    path: str,
    figure_width: float = 10,
) -> tuple[Figure, Any]:
    valve_keys = [col for col in variable_names if "__position_rel__" in col]
    flow_keys = [col for col in variable_names if "__flow__" in col]
    temperature_keys = [col for col in variable_names if "__temperature__" in col]

    selected_keys = [valve_keys, temperature_keys, flow_keys]

    result_frames = [
        result.select([col for col in result.columns if (col in keys) or col == "time"])
        .to_pandas()
        .set_index("time")
        for keys in selected_keys
    ]

    sns.set_style("whitegrid")
    plt.rcParams["axes.grid"] = True
    plt.rcParams["axes.grid.axis"] = "y"

    nrows = len(selected_keys)

    fig, axes = plt.subplots(nrows, 1, figsize=(figure_width, nrows * 2.5), sharex=True)

    for i in range(len(selected_keys)):
        df = result_frames[i]
        df = df.rename(columns={col: variable_names[col] for col in df.columns})
        ax = axes[i]
        for col in df.columns:
            sns.lineplot(
                x=df.index,
                y=df[col],
                alpha=0.6,
                linewidth=2.5,
                ax=ax,
                color=name_styles[col][0],
                ls=name_styles[col][1],
                label=col,
            )
        ax.legend(
            loc="center left",
            bbox_to_anchor=(1.01, 0.5),
            fontsize="small",
            frameon=False,
        )
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))

    # Shade background by control_mode
    if len(result.select("control_mode").drop_nulls()) > 0:
        control_modes = (
            result.select(["time", "control_mode"])
            .to_pandas()
            .set_index("time")
            .squeeze()
        )

        last_modes = control_modes[control_modes != control_modes.shift(-1)]  # pyrefly: ignore[bad-index, missing-attribute]
        start = control_modes.index[0]  # pyrefly: ignore[missing-attribute]
        for end, mode in last_modes.items():  # pyrefly: ignore[missing-attribute]
            for ax in axes.flatten():
                ax.axvspan(start, end, color=control_mode_styles[mode], alpha=0.1)

            for ax in axes:
                ax.annotate(
                    mode,
                    xy=(start + (end - start) / 4, 1.02),
                    xycoords=("data", "axes fraction"),
                    ha="center",
                    va="bottom",
                    fontsize="small",
                    color="black",
                    alpha=0.8,
                )
            start = end

    ylabels = [
        "Valve position [ratio]",
        "Temperature [°C]",
        "Flow [l/min]",
    ]
    for i, label in enumerate(ylabels):
        axes[i].set_ylabel(label)

    plt.tight_layout()
    plt.savefig(
        path,
        bbox_inches="tight",
        dpi=300,
    )

    return fig, axes


def plot_signal_vs_actuator(
    result: pl.DataFrame,
    variable_names: dict[str, str],
    name_styles: dict[str, tuple[tuple[float, float, float], str]],
    control_mode_styles: dict[str, tuple[float, float, float]],
    path: str,
    figure_width: float = 10,
) -> tuple[Figure, Any]:
    valve_keys = [col for col in variable_names if "__position_rel__" in col]
    control_keys = [
        col
        for col in variable_names
        if ("__dutypoint__" in col or "__setpoint__" in col)
    ]

    selected_keys = [control_keys, valve_keys]

    result_frames = [
        result.select([col for col in result.columns if (col in keys) or col == "time"])
        .to_pandas()
        .set_index("time")
        for keys in selected_keys
    ]

    sns.set_style("whitegrid")
    plt.rcParams["axes.grid"] = True
    plt.rcParams["axes.grid.axis"] = "y"

    nrows = len(selected_keys)

    fig, axes = plt.subplots(nrows, 1, figsize=(figure_width, nrows * 2.5), sharex=True)

    for i in range(len(selected_keys)):
        df = result_frames[i]
        df = df.rename(columns={col: variable_names[col] for col in df.columns})
        ax = axes[i]
        for col in df.columns:
            sns.lineplot(
                x=df.index,
                y=df[col],
                alpha=0.6,
                linewidth=2.5,
                ax=ax,
                color=name_styles[col][0],
                ls=name_styles[col][1],
                label=col,
            )
        ax.legend(
            loc="center left",
            bbox_to_anchor=(1.01, 0.5),
            fontsize="small",
            frameon=False,
        )
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))

    # Shade background by control_mode
    if len(result.select("control_mode").drop_nulls()) > 0:
        control_modes = (
            result.select(["time", "control_mode"])
            .to_pandas()
            .set_index("time")
            .squeeze()
        )

        last_modes = control_modes[control_modes != control_modes.shift(-1)]  # pyrefly: ignore[bad-index, missing-attribute]
        start = control_modes.index[0]  # pyrefly: ignore[missing-attribute]
        for end, mode in last_modes.items():  # pyrefly: ignore[missing-attribute]
            for ax in axes.flatten():
                ax.axvspan(start, end, color=control_mode_styles[mode], alpha=0.1)

            for ax in axes:
                ax.annotate(
                    mode,
                    xy=(start + (end - start) / 4, 1.02),
                    xycoords=("data", "axes fraction"),
                    ha="center",
                    va="bottom",
                    fontsize="small",
                    color="black",
                    alpha=0.8,
                )
            start = end

    ylabels = [
        "Control values [ratio]",
        "Valve position [ratio]",
    ]
    for i, label in enumerate(ylabels):
        axes[i].set_ylabel(label)

    plt.tight_layout()
    plt.savefig(
        path,
        bbox_inches="tight",
        dpi=300,
    )

    return fig, axes


def plot_result(result: pl.DataFrame, path: str) -> tuple[Figure, ndarray]:
    valve_keys = [col for col in result.columns if "__position_rel__" in col]
    flow_keys = [
        col for col in result.columns if "__flow__" in col and "string" not in col
    ]
    temperature_keys = [
        col
        for col in result.columns
        if "__temperature__" in col and "string" not in col and "flow" not in col
    ]
    dutypoint_keys = [col for col in result.columns if "__dutypoint__" in col]
    pressure_keys = [col for col in result.columns if "__pressure__" in col]

    selected_keys = [
        dutypoint_keys,
        valve_keys,
        temperature_keys,
        flow_keys,
        pressure_keys,
    ]
    modules = list(
        {
            col.split("_")[0]
            for col in result.columns
            if col not in ["time", "control_mode"]
        }
    )

    result_frames = {
        module: [
            result.select(
                [
                    col
                    for col in result.columns
                    if (col in keys and module in col) or col == "time"
                ]
            )
            .to_pandas()
            .set_index("time")
            for keys in selected_keys
        ]
        for module in modules
    }

    sns.set_style("whitegrid")
    plt.rcParams["axes.grid"] = True
    plt.rcParams["axes.grid.axis"] = "y"

    nrows = len(selected_keys)
    ncols = len(modules)

    fig, axes = plt.subplots(
        nrows,
        ncols,
        figsize=(18, nrows * 2.5),
        sharex=True,
        sharey="row",
        squeeze=False,
    )

    # Plot each module's data
    for j, module in enumerate(modules):
        for i in range(len(selected_keys)):
            df = result_frames[module][i]
            df = strip_names(df)
            ax = axes[i, j]
            sns.lineplot(df, linewidth=2.5, ax=ax)
            ax.legend(
                loc="center left",
                bbox_to_anchor=(1.01, 0.5),
                fontsize="small",
                frameon=False,
            )
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))

    # Shade background by control_mode
    if len(result.select("control_mode").drop_nulls()) > 0:
        control_modes = (
            result.select(["time", "control_mode"])
            .to_pandas()
            .set_index("time")
            .squeeze()
        )
        palette = sns.color_palette("pastel", control_modes.nunique())  # pyrefly: ignore[missing-attribute]
        mode_colors = {
            mode: palette[i]
            for i, mode in enumerate(control_modes.unique())  # pyrefly: ignore[missing-attribute]
        }
        last_modes = control_modes[control_modes != control_modes.shift(-1)]  # pyrefly: ignore[bad-index, missing-attribute]
        start = control_modes.index[0]  # pyrefly: ignore[missing-attribute]
        for end, mode in last_modes.items():  # pyrefly: ignore[missing-attribute]
            for ax in axes.flatten():
                ax.axvspan(start, end, color=mode_colors[mode], alpha=0.2)

            for ax in axes[0, :]:
                ax.annotate(
                    mode,
                    xy=(start + (end - start) / 4, 1.02),
                    xycoords=("data", "axes fraction"),
                    ha="center",
                    va="bottom",
                    fontsize="small",
                    color="black",
                    alpha=0.8,
                )
            start = end

    ylabels = [
        "Dutypoint [ratio]",
        "Valve position [ratio]",
        "Temperature [°C]",
        "Flow [l/min]",
    ]
    for idx, label in enumerate(ylabels):
        axes[idx, 0].set_ylabel(label)

    for i, module in enumerate(modules):
        axes[0, i].set_title(module.capitalize())

    plt.tight_layout()
    plt.savefig(
        path,
        bbox_inches="tight",
        dpi=300,
    )

    return fig, axes
