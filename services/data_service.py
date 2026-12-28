"""
services/data_service.py
CSV / Excel loading, profiling, and visualization helpers for the Data
Analyst Agent. All statistics are computed directly from the real
uploaded DataFrame — nothing here is fabricated.
"""
from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import plotly.express as px

from config import settings, logger


class DataError(Exception):
    pass


def load_dataset(file_bytes: bytes, filename: str) -> pd.DataFrame:
    ext = filename.lower().split(".")[-1]
    if ext not in settings.ALLOWED_DATA_TYPES:
        raise DataError(f"Unsupported file type: .{ext}")

    try:
        if ext == "csv":
            df = pd.read_csv(io.BytesIO(file_bytes))
        else:
            df = pd.read_excel(io.BytesIO(file_bytes))
    except Exception as exc:
        logger.error(f"Dataset load failed for {filename}: {exc}")
        raise DataError(f"Could not parse '{filename}'. Please check the file is a valid {ext.upper()}.") from exc

    if df.empty:
        raise DataError("The uploaded dataset is empty.")
    if len(df.columns) == 0:
        raise DataError("The uploaded dataset has no columns.")

    return df


@dataclass
class DatasetProfile:
    n_rows: int
    n_cols: int
    columns: List[str]
    dtypes: Dict[str, str]
    numeric_cols: List[str]
    categorical_cols: List[str]
    missing: Dict[str, int]
    duplicates: int
    describe: pd.DataFrame
    outliers: Dict[str, int]


def profile_dataset(df: pd.DataFrame) -> DatasetProfile:
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = [c for c in df.columns if c not in numeric_cols]

    missing = {c: int(df[c].isna().sum()) for c in df.columns}
    duplicates = int(df.duplicated().sum())

    outliers: Dict[str, int] = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if series.empty:
            outliers[col] = 0
            continue
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            outliers[col] = 0
            continue
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers[col] = int(((series < lower) | (series > upper)).sum())

    describe = df[numeric_cols].describe().T if numeric_cols else pd.DataFrame()

    return DatasetProfile(
        n_rows=len(df),
        n_cols=len(df.columns),
        columns=df.columns.tolist(),
        dtypes={c: str(df[c].dtype) for c in df.columns},
        numeric_cols=numeric_cols,
        categorical_cols=categorical_cols,
        missing=missing,
        duplicates=duplicates,
        describe=describe,
        outliers=outliers,
    )


def profile_to_text_summary(profile: DatasetProfile, df: pd.DataFrame, max_categories: int = 5) -> str:
    """Compact text summary fed to the LLM as grounding context (keeps prompts small)."""
    lines = [
        f"Rows: {profile.n_rows}, Columns: {profile.n_cols}",
        f"Columns: {', '.join(profile.columns)}",
        f"Numeric columns: {', '.join(profile.numeric_cols) or 'none'}",
        f"Categorical columns: {', '.join(profile.categorical_cols) or 'none'}",
        f"Duplicate rows: {profile.duplicates}",
    ]

    missing_nonzero = {k: v for k, v in profile.missing.items() if v > 0}
    if missing_nonzero:
        lines.append("Missing values: " + ", ".join(f"{k}={v}" for k, v in missing_nonzero.items()))
    else:
        lines.append("Missing values: none")

    if not profile.describe.empty:
        lines.append("Numeric statistics (mean/min/max):")
        for col in profile.numeric_cols[:8]:
            row = profile.describe.loc[col]
            lines.append(
                f"  - {col}: mean={row['mean']:.2f}, min={row['min']:.2f}, max={row['max']:.2f}, std={row['std']:.2f}"
            )

    outliers_nonzero = {k: v for k, v in profile.outliers.items() if v > 0}
    if outliers_nonzero:
        lines.append("Possible outliers (IQR method): " + ", ".join(f"{k}={v}" for k, v in outliers_nonzero.items()))

    for col in profile.categorical_cols[:5]:
        top = df[col].value_counts().head(max_categories)
        if not top.empty:
            lines.append(f"Top values in '{col}': " + ", ".join(f"{i}={v}" for i, v in top.items()))

    return "\n".join(lines)


def build_charts(df: pd.DataFrame, profile: DatasetProfile) -> List[Any]:
    """Return a list of Plotly figures for the dataset overview."""
    figures = []

    if profile.numeric_cols:
        col = profile.numeric_cols[0]
        fig = px.histogram(df, x=col, title=f"Distribution of {col}", template="plotly_dark")
        figures.append(fig)

    if len(profile.numeric_cols) >= 2:
        corr = df[profile.numeric_cols].corr(numeric_only=True)
        fig = px.imshow(
            corr, text_auto=".2f", title="Correlation Matrix", template="plotly_dark", color_continuous_scale="RdBu_r"
        )
        figures.append(fig)

    if profile.categorical_cols and profile.numeric_cols:
        cat_col = profile.categorical_cols[0]
        num_col = profile.numeric_cols[0]
        if df[cat_col].nunique() <= 30:
            grouped = df.groupby(cat_col)[num_col].sum().sort_values(ascending=False).head(15).reset_index()
            fig = px.bar(
                grouped, x=cat_col, y=num_col, title=f"{num_col} by {cat_col}", template="plotly_dark"
            )
            figures.append(fig)

    if profile.categorical_cols:
        cat_col = profile.categorical_cols[0]
        if df[cat_col].nunique() <= 15:
            counts = df[cat_col].value_counts().reset_index()
            counts.columns = [cat_col, "count"]
            fig = px.pie(counts, names=cat_col, values="count", title=f"Share by {cat_col}", template="plotly_dark")
            figures.append(fig)

    return figures
