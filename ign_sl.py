#!/usr/bin/env python
# coding: utf-8

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import tempfile
import json
import sys
from pathlib import Path
from ign_code import ignition


if getattr(sys, "frozen", False):
    SETTINGS_DIRECTORY = Path(sys.executable).resolve().parent
else:
    SETTINGS_DIRECTORY = Path(__file__).resolve().parent

SETTINGS_FILE = SETTINGS_DIRECTORY / "import_settings.json"
DEFAULT_IMPORT_SETTINGS = {
    "separator": ";",
    "decimal": ",",
    "header": 7,
    "encoding": "utf-8",
}
ENCODINGS = [
    "utf-8",
    "utf-8-sig",
    "latin1",
    "cp1252",
]


def load_import_settings():
    try:
        if SETTINGS_FILE.exists():
            with SETTINGS_FILE.open("r", encoding="utf-8") as settings_file:
                saved = json.load(settings_file)

            settings = DEFAULT_IMPORT_SETTINGS.copy()
            settings.update({
                key: saved[key]
                for key in DEFAULT_IMPORT_SETTINGS
                if key in saved
            })

            settings["header"] = max(0, int(settings["header"]))
            if settings["encoding"] not in ENCODINGS:
                settings["encoding"] = DEFAULT_IMPORT_SETTINGS["encoding"]

            return settings
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        pass

    return DEFAULT_IMPORT_SETTINGS.copy()


def save_import_settings(settings):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with SETTINGS_FILE.open("w", encoding="utf-8") as settings_file:
        json.dump(settings, settings_file, ensure_ascii=False, indent=2)

# --------------------------------------------------
# Seiteneinstellungen
# --------------------------------------------------

st.set_page_config(
    page_title="Ignition Analysis Tool",
    layout="wide"
)

st.title("🔥 Ignition Analysis Tool")

# --------------------------------------------------
# Session State
# --------------------------------------------------

if "ign" not in st.session_state:
    st.session_state.ign = None

if "slope_results" not in st.session_state:
    st.session_state.slope_results = None

if "plot_settings" not in st.session_state:
    st.session_state.plot_settings = None

if "measurement_frequency" not in st.session_state:
    st.session_state.measurement_frequency = None

if "measurement_unit" not in st.session_state:
    st.session_state.measurement_unit = None

# --------------------------------------------------
# Sidebar
# --------------------------------------------------

# Gespeicherte CSV-Importparameter laden
import_settings = load_import_settings()

st.sidebar.header("CSV Import")

uploaded_file = st.sidebar.file_uploader(
    "Select CSV file",
    type=["csv", "txt"]
)

separator = st.sidebar.text_input(
    "Separator (sep)",
    value=import_settings["separator"],
    key="import_separator"
)

decimal = st.sidebar.text_input(
    "Decimal Separator",
    value=import_settings["decimal"],
    key="import_decimal"
)

header = st.sidebar.number_input(
    "Header Row",
    value=int(import_settings["header"]),
    min_value=0,
    key="import_header"
)

encoding = st.sidebar.selectbox(
    "Encoding",
    ENCODINGS,
    index=ENCODINGS.index(import_settings["encoding"]),
    key="import_encoding"
)

if uploaded_file is not None:

    st.sidebar.markdown("---")

    if st.sidebar.button("Load file", use_container_width=True):

        try:

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".csv"
            ) as tmp:

                tmp.write(uploaded_file.getbuffer())
                filepath = tmp.name

            st.session_state.ign = ignition(
                datafile=filepath,
                sp=separator,
                dc=decimal,
                hd=int(header),
                ec=encoding
            )

            # Beim Laden einer neuen Datei werden bisherige Ergebnisse zurückgesetzt
            st.session_state.slope_results = None
            st.session_state.plot_settings = None
            st.session_state.measurement_frequency = None
            st.session_state.measurement_unit = None

            # Aktuelle CSV-Importparameter für den nächsten Start speichern
            save_import_settings({
                "separator": separator,
                "decimal": decimal,
                "header": int(header),
                "encoding": encoding,
            })

            st.sidebar.success("File loaded")

        except Exception as e:
            st.sidebar.error(str(e))

# --------------------------------------------------
# Hauptbereich
# --------------------------------------------------

if st.session_state.ign is None:

    st.info(
        "Please select and load a file from the left."
    )

