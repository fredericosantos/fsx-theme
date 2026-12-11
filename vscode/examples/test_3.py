# ---
# jupyter:
#   jupytext:
#     cell_metadata_filter: -all
#     formats: ipynb,py:light
#     text_representation:
#       extension: .py
#       format_name: light
#       format_version: '1.5'
#       jupytext_version: 1.15.2
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# +
# from stages.config import init_sentry
import logging
import os
from typing import Literal, Dict
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split
from tqdm.rich import tqdm
from http2vec.utils import df_shrink
from pygrok import Grok
from cyclopts import App


# init_sentry()
app = App()


def get_script_path() -> Path:
    """Returns the absolute path of the script or current directory if in a notebook."""
    return Path(".")
    try:
        return Path(__file__).parent.absolute()
    except NameError:
        return Path(".").absolute()


here = get_script_path()

INCLUDE_HEADERS = False
RANDOM_STATE = 42
CUSTOM_PATTERNS = {"NGCUSTOMUSER": "[a-zA-Z0-9\.\@\-\+_%]+", "NOTDQUOTE": '[^"]*'}
PATTERN = '(%{IPORHOST:target_fqdn} )?%{IPORHOST:remote_addr} - %{NGCUSTOMUSER:remote_user}? \[%{HTTPDATE:time_local}\] "%{WORD:verb} %{DATA:request} HTTP/%{NUMBER:http_version}" %{NUMBER:status} %{NUMBER:body_bytes_sent} "%{NOTDQUOTE:http_referer}" "%{NOTDQUOTE:http_user_agent}"( %{NUMBER:request_length} %{NUMBER:request_time} \[%{DATA:proxy_upstream_name}\] \[%{DATA:proxy_alternative_upstream_name}\])?'
CVE_PATTERN = '%{DATA:cve_number} - (%{IPORHOST:target_fqdn} )?%{IPORHOST:remote_addr} - %{NGCUSTOMUSER:remote_user}? \[%{HTTPDATE:time_local}\] "%{WORD:verb} %{DATA:request} HTTP/%{NUMBER:http_version}" %{NUMBER:status} %{NUMBER:body_bytes_sent} "%{NOTDQUOTE:http_referer}" "%{NOTDQUOTE:http_user_agent}"( %{NUMBER:request_length} %{NUMBER:request_time} \[%{DATA:proxy_upstream_name}\] \[%{DATA:proxy_alternative_upstream_name}\])?'
LOG_FORMAT = "%(asctime)s %(levelname)s:%(message)s"
DATE_FORMAT = "%I:%M:%S"
LOG_LEVEL = logging.INFO
TEXT_FIELDS = [
    # "target_fqdn",
    # "remote_addr",
    # "remote_user",
    # "time_local",
    "verb",
    "request",
    # "http_version",
    # "status",
    # "body_bytes_sent",
]
if INCLUDE_HEADERS:
    TEXT_FIELDS += [
        # "http_referer",
        "http_user_agent",
        # "request_length",
        # "request_time",
        # "proxy_upstream_name",
        # "proxy_alternative_upstream_name",
    ]


# Initialize logging
logging.basicConfig(format=LOG_FORMAT, level=LOG_LEVEL, datefmt=DATE_FORMAT)
LOGGER = logging.getLogger(__name__)
tqdm.pandas()

# +


def count_lines(file_path: Path) -> int:
    """Counts the number of lines in a file."""
    with open(file_path) as file:
        return sum(1 for _ in file)


def format_http_log(row):
    log = f"{row['method']} {row['url']}"
    if INCLUDE_HEADERS:
        if "User-Agent" not in row["headers"].keys():
            raise ValueError(f"User-Agent not found in {row['headers']}")
        log += f" {row['headers']['User-Agent']}"
    return log


def process_openappsec(
    file_path: Path, multi_classification: bool = False
) -> pd.DataFrame:
    def get_df(path: Path, label: Literal["filename"] | int) -> pd.DataFrame:
        df = pd.concat(
            [
                pd.read_json(f"{path}/{file}").assign(filename=file[:-5])
                for file in os.listdir(f"{path}")
                if file.endswith(".json")
            ]
        )
        df["label"] = label if label != "filename" else df["filename"]
        df["label_id"] = df["filename"] + "_" + df["label"].astype(str)
        df["text"] = df.progress_apply(format_http_log, axis=1)
        df.drop(["method", "url", "data", "headers"], axis=1, inplace=True)

        return df

    df_malicious = get_df(
        file_path / "Malicious",
        label="filename" if multi_classification else 1,
    )
    df_legitimate = get_df(file_path / "Legitimate", label=0)
    df = pd.concat([df_malicious, df_legitimate])
    return df


def process_line(grok, line, idx):
    """Process a single line of the log."""
    match_data = grok.match(line)
    match_data["raw_text"] = line
    match_data["text"] = " ".join(
        filter(None, [match_data.get(k) for k in TEXT_FIELDS])
    )
    match_data["id"] = idx
    return match_data


