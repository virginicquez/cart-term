import math
import os
import sys
from typing import Any

from exceptions import ECommerceError
from models import (
    CreditCardPayment,
    Customer,
    EWalletPayment,
    Order,
    OrderService,
    PaymentGateway,
)

class _InputCancelled(Exception):
    """Eksepsi internal untuk membatalkan pengisian formulir dengan rapi."""

class TerminalUI:
    # Antarmuka terminal interaktif berbasis navigasi WASD dan tombol panah.
    CANCEL_KEYWORD: str = "batal"

    def __init__(self, service: OrderService) -> None:
        # Inisialisasi TUI dengan dependency injection OrderService.
        self.service: OrderService = service
        self.selected_index: int = 0

    # UTILITAS TAMPILAN & PEMBACAAN KEYBOARD

    @staticmethod
    def _clear_screen() -> None:
        # Membersihkan layar terminal secara lintas platform.
        if sys.stdout.isatty():
            os.system("cls" if os.name == "nt" else "clear")

    @staticmethod
    def _format_idr(amount: float) -> str:
        # Memformat angka nominal menjadi string mata uang Rupiah.
        return f"Rp{amount:,.2f}"

    @staticmethod
    def _print_header(title: str, subtitle: str = "") -> None:
        # Mencetak header standar CartTerm.
        width = 66
        print("=" * width)
        print(f" CARTTERM :: {title}")
        if subtitle:
            print(f" {subtitle}")
        print("=" * width)

    def _pause(self, message: str = "Tekan ENTER untuk melanjutkan...") -> None:
        # Menahan layar hingga pengguna menekan Enter.
        print()
        try:
            input(message)
        except (KeyboardInterrupt, EOFError):
            pass

    def read_key(self) -> str:
        # Membaca satu tombol navigasi (WASD, Arrow Keys, Enter, ESC/Q).
        if not sys.stdin.isatty():
            try:
                raw = input("Navigasi [w/s/enter/q]").strip.lower()
            except (KeyboardInterrupt, EOFError):
                return "BACK"
            mapping = {
                "w": "UP",
                "s": "DOWN",
                "a": "LEFT",
                "d": "RIGHT",
                "q": "BACK",
            }
            return mapping.get(raw, "OTHER")

        if os.name == "nt":
            import msvcrt

            key = msvcrt.getwch()
            if key in ("\x00", "\xe0"):
                arrow = msvcrt.getwch
                return {
                    "H": "UP",
                    "P": "DOWN",
                    "K": "LEFT",
                    "M": "RIGHT",
                }.get(arrow, "OTHER")
            if key in ("\r", "\n"):
                return "ENTER"
            if key in ("\x1b", "q", "Q"):
                return "BACK"
            if key == "\x03":
                raise KeyboardInterrupt
            return {
                "w": "UP",
                "s": "DOWN",
                "a": "LEFT",
                "d": "RIGHT",
            }.get(key.lower(), "OTHER")

        # Fallback POSIX (macOS / Linux)
        import termios
        import tty

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                seq = sys.stdin.read(2)
                if seq == "[A":
                    return "UP"
                if seq == "[B":
                    return "DOWN"
                if seq == "[D":
                    return "LEFT"
                if seq == "[C":
                    return "RIGHT"
                return "BACK"
            if ch in ("\r", "\n"):
                return "ENTER"
            if ch == "\x03":
                raise KeyboardInterrupt
            if ch.lower == "q":
                return "BACK"
            return {
                "w": "UP",
                "s": "DOWN",
                "a": "LEFT",
                "d": "RIGHT",
            }.get(ch.lower(), "OTHER")
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

    def render_menu(
            self,
            title: str,
            options: list[str],
            subtitle: str = "",
            extra_lines: list[str] | None = None,
    ) -> int:
        # Menampilkan menu interaktif dan mengembalikan indeks pilihan.
        if not options:
            return -1

        self.selected_index = 0
        while True:
            self._clear_screen()
            self._print_header(title, subtitle)

            if extra_lines:
                for line in extra_lines:
                    print(f" {line}")
                print("-" * 66)

            for idx, label in enumerate(options):
                if idx == self.selected_index:
                    print(f" > [ {label} ]")
                else:
                    print(f"   {label}")

            print("-" * 66)
            print("  Kontrol: [W/S atau Panah Atas/Bawah] Pilih | [ENTER] OK | [Q/ESC] Kembali")

            try:
                key = self.read_key()
            except KeyboardInterrupt:
                return -1

            if key == "UP":
                self.selected_index = (self.selected_index - 1) % len(options)
            elif key == "DOWN":
                self.selected_index = (self.selected_index + 1) % len(options)
            elif key == "ENTER":
                return self.selected_index
            elif key == "BACK":
                return -1

    # HELPER VALIDASI INPUT & EDGE CASE HANDLING
    def _raw_input(self, prompt: str) -> str:
        # Membaca input teks dan mendukung pembatalan dengan 'batal'/Ctrl+C.
        try:
            value = input(prompt).strip()
        except (KeyboardInterrupt, EOFError) as err:
            raise _InputCancelled from err

        if value.lower() == self.CANCEL_KEYWORD:
            raise _InputCancelled
        return value

    def _prompt_non_empty(self, label: str, max_length: int = 80) -> str:
        # Meminta string tidak kosong dengan batas panjang aman.
        while True:
            value = self._raw_input(f"  {label} (ketik 'batal' untuk batal): ")
            if not value:
                print("  [!] Masukkan tidak boleh kosong.")
                continue
            if len(value) > max_length:
                print(f"  [!] Panjang maksimal adalah {max_length} karakter.")
                continue
            return value

    def _prompt_int(
            self,
            label: str,
            min_value: int | None = None,
            max_value: int | None = None,
    ) -> int:
        # Meminta bilangan bulat valid dalam rentang tertentu.
        while True:
            raw = self._raw_input(f"  {label} (ketik 'batal' untuk batal): ")
            try:
                value = int(raw)
            except ValueError:
                print("  [!] Masukkan bilangan bulat yang valid (contoh: 5).")
                continue

            if min_value is not None and value < min_value:
                print(f"  [!]  Nilai tidak boleh kurang dari {min_value}.")
                continue
            if max_value is not None and value > max_value:
                print(f"  [!] Nilai tidak boleh lebih dari {max_value}.")
                continue
            return value

    def _prompt_float(
            self,
            label: str,
            min_value: float | None = None,
            max_value: float | None = None,
    ) -> float:
        # Meminta angka desimal valid serta menolak NaN/Infinity.
        while True:
            raw = self._raw_input(f"  {label} (ketik 'batal' untuk batal): ")
            normalized = raw.replace(",", "")
            try:
                value = float(normalized)
            except ValueError:
                print("  [!] Masukkan angka yang valid (contoh: 250000).")
                continue

            if not math.isfinite(value):
                print("  [!] Angka tidak valid (NaN/Infinity ditolak).")
                continue
            if min_value is not None and value < min_value:
                print(f"  [!] Nilai tidak boleh kurang dari {min_value}.")
                continue
            if max_value is not None and value > max_value:
                print(f"  [!] Nilai tidak boleh lebih dari {max_value}.")
                continue
            return round(value, 2)

    def _prompt_email(self, label: str = "Email pelanggan") -> str:
        # Meminta alamat email dengan validasi format dasar.
        while True:
            email = self._raw_input(f"  {label} (ketik 'batal' untuk batal): ")
            if " " in email or email.count("@") != 1:
                print("  [!] Format email tidak valid (contoh: ginny@gmail.com).")
                continue
            local_part, domain_part = email.split("@")
            if not local_part or "." not in domain_part or domain_part.startswith(".") or domain_part.endswith("."):
                print("  [!] Domain email tidak valid (contoh: ginny@gmail.com).")
                continue
            return email

    def _prompt_card_number(self) -> str:
        # Meminta nomor kartu kredit tepat 16 digit.
        while True:
            raw = self._raw_input("  Nomor Kartu 16 digit (boleh pakai strip, 'batal' untuk batal): ")
            cleaned = raw.replace("-", "").replace(" ", "")
            if not cleaned.isdigit() or len(cleaned) != 16:
                print("  [!] Nomor kartu kredit harus tepat 16 digit angka.")
                continue
            return cleaned

    def _prompt_phone_number(self) -> str:
        # Meminta nomor telepon e-wallet 10 hingga 15 digit.
        while True:
            raw = self._raw_input("  Nomor HP E-Wallet 10-15 digit ('batal' untuk batal): ")
            cleaned = raw.replace("-", "").replace(" ", "").lstrip("+")
            if not cleaned.isdigit() or not (10 <= len(cleaned) <= 15):
                print("  [!] Nomor HP harus terdiri dari 10 hingga 15 digit angka.")
                continue
            return cleaned

    # MENU UTAMA
    def run(self) -> None:
        # Menjalankan loop utama aplikasi CartTerm.
        if self.service.last_load_error:
            self._clear_screen()
            self._print_header("PERINGATAN PEMUATAN DATA")
            print(f"  [!] {self.service.last_load_error}")
            print("  Aplikasi tetap berjalan dengan status awal kosong.")
            self._pause()

        main_options = [
            "1. Manajemen Inventaris Produk",
            "2. Manajemen Pelanggan",
            "3. Buat Pesanan & Checkout",
            "4. Riwayat Pesanan", 
            "5. Log Audit Transaksi",
            "6. Keluar",
        ]

        while True:
            summary = (
                f"Produk: {len(self.service.products)} | "
                f"Pelanggan: {len(self.service.customers)} | "
                f"Pesanan: {len(self.service.orders)}"
            )
            choice = self.render_menu(
                title="MENU UTAMA",
                options=main_options,
                subtitle=summary,
            )

            if choice in (-1, 5):
                self._clear_screen()
                self._print_header("SAMPAI JUMPA")
                print("  Terima kasih telah menggunakan CartTerm.")
                print("  Seluruh data transaksi telah tersimpan di data/app_data.json.")
                break
            if choice == 0:
                self._menu_inventory()
            elif choice == 1:
                self._menu_customers()
            elif choice == 2:
                self._flow_create_and_checkout_order()
            elif choice == 3:
                self._view_orders()
            elif choice == 4:
                self._view_audit_logs()

    # SUBMENU 1: MANAJEMEN INVENTARIS PRODUK
    
    def _menu_inventory(self) -> None:
        # Submenu manajemen katalog, restock, dan harga produk.
        options = [
            "Lihat Daftar Produk",
            "Tambah Produk Reguler",
            "Tambah Produk Promo Diskon",
            "Restock Produk",
            "Ubah Harga Produk",
            "Kembali ke Menu Utama",
        ]
        while True:
            choice = self.render_menu(
                title="MANAJEMEN INVENTARIS PRODUK",
                options=options,
                subtitle=f"Total produk terdaftar: {len(self.service.products)}",
            )
            if choice in (-1, 5):
                return
            if choice == 0:
                self._view_products()
            elif choice == 1:
                self._add_regular_product()
            elif choice == 2:
                self._add_discounted_product()
            elif choice == 3:
                self._restock_product()
            elif choice == 4:
                self._update_product_price()

    def _view_products(self) -> None:
        # Menampilkan tabel seluruh produk di inventaris.
        self._clear_screen()
        self._print_header("KATALOG PRODUK")
        products = self.service.list_products()
        if not products:
            print("  Belum ada produk di inventaris.")
        else:
            print(f"  {'ID':<10} {'Nama Produk':<28} {'Harga':>16} {'Stok':>7}")
            print(" " + "-" * 63)
            for p in products:
                stock_label = f"{p.stock}" if p.stock > 0 else "HABIS"
                print(
                    f"  {p.product_id:<10} {p.name[:28]:<28} "
                    f"{self._format_idr(p.price):>16} {stock_label:>7}"
                )
        self._pause()

    def _add_regular_product(self) -> None:
        # Formulir penambahan produk reguler.
        self._clear_screen()
        self._print_header("TAMBAH PRODUK REGULER")
        try:
            name = self._prompt_non_empty("Nama produk")
            price = self._prompt_float("Harga satuan (Rp)", min_value=0.0)
            stock = self._prompt_int("Stok awal", min_value=0)
            product = self.service.register_product(
                name=name,
                price=price,
                stock=stock,
            )
            print(
                f"\n  [OK] Produk '{product.name}' ({product.product_id}) "
                f"berhasil ditambahkan."
            )
        except _InputCancelled:
            print("\n  [i] Penambahan produk  dibatalkan.")
        except ECommerceError as err:
            print(f"\n  [ERROR] {err}")
        self._pause()

    def _add_discounted_product(self) -> None:
        # Formulir penambahan produk promo menggunakan @classmethod factory.
        self._clear_screen()
        self._print_header("TAMBAH PRODUK PROMO DISKON")
        try:
            name = self._prompt_non_empty("Nama produk promo")
            original_price = self._prompt_float(
                "Harga normal sebelum diskon (Rp)", 
                min_value=0.0,
            )
            discount_pct = self._prompt_float(
                "Persentase diskom (0 - 100)",
                min_value=0.0,
                max_value=100.0,
            )
            stock = self._prompt_int("Stok awal", min_value=0)
            product = self.service.register_discounted_product(
                name=name,
                original_price=original_price,
                discount_pct=discount_pct,
                stock=stock,
            )
            print(
                f"\n  [OK] Produk promo '{product.name}' ({product.product_id}) "
                f"tersimpan dengan harga akhir {self._format_idr(product.price)}."
            )
        except _InputCancelled:
            print("\n [i] Penambahan produk promo dibatalkan.")
        except ECommerceError as err:
            print(f"\n [ERROR] {err}")
        self._pause()

    def _select_product_menu(self, title: str) -> str | None:
        # Menampilkan daftar produk sebagai menu navigasi dan mengembalikan ID.
        products = self.service.list_products()
        if not products:
            self._clear_screen()
            self._print_header(title)
            print("  [!] Belum ada produk yang terdaftar.")
            self._pause()
            return None

        options = [
            f"{p.product_id} | {p.name} | {self._format_idr(p.price)} | Stok: {p.stock}"
            for p in products
        ]
        options.append("Batal / Kembali")
        idx = self.render_menu(title=title, options=options)
        if idx in (-1, len(products)):
            return None
        return products[idx].product_id

    def _restock_product(self) -> None:
        # Menambah stok produk yang dipilih dari menu.
        product_id = self._select_product_menu("PILIH PRODUK UNTUK RESTOCK")
        if product_id is None:
            return

        product = self.service.get_product(product_id)
        self._clear_screen()
        self._print_header(
            "RESTOCK PRODUK",
            f"{product.product_id} - {product.name} (Stok saat ini: {product.stock})",
        )
        try:
            qty = self._prompt_int("Jumlah tambahan stok", min_value=1)
            updated = self.service.restock_product(product_id, qty)
            print(
                f"\n  [OK] Stok '{updated.name}' kini menjadi {updated.stock} unit."
            )
        except _InputCancelled:
            print("\n  [i] Restock dibatalkan.")
        except ECommerceError as err:
            print(f"\n [ERROR] {err}")
        self._pause()

    def _update_product_price(self) -> None:
        # Mengubah harga produk melalui Setter ter-validasi.
        product_id = self._select_product_menu("PILIH PRODUK UNTUK UBAH HARGA")
        if product_id is None:
            return

        product = self.service.get_product(product_id)
        self._clear_screen()
        self._print_header(
            "UBAH HARGA PRODUK",
            f"{product.product_id} - {product.name} "
            f"(Harga saat ini: {self._format_idr(product.price)})",
        )
        try:
            new_price = self._prompt_float("Harga baru (Rp)", min_value=0.0)
            updated = self.service.update_product_price(product_id, new_price)
            print(
                f"\n  [OK] Harga '{updated.name}' diperbarui menjadi "
                f"{self._format_idr(updated.price)}."
            )
        except _InputCancelled:
            print("\n  [i] Perubahan harga dibatalkan.")
        except ECommerceError as err:
            print(f"\n  [ERROR] {err}")
        self._pause()

    # SUBMENU 2: MANAJEMEN PELANGGAN

    def _menu_customers(self) -> None:
        # Submenu manajemen data pelanggan.
        options = [
            "Lihat Daftar Pelanggan",
            "Daftarkan Pelanggan Baru",
            "Kembali ke Menu Utama",
        ]
        while True:
            choice = self.render_menu(
                title="MANAJEMEN PELANGGAN",
                options=options,
                subtitle=f"Total pelanggan terdaftar: {len(self.service.customers)}",
            )
            if choice in (-1, 2):
                return
            if choice == 0:
                self._view_customers()
            elif choice == 1:
                self._add_customer()

    def _view_customers(self) -> None:
        # Menampilkan tabel seluruh pelanggan.
        self._clear_screen()
        self._print_header("DAFTAR PELANGGAN")
        customers = self.service.list_customers()
        if not customers:
            print("  Belum ada pelanggan terdaftar.")
        else:
            print(f"  {'ID':<10} {'Nama':<24} {'Email':<28}")
            print(" " + "-" * 62)
            for c in customers:
                print(f"  {c.customer_id:<10} {c.name[:24]:<24} {c.email[:28]:<28}")
        self._pause()

    def _add_customer(self) -> None:
        # Formulir pendaftaran pelanggan baru.
        self._clear_screen()
        self._print_header("DAFTARKAN PELANGGAN BARU")
        try:
            name = self._prompt_non_empty("Nama lengkap pelanggan")
            email = self._prompt_email()
            customer = self.service.register_customer(name=name, email=email)
            print(
                f"\n  [OK] Pelanggan '{customer.name}' ({customer.customer_id}) "
                f"berhasil terdaftar."
            )
        except _InputCancelled:
            print("\n  [i] Pendaftaran pelanggan dibatalkan.")
        except ECommerceError as err:
            print(f"\n  [ERROR] {err}")
        self._pause()

    # SUBMENU 3: BUAT PESANAN & CHECKOUT POLIMORFIK

    def _select_customer(self) -> Customer | None:
        # Memilih pelanggan untuk pesanan baru.
        customers = self.service.list_customers()
        if not customers:
            self._clear_screen()
            self._print_header("BUAT PESANAN BARU")
            print("  [!] Belum ada pelanggan terdaftar.")
            print("  Silahkan daftarkan minimal satu pelanggan terlebih dahulu.")
            self._pause()
            return None

        options = [f"{c.customer_id} | {c.name} ({c.email})" for c in customers]
        options.append("Batal / Kembali")
        idx = self.render_menu(title="PILIH PELANGGAN", options=options)
        if idx in (-1, len(customers)):
            return None
        return customers[idx]

    def _flow_create_and_checkout_order(self) -> None:
        # Alur lengkap pembuatan keranjang pesanan hingga checkout.
        if not self.service.list_products():
            self._clear_screen()
            self._print_header("BUAT PESANAN BARU")
            print("  [!] Inventaris produk masih kosong.")
            print("  Silahkan tambahkan produk terlebih dahulu sebelum membuat pesanan.")
            self._pause()
            return

        customer = self._select_customer()
        if customer is None:
            return

        try:
            order = self.service.create_order(customer.customer_id)
        except ECommerceError as err:
            self._clear_screen()
            self._print_header("KESALAHAN PESANAN")
            print(f"  [ERROR] {err}")
            self._pause()
            return

        cart_options = [
            "Tambah Produk ke Keranjang",
            "Hapus Produk dari Keranjang",
            "Lihat Rincian Keranjang",
            "Lanjut ke Pembayaran (Checkout)",
            "Batalkan Pesanan",
        ]

        while True:
            subtotal = order.calculate_subtotal()
            tax = Order.calculate_tax(subtotal, Order.DEFAULT_TAX_RATE)
            total = order.calculate_total()
            summary_lines = [
                f"Order ID : {order.order_id} | Pelanggan: {order.customer.name}",
                f"Item     : {len(order.items)} jenis | "
                f"Subtotal : {self._format_idr(subtotal)} | "
                f"PPN 11%  : {self._format_idr(tax)}",
                f"Total    : {self._format_idr(total)}",
            ]

            choice = self.render_menu(
                title=f"KERANJANG PESANAN ({order.order_id})",
                options=cart_options,
                extra_lines=summary_lines,
            )

            if choice in (-1, 4):
                return
            if choice == 0:
                self._add_item_to_cart(order)
            elif choice == 1:
                self._remove_item_from_cart(order)
            elif choice == 2:
                self._view_cart_details(order)
            elif choice == 3:
                completed = self._checkout_cart(order)
                if completed:
                    return

    def _add_item_to_cart(self, order: Order) -> None:
        # Menambahkan produk dari inventaris ke keranjang pesanan.
        product_id = self._select_product_menu("TAMBAH PRODUK KE KERANJANG")
        if product_id is None:
            return

        product = self.service.get_product(product_id)
        self._clear_screen()
        self._print_header(
            "INPUT KUANTITAS PEMBELIAN",
            f"{product.name} | Harga: {self._format_idr(product.price)} "
            f"| Stok gudang: {product.stock}",
        )
        if product.stock == 0:
            print("  [!] Stok produk ini sedang habis (0 unit).")
            self._pause()
            return

        try:
            qty = self._prompt_int("Jumlah pembelian", min_value=1)
            item = self.service.add_item_to_order(order, product_id, qty)
            print(
                f"\n  [OK] '{item.product.name}' (total qty: {item.quantity}) "
                f"masuk ke keranjang."
            )
        except _InputCancelled:
            print("\n [i] Penambahan item dibatalkan.")
        except ECommerceError as err:
            print(f"\n  [ERROR] {err}")
        self._pause()

    def _remove_item_from_cart(self, order: Order) -> None:
        # Menghapus satu baris produk dari kerannjang pesanan.
        if not order.items:
            self._clear_screen()
            self._print_header("HAPUS ITEM KERANJANG")
            print("  [i] Keranjang masih kosong.")
            self._pause()
            return

        options = [
            f"{item.product.product_id} | {item.product.name} x{item.quantity}"
            for item in order.items
        ]
        options.append("Batal / Kembali")
        idx = self.render_menu(title="PILIH ITEM UNTUK DIHAPUS", options=options)
        if idx in (-1, len(order.items)):
            return

        removed_id = order.items[idx].product.product_id
        removed_name = order.items[idx].product.name
        order.remove_item(removed_id)
        self._clear_screen()
        self._print_header("ITEM DIHAPUS")
        print(f"  [OK] '{removed_name}' dihapus dari keranjang.")
        self._pause()

    def _view_cart_details(self, order: Order) -> None:
        # Menampilkan rincian lengkap item dan estimasi pajak keranjang.
        self._clear_screen()
        self._print_header(f"RINCIAN KERANJANG {order.order_id}")
        if not order.items:
            print("  Keranjang masih kosong.")
        else:
            print(f"  {'Produk':<26} {'QTY:>5'} {'Harga Satuan':>15} {'Subtotal':>15}")
            print(" " + "-" * 63)
            for item in order.items:
                print(
                    f"  {item.product.name[:26]:<26} {item.quantity:>5} "
                    f"{self._format_idr(item.unit_price):>15} "
                    f"{self._format_idr(item.calculate_subtotal()):>15}"
                )
            subtotal = order.calculate_subtotal()
            tax = Order.calculate_tax(subtotal, Order.DEFAULT_TAX_RATE)
            print(" " + "-" * 63)
            print(f"  {'Subtotal':<48} {self._format_idr(subtotal):>15}")
            print(f"  {'PPN (11%)':<48} {self._format_idr(tax):>15}")
            print(f"  {'TOTAL TAGIHAN':<48} {self._format_idr(order.calculate_total()):>15}")
        self._pause()

    def _build_payment_gateway(self, total_due: float) -> PaymentGateway | None:
        # Memilih metode pembayaran dan membuat objek PaymentGateway konkret.
        choice = self.render_menu(
            title="PILIH METODE PEMBAYARAN",
            options=[
                "Kartu Kredit (CreditCardPayment)",
                "Dompet Digital (EWalletPayment)",
                "Kembali ke Keranjang",
            ],
            subtitle=f"Total tagihan: {self._format_idr(total_due)}",
        )
        if choice in (-1, 2):
            return None

        self._clear_screen()
        try:
            if choice == 0:
                self._print_header(
                    "PEMBAYARAN KARTU KREDIT",
                    f"Total tagihan: {self._format_idr(total_due)}",
                )
                card_number = self._prompt_card_number()
                card_holder = self._prompt_non_empty("Nama pemilik kartu")
                limit = self._prompt_float("Limit kartu tersedia (Rp)", min_value=0.0)
                return CreditCardPayment(
                    card_number=card_number,
                    card_holder=card_holder,
                    limit=limit,
                )

            self._print_header(
                "PEMBAYARAN E-WALLET",
                f"Total tagihan: {self._format_idr(total_due)}",
            )
            provider = self._prompt_non_empty("Provider (GoPay/OVO/DANA/ShopeePay)")
            phone = self._prompt_phone_number()
            balance = self._prompt_float("Saldo e-wallet tersedia (Rp)", min_value=0.0)
            return EWalletPayment(
                phone_number=phone,
                provider=provider,
                balance=balance,
            )
        except _InputCancelled:
            print("\n  [i] Pengisian data pembayaran dibatalkan.")
            self._pause()
            return None
        except ValueError as err:
            print(f"\n [ERROR] {err}")
            self._pause()
            return None

    def _checkout_cart(self, order: Order) -> bool:
        # Mengeksekusi checkout aman via OerderService.process_checkout_safe().
        payment = self._build_payment_gateway(order.calculate_total())
        if payment is None:
            return False

        result: dict[str, Any] = self.service.process_checkout_safe(order, payment)

        self._clear_screen()
        if result["success"]:
            receipt = result["receipt"]
            self._print_header("TRANSAKSI BERHASIL (STRUK PEMBAYARAN)")
            print(f"  Order ID   : {receipt['order_id']}")
            print(f"  Pelanggan  : {receipt['customer_name']}")
            print(f"  Metode     : {receipt['gateway']}")
            print(f"  Jumlah Item: {receipt['item_count']} jenis")
            print("-" * 66)
            print(f"  Subtotal   : {self._format_idr(receipt['subtotal'])}")
            print(f"  PPN (11%)  : {self._format_idr(receipt['tax'])}")
            print(f"  TOTAL BAYAR: {self._format_idr(receipt['total'])}")
            print("-" * 66)
            print("  [OK] Stok inventaris diperbarui & transaksi tersimpan ke JSON.")
            self._pause()
            return True

        self._print_header("TRANSAKSI GAGAL")
        print(f"  Kode Error : {result['error_code']}")
        print(f"  Keterangan : {result['message']}")
        print("  [i] Stok produk tidak dikurangi. Anda dapat memperbaiki pesanan/pembayaran.")
        self._pause()
        return False

    # SUBMENU 4 & 5: RIWAYAT PESANAN & LOG AUDIT

    def _view_orders(self) -> None:
        # Menampilkan riwayat seluruh pesanan yang tersimpan.
        self._clear_screen()
        self._print_header("RIWAYAT PESANAN")
        orders = self.service.list_orders()
        if not orders:
            print("  Belum ada transaksi pesanan tersimpan.")
        else:
            for order in orders:
                print(
                    f"  {order.order_id} | Pelanggan: {order.customer.name} | "
                    f"Status: {order.status} | Total: {self._format_idr(order.calculate_total())}"
                )
            for item in order.items:
                print(
                    f"      - {item.product.name} x{item.quantity} "
                    f"@ {self._format_idr(item.unit_price)} "
                    f"= {self._format_idr(item.calculate_subtotal())}"
                )
            print(" " + "-" * 62)
        self._pause()

    def _view_audit_logs(self) -> None:
        # Menampilkan log audit transaksi yang direkam di blok finally.
        self._clear_screen()
        self._print_header("LOG AUDIT TRANSAKSI & SISTEM")
        logs = self.service.get_transaction_logs()
        if not logs:
            print("  Belum ada catatan log pada sesi ini.")
        else:
            for entry in logs:
                code_info = f"  ({entry['error_code']})" if entry["error_code"] else ""
                print(
                    f"  [{entry['timestamp']}] {entry['action']} "
                    f"-> {entry['status']}{code_info}"
                )
                print(f"     {entry['message']}")
        self._pause()