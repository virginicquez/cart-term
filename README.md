# CartTerm — E-Commerce Inventory & Order Processing System

Capstone Project Mata Kuliah Pemrograman Berorientasi Objek (CSP2171) — Python 3.12+ (Tested on Python 3.14).
Aplikasi berbasis terminal interaktif (navigasi WASD / Arrow Keys) dengan arsitektur PBO modular untuk mengelola inventaris produk, pelanggan, dan pemrosesan pesanan (Opsi B).

## Arsitektur Modul

- `models/base.py`: Kelas induk abstrak (`PaymentGateway`).
- `models/domain.py`: Kelas konkret (`CreditCardPayment`, `EWalletPayment`, `Product`, `Customer`, `OrderItem`, `Order`).
- `models/services.py`: Logika pemrosesan bisnis (`OrderService`).
- `exceptions/custom_exceptions.py`: Hirarki *Custom Exception*.
- `storage/persistence.py`: Persistensi data JSON berbasis `pathlib.Path` dan `json`.
- `ui/menu.py`: Antarmuka terminal interaktif (navigasi WASD / tombol panah).
- `docs/class_diagram.md`: Rancangan Class Diagram (Mermaid).
- `main.py`: Titik masuk utama aplikasi.

## Roadmap & Progress Tracker (14 Hari)

### Minggu 1: Pemodelan Arsitektur & Persistensi Data
- [x] **Hari 1:** Analysis, Class Diagram Setup, Scaffolding & GitHub Tracker
- [x] **Hari 2:** Base & Abstract Class Implementation (`models/base.py`)
- [x] **Hari 3:** Domain Inheritance & Method Overriding (`CreditCardPayment`, `EWalletPayment`)
- [x] **Hari 4:** Composition & Aggregation Setup (`Product`, `Customer`, `OrderItem`, `Order`)
- [x] **Hari 5:** Enkapsulasi & Property Visibility (`__price`, `__stock`, Getter/Setter)
- [x] **Hari 6:** Class Methods & Static Methods Integration
- [x] **Hari 7:** File Storage & Data Persistence (**Milestone 1 Checkpoint**)

### Minggu 2: Alur Bisnis, Eksepsi, & Finalisasi Integrasi
- [x] **Hari 8:** Custom Exception Class Creation (`exceptions/custom_exceptions.py`)
- [x] **Hari 9:** Business Logic Execution Flow (`models/services.py`)
- [ ] **Hari 10:** Exception Handling Integration (`try-except-else-finally`)
- [ ] **Hari 11:** Data Validation, Edge Case Handling & TUI Navigation (`ui/menu.py`)
- [ ] **Hari 12:** Code Refactoring & PEP 8 Review
- [ ] **Hari 13:** End-to-End System Integration Testing
- [ ] **Hari 14:** Project Submission & Presentation (**Milestone 2 Checkpoint**)