def read_and_process_log(
    file_path: Path, pattern: str, custom_patterns: Dict[str, str], batch_size=10000
) -> pd.DataFrame:
    """Reads a log file and returns a processed DataFrame."""
    grok = Grok(pattern, custom_patterns=custom_patterns)
    assert file_path.exists(), f"{file_path} does not exist"
    # search for .log files in file_path
    if file_path.is_dir():
        file_path = next(file_path.glob("*.log"))
    elif file_path.is_file() and file_path.suffix != ".log":
        raise ValueError(f"Invalid file type: {file_path}")

    records, batch = [], []
    n_lines = count_lines(file_path)

    with open(file_path) as file:
        for idx, line in tqdm(enumerate(file), total=n_lines):
            match_data = process_line(grok, line, idx)
            batch.append(match_data)

            if len(batch) >= batch_size:
                df_chunk = pd.DataFrame(batch)
                df_chunk = df_shrink(df_chunk)
                records.append(df_chunk)
                batch = []

        if batch:
            df_chunk = pd.DataFrame(batch)
            df_chunk = df_shrink(df_chunk)
            records.append(df_chunk)

    return pd.concat(records)


def label_data(df: pd.DataFrame) -> pd.DataFrame:
    """Labels the data based on the status column."""
    labels_ts = (
        df.groupby("remote_addr")["status"]
        .agg(lambda ts: "403" in ts.unique())
        .rename("label")
    )
    df = df.merge(labels_ts, left_on="remote_addr", right_index=True)
    # df["label"] = df["label"].astype(int).map({1: "anomaly", 0: "normal"})
    df["label"] = df["label"].astype(int)

    # prevent data leakage
    df["label_id"] = df["remote_addr"].astype(str) + "_" + df["label"].astype(str)
    df = df_shrink(df)
    return df


def split_and_save_data(
    df: pd.DataFrame,
    out_dir: Path,
    test_size: float = 0.2,
    random_state: int = 42,
    stratify_col: str = "label",
    data_pct: float = 1.0,
):
    """Splits the data into training and test sets and saves them to files."""
    if data_pct < 1.0:
        df, _ = train_test_split(
            df, test_size=data_pct, random_state=random_state, stratify=df[stratify_col]
        )

    train_df, test_df = train_test_split(
        df, test_size=test_size, random_state=random_state, stratify=df[stratify_col]
    )

    # TODO: fix the stratify for scale nginx as the master branch

    for phase in ["train", "test"]:
        out_path = out_dir / f"{phase}_model.jsonl"
        # check if file exists
        if out_path.exists():
            LOGGER.info(f"File {out_path} exists. Overwriting...")
            out_path.unlink()
        df = train_df if phase == "train" else test_df
        LOGGER.info(f"Writing {out_path}")
        df = df_shrink(df)
        df.to_json(out_path, orient="records", lines=True)


@app.default()
def prepare_raw_data(
    dataset_name: str,
    input_dir: str = "data",
    output_dir: str = "data",
    random_state: int = 42,
    test_size: float = 0.2,
    data_percentage: int = 1,
):
    assert data_percentage > 0 and data_percentage <= 100, "Invalid data percentage"
    assert test_size > 0 and test_size < 1, "Invalid test size"

    LOGGER.info(f"Processing {dataset_name}")
    base_dir = get_script_path().parent
    raw_data_path = Path(f"{input_dir}/raw/{dataset_name}")
    dataset_path = Path(f"{output_dir}/datasets/{dataset_name}")

    inputs_path = base_dir / raw_data_path
    assert os.path.exists(inputs_path), f"Raw data {inputs_path} does not exist"
    output_path = base_dir / dataset_path
    os.makedirs(output_path, exist_ok=True)

    if "scale_nginx" in dataset_name:
        stratify_label = "label"
        records_df = read_and_process_log(inputs_path, PATTERN, CUSTOM_PATTERNS)
        records_df = label_data(records_df)
    elif "cve_access" in dataset_name:
        stratify_label = "label"
        records_df = read_and_process_log(inputs_path, CVE_PATTERN, CUSTOM_PATTERNS)
        records_df = label_data(records_df)
    elif dataset_name == "openappsec-waf":
        stratify_label = "label_id"
        records_df = process_openappsec(inputs_path)
    elif dataset_name == "openappsec-multi":
        stratify_label = "label_id"
        records_df = process_openappsec(inputs_path, multi_classification=True)
    else:
        raise ValueError(f"Unknown dataset name: {dataset_name}")

    split_and_save_data(
        records_df,
        output_path,
        test_size=test_size,
        random_state=random_state,
        stratify_col=stratify_label,
        data_pct=data_percentage / 100,
    )


if __name__ == "__main__":
    app()
