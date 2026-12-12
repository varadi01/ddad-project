from pathlib import Path

OUTPUT_DIR = Path("./output")
DATA_DIR = Path("./data")
SQL_QUERY_DIR = Path("./sql")
CACHE_DIR = OUTPUT_DIR / "api/"

class FileService:

    def __init__(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
