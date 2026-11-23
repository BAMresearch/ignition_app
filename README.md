# Ignition Data Analysis

This repository provides a Streamlit application for loading, displaying, plotting, and analyzing ignition measurement data. The `ignition` class is defined in `ign_code.py`.

The application supports:

- CSV import with configurable separator, decimal separator, header row, and encoding
- Persistent import settings saved in `import_settings.json`
- Adding a time column
- Interactive plots with configurable axis limits
- Maximum rolling pressure (`pex`) using a 10-value centered moving average
- Maximum pressure rises using a Savitzky-Golay filter
- Mean and required measurement frequencies

## Requirements

Python 3.10 or later is recommended.

Install the required packages from the project directory:

```powershell
python -m pip install -r requirements.txt
```

## Input data

By default, the class reads a semicolon-separated file, uses a comma as the decimal separator, and treats the eighth line as the column header (`hd=7`).

## Streamlit application

Start the application from the project directory:

```powershell
python main.py
```

Open `http://127.0.0.1:8501` if the browser does not open automatically.

The application provides these tabs:

- **Add time**: Add a time column from a sampling frequency and time unit.
- **Plot**: Select X/Y columns, create a plot, apply custom axis limits, and mark `(dp/dt)ex` or `pex`.
- **Slope analysis**: Calculate Savitzky-Golay slopes and display pressure and frequency values.

Import settings are stored in `import_settings.json` next to `ign_sl.py` or next to the executable when packaged.

## Python API usage

```python
from pathlib import Path
from ign_code import ignition

datafile = Path("Datafiles") / "example_data.dat"
data = ignition(datafile)

# Add a time column.
# fq is the sampling frequency in Hz; unit sets the time unit.
data.addtime(fq=1, unit="s")

# Plot column 0 against column 1.
data.ignplot(xcol=0, ycol=1)
```

Adjust the file path and column indices to match your data. The default `ignplot` labels its axes as time and pressure, so change the labels in `ign_code.py` if your plotted data represents something else.

## Calculate maximum slopes

```python
results, target_dpdt, target_x = data.calcslopes(
    na=10,
    ne=100,
    xcol=0,
    ycol=1,
    target=21,
)
```

`calcslopes` checks odd window lengths from `na` to `ne`, inclusive. `target` must be one of those window lengths. The method returns:

- `results`: a pandas DataFrame containing each window length, its maximum slope, and the corresponding x-value
- `target_dpdt`: the maximum slope for the selected window, rounded to two decimal places
- `target_x`: the x-value at which that maximum slope occurs

The window length must be greater than the polynomial order and no larger than the number of data points.

For a target window, the window size must be odd.

## Calculate the 10-value moving maximum

```python
pex, pex_time = data.calcmax(xcol=0, ycol=1)
```

`calcmax` calculates a centered 10-value rolling mean and returns:

- `pex`: maximum rolling mean
- `pex_time`: corresponding x-value

## Calculate the mean measurement frequency

```python
frequency = data.calcfrequency(xcol=0, unit="s")
```

Supported units are `s`, `ms`, `min`, `h`, and `d`. The method calculates the mean time step and returns the corresponding frequency in `1/unit`.