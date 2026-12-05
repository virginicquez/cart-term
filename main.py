import sys

from models import OrderService
from storage import DataPersistence
from ui import TerminalUI

def main() -> None:
    # Menginisialisasi dependensi aplikasi dan menjalankan TUI CartTerm.
    persistence = DataPersistence("data/app_data.json")
    service = OrderService(persistence=persistence)
    app = TerminalUI(service=service)

    try:
        app.run()
    except KeyboardInterrupt:
        print("\n[i] Aplikasi dihentikan oleh pengguna. Sampai jumpa.")
        sys.exit(0)

if __name__ == "__main__":
    main()