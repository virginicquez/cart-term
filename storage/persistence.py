import json
from pathlib import Path
from typing import Any

class DataPersistence:
    # Pengelola pembacaan dan penyimpanan status aplikasi ke berkas JSON.

    DEFAULT_SECTIONS: tuple[str, ...] = ("products", "customers", "orders")

    def __init__(self, file_path: str | Path = "data/app_data.json") -> None:
        self.file_path: Path = Path(file_path)

    @classmethod
    def _empty_payload(cls) -> dict[str, list[dict[str, Any]]]:
        # Membuat struktur data kosong standar CartTerm.
        return {section: [] for section in cls.DEFAULT_SECTIONS}

    def save_data(self, data: dict[str, Any]) -> None:
        # Menyimpan dictionary data aplikasi ke berkas JSON secara permanen.

        if not isinstance(data, dict):
            raise TypeError("Data yang disimpan harus berupa dictionary.")

        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(data, indent=4, ensure_ascii=False)
        self.file_path.write_text(f"{serialized}\n", encoding="utf-8")

    def load_data(self) -> dict[str, Any]:
        # Membaca data aplikasi dari berkas JSON.

        if not self.file_path.exists():
            return self._empty_payload()

        raw_content = self.file_path.read_text(encoding="utf-8").strip()
        if not raw_content:
            return self._empty_payload()

        try:
            loaded = json.loads(raw_content)
        except json.JSONDecodeError as err:
            raise ValueError(
                f"Format JSON pada '{self.file_path}' tidak valid: {err.msg}"
            ) from err

        if not isinstance(loaded, dict):
            raise ValueError(f"Isi berkas '{self.file_path}' harus berupa objek JSON (dict).")

        normalized: dict[str, Any] = self._empty_payload()
        normalized.update(loaded)
        return normalized