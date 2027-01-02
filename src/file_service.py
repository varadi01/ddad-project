from pathlib import Path

OUTPUT_DIR = Path("./output")
DATA_DIR = Path("./data")
SQL_DIR = Path("./sql")
CACHE_DIR = OUTPUT_DIR / "api_cache"
SQL_OUTPUT_DIR = OUTPUT_DIR / "sql"
TUNED_OUPUT_DIR = OUTPUT_DIR / "tuned"


class FileService:

    def __init__(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        # DATA_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        TUNED_OUPUT_DIR.mkdir(parents=True, exist_ok=True)