else:

    ign = st.session_state.ign

    # --------------------------------------------------
    # Data Preview
    # --------------------------------------------------

    st.subheader("Data preview")

    st.dataframe(
        ign.df.head(20),
        use_container_width=True
    )

    st.write(
        f"**Rows:** {len(ign.df)} | "
        f"**Columns:** {len(ign.df.columns)}"
    )

    # --------------------------------------------------
    # Tabs
    # --------------------------------------------------

    tab1, tab2, tab3 = st.tabs(
        [
            "Add time",
            "Plot",
            "Slope analysis"
        ]
    )

    # ==================================================
    # TAB 1
    # ==================================================

    with tab1:

        st.subheader("Create time column")

        fq = st.number_input(
            "Sampling frequency",
            value=1.0,
            min_value=0.0001
        )

        unit = st.selectbox(
            "Time unit",
            ["s", "ms", "min", "h", "d"]
        )

        if st.button("Add time"):

            ign.addtime(
                fq=fq,
                unit=unit
            )

            st.session_state.measurement_frequency = fq
            st.session_state.measurement_unit = unit

            st.success("Time column added")

            st.dataframe(
                ign.df.head(),
                use_container_width=True
            )

    # ==================================================
    # TAB 2
    # ==================================================

    with tab2:

        st.subheader("Plot data")

        columns = ign.df.columns.tolist()

        col1, col2 = st.columns(2)

        with col1:

            x_col_name = st.selectbox(
                "X-axis",
                columns,
                index=0
            )

        with col2:

            y_col_name = st.selectbox(
                "Y-axis",
                columns,
                index=min(1, len(columns)-1)
            )

        x_idx = ign.df.columns.get_loc(x_col_name)
        y_idx = ign.df.columns.get_loc(y_col_name)

        marker_col1, marker_col2 = st.columns(2)

        with marker_col1:
            show_max = st.checkbox(
                "🔴 show dp/dt-ex",
                value=False
            )

        with marker_col2:
            show_pex = st.checkbox(
                "🔵 show pex",
                value=False
            )

        if st.button("Create plot"):

            st.session_state.plot_settings = {
                "x_idx": x_idx,
                "y_idx": y_idx,
                "x_name": x_col_name,
                "y_name": y_col_name,
                "use_custom_limits": False
            }

        if st.session_state.plot_settings is not None:

            settings = st.session_state.plot_settings

            fig, ax = plt.subplots(
                figsize=(10, 5)
            )

            ax.plot(
                ign.df.iloc[:, settings["x_idx"]],
                ign.df.iloc[:, settings["y_idx"]]
            )

            ax.set_xlabel(settings["x_name"])
            ax.set_ylabel(settings["y_name"])

            if settings.get("use_custom_limits", False):
                xlim_min, xlim_max = settings["xlim"]
                ylim_min, ylim_max = settings["ylim"]

                if xlim_min < xlim_max:
                    ax.set_xlim(xlim_min, xlim_max)
                else:
                    st.error("X minimum must be smaller than X maximum.")

                if ylim_min < ylim_max:
                    ax.set_ylim(ylim_min, ylim_max)
                else:
                    st.error("Y minimum must be smaller than Y maximum.")

            ax.grid(True)

            if (
                st.session_state.slope_results is not None
                and show_max
            ):

                target_x = st.session_state.slope_results["target_x"]

                idx = (
                    ign.df.iloc[:, settings["x_idx"]] - target_x
                ).abs().idxmin()

                ax.plot(
                    ign.df.iloc[idx, settings["x_idx"]],
                    ign.df.iloc[idx, settings["y_idx"]],
                    "ro",
                    markersize=8
                )

            if (
                st.session_state.slope_results is not None
                and "pex_x" in st.session_state.slope_results
                and show_pex
            ):

                pex_x = st.session_state.slope_results["pex_x"]

                idx = (
                    ign.df.iloc[:, settings["x_idx"]] - pex_x
                ).abs().idxmin()

                ax.plot(
                    ign.df.iloc[idx, settings["x_idx"]],
                    ign.df.iloc[idx, settings["y_idx"]],
                    "bo",
                    markersize=8
                )

            st.pyplot(fig)

            x_values = ign.df.iloc[:, settings["x_idx"]].dropna()
            y_values = ign.df.iloc[:, settings["y_idx"]].dropna()

            limit_col1, limit_col2 = st.columns(2)

            with limit_col1:
                x_min, x_max = st.columns(2)
                with x_min:
                    xlim_min = st.number_input(
                        "X minimum",
                        value=float(x_values.min()) if len(x_values) else 0.0,
                        key="plot_x_min"
                    )
                with x_max:
                    xlim_max = st.number_input(
                        "X maximum",
                        value=float(x_values.max()) if len(x_values) else 1.0,
                        key="plot_x_max"
                    )

            with limit_col2:
                y_min, y_max = st.columns(2)
                with y_min:
                    ylim_min = st.number_input(
                        "Y minimum",
                        value=float(y_values.min()) if len(y_values) else 0.0,
                        key="plot_y_min"
                    )
                with y_max:
                    ylim_max = st.number_input(
                        "Y maximum",
                        value=float(y_values.max()) if len(y_values) else 1.0,
                        key="plot_y_max"
                    )

            if st.button("Apply axis limits"):
                st.session_state.plot_settings["use_custom_limits"] = True
                st.session_state.plot_settings["xlim"] = (xlim_min, xlim_max)
                st.session_state.plot_settings["ylim"] = (ylim_min, ylim_max)
                st.rerun()


    # ==================================================
    # TAB 3
    # ==================================================

    with tab3:

        st.subheader("Savitzky-Golay analysis")

        col1, col2, col3 = st.columns(3)

        with col1:

            na = st.number_input(
                "Min Window",
                value=10
            )

        with col2:

            ne = st.number_input(
                "Max Window",
                value=100
            )

        with col3:

            target = st.number_input(
                "Target Window",
                value=21
            )

        # ---------------------------------
        # Spaltenauswahl hinzufügen
        # ----------------------------------

        columns = ign.df.columns.tolist()

        x_col = st.selectbox(
            "Time column",
            columns,
            index=0,
            key="slope_x"
        )

        y_col = st.selectbox(
            "Signal column",
            columns,
            index=min(1, len(columns)-1),
            key="slope_y"
        )

        x_idx = ign.df.columns.get_loc(x_col)
        y_idx = ign.df.columns.get_loc(y_col)

        if st.button("Calculate slopes"):

            if int(target) % 2 == 0:
                st.error("please choose an uneven number as target window")
            else:
                try:

                    results_df, target_dpdt, target_x = ign.calcslopes(
                        na=int(na),
                        ne=int(ne),
                        xcol=x_idx,
                        ycol=y_idx,
                        target=int(target)
                    )
                    pex, pex_x = ign.calcmax(
                        xcol=x_idx,
                        ycol=y_idx
                    )
                    try:
                        measurement_unit = st.session_state.measurement_unit or "s"
                        measurement_frequency = ign.calcfrequency(
                            xcol=x_idx,
                            unit=measurement_unit
                        )
                        st.session_state.measurement_frequency = measurement_frequency
                    except (ValueError, ZeroDivisionError) as e:
                        st.error(str(e))
                        measurement_frequency = None
                        st.session_state.measurement_frequency = None

                    st.session_state.slope_results = {
                        "results_df": results_df,
                        "target_dpdt": target_dpdt,
                        "target_x": target_x,
                        "pex": pex,
                        "pex_x": pex_x,
                        "target": target
                    }

                except Exception as e:

                    st.error(str(e))

        if st.session_state.slope_results is not None:

            results_df = st.session_state.slope_results["results_df"]
            target_dpdt = st.session_state.slope_results["target_dpdt"]
            target_x = st.session_state.slope_results["target_x"]
            pex = st.session_state.slope_results["pex"]
            pex_x = st.session_state.slope_results["pex_x"]
            target = st.session_state.slope_results["target"]

            st.success("Analysis completed")

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "(dp/dt)ex",
                    f"{target_dpdt:.2f}"
                )
                st.metric(
                    "time (dp/dt)ex [s]",
                    f"{target_x:.4f}"
                )

            with col2:
                st.metric(
                    "pex",
                    f"{pex:.2f}"
                )
                st.metric(
                    "time pex [s]",
                    f"{pex_x:.4f}"
                )

            with col3:
                measurement_frequency = st.session_state.measurement_frequency
                measurement_unit = st.session_state.measurement_unit
                st.metric(
                    "mean frequency [1/s]",
                    f"{measurement_frequency:.0f}" if measurement_frequency is not None else "-"
                )

                if pex_x != 0:
                    required_frequency = 500 / pex_x
                    unit_suffix = measurement_unit if measurement_unit is not None else ""
                    st.metric(
                        "req. frequency [1/s]",
                        f"{required_frequency:.0f} /{unit_suffix}" if unit_suffix else f"{required_frequency:.0f}"
                    )
                else:
                    st.metric(
                        "req. frequency [1/s]",
                        "-"
                    )

            fig, ax = plt.subplots(figsize=(10, 5))

            ax.plot(
                results_df["window"],
                results_df["max_slope"],
                linewidth=2
            )

            ax.axvline(
                target,
                color="red",
                linestyle="--",
                label=f"Window = {target}"
            )

            ax.set_xlabel("Window Length")
            ax.set_ylabel("(dp/dt)ex")
            ax.grid(True)
            ax.legend()

            st.pyplot(fig)

            st.subheader("Results")

            st.dataframe(
                results_df,
                use_container_width=True
            )




