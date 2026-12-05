from datetime import datetime
from typing import Any

from exceptions import (
    DuplicateEntityError,
    ECommerceError,
    EmptyOrderError,
    EntityNotFoundError,
    InsufficientStockError,
    InvalidProductDataError,
    OrderError,
    PaymentFailedError,
)
from storage import DataPersistence

from .base import PaymentGateway
from .domain import Customer, Order, OrderItem, Product

class OrderService:
    # Layanan pemrosesan utama untuk inventaris, pelanggan, dan transaksi

    def __init__(self, persistence: DataPersistence | None = None) -> None:
        # Inisialisasi layanan dan memuat statu tersimpan dari JSON.
        
        self.persistence: DataPersistence = persistence or DataPersistence()
        self.products: dict[str, Product] = {}
        self.customers: dict[str, Customer] = {}
        self.orders: list[Order] = []
        self.transaction_logs: list[dict[str, Any]] = []
        self.last_load_error: str | None = None
        self._is_loading: bool = False
        self._transaction_in_progress: bool = False
        self.load_state()

    # AUDIT LOG & PERSISTENSI DATA

    def _record_log(
            self,
            action: str,
            status: str,
            message: str,
            reference_id: str | None = None,
            error_code: str | None = None,
    ) -> dict[str, Any]:
        # Mencatat satu entri log audit operasi ke memori layanan.
        entry: dict[str, Any] = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "action": action,
            "reference_id": reference_id,
            "status": status,
            "error_code": error_code,
            "message": message,
        }
        self.transaction_logs.append(entry)
        return entry

    def get_transaction_logs(self) -> list[dict[str, Any]]:
        # Mengembalikan salinan daftar log audit transaksi dan sistem.
        return list(self.transaction_logs)

    def load_state(self) -> bool:
        # Memuat produk, pelanggan, dan pesanan dari JSON secara aman.

        self._is_loading = True
        loaded_products: dict[str, Product] = {}
        loaded_customers: dict[str, Customer] = {}
        loaded_orders: list[Order] = []
        load_status = "FAILED"
        log_message = ""
        error_code: str | None = None

        try:
            data = self.persistence.load_data()
            loaded_products = {
                item["product_id"]: Product.from_dict(item)
                for item in data.get("products", [])
            }
            loaded_customers = {
                item["customer_id"]: Customer.from_dict(item)
                for item in data.get("customers", [])
            }
            loaded_orders = [
                Order.from_dict(item, loaded_customers, loaded_products)
                for item in data.get("orders", [])
            ]
        except (ValueError, KeyError, TypeError) as err:
            self.products = {}
            self.customers = {}
            self.orders = []
            self.last_load_error = (f"Data pada '{self.persistence.file_path}' tidak valid: {err}")
            error_code = "STORAGE DATA CORRUPT"
            log_message = self.last_load_error
            return False
        except OSError as arr:
            self.products = {}
            self.customers = {}
            self.orders = []
            self.last_load_error = (f"Gagal membaca berkas '{self.persistence.file_path}': {err}")
            error_code = "STORAGE_IO_ERROR"
            log_message = self.last_load_error
            return False
        else:
            self.products = loaded_products
            self.customers = loaded_customers
            self.orders = loaded_orders
            self.last_load_error = None
            load_status = "SUCCESS"
            log_message = (f"Berhasil memuat {len(self.products)} produk, {len(self.customers)} pelanggan, dan {len(self.orders)} pesanan.")
            return True
        finally:
            self._is_loading = False
            self._record_log(
                action="LOAD_STATE",
                status=load_status,
                message=log_message,
                reference_id=str(self.persistence.file_path),
                error_code=error_code,
            )

    def save_state(self) -> None:
        # Menyimpan seluruh status inventaris, pelanggan, dan pesanan ke JSON.
        
        payload = {
            "products": [product.to_dict() for product in self.products.values()],
            "customers": [customer.to_dict() for customer in self.customers.values()],
            "orders": [order.to_dict() for order in self.orders],
        }
        try:
            self.persistence.save_data(payload)
        except OSError as err:
            raise ECommerceError(
                message=f"Gagal menyimpan data ke '{self.persistence.file_path}': {err}",
                error_code="STORAGE_WRITE_ERROR",
            )

    @staticmethod
    def _generate_next_id(prefix: str, existing_ids: list[str]) -> str:
        # Menghasilkan kode ID berurutan berikutnya
        max_num = 0
        expected_prefix = f"{prefix}-"
        for entity_id in existing_ids:
            if entity_id.startswith(expected_prefix):
                suffix = entity_id[len(expected_prefix) :]
                if suffix.isdigit():
                    max_num = max(max_num, int(suffix))
        return f"{prefix}-{max_num + 1:03d}"

    def generate_product_id(self) -> str:
        # Menghasilkan ID produk unik berikutnya.
        return self._generate_next_id("PRD", list(self.products.keys()))

    def generate_customer_id(self) -> str:
        # Menghasilkan ID pelannggan unik berikutnya.
        return self._generate_next_id("CUST", list(self.customers.keys()))

    def generate_order_id(self) -> str:
        # Menghasilkan ID pesanan unik berikutnya.
        existing = [order.order_id for order in self.orders]
        return self._generate_next_id("ORD", existing)

    # MANAJEMEN INVENTARIS PRODUK

    def register_product(
            self,
            name: str,
            price: float,
            stock: int,
            product_id: str | None = None,
    ) -> Product:
        # Mendaftarkan produk reguler baru ke inventaris lalu menyimpannya.

        resolved_id = (product_id.strip() if product_id else self.generate_product_id())
        if resolved_id in self.products:
            raise DuplicateEntityError("Produk", resolved_id)
        if price < 0:
            raise InvalidProductDataError("price", "Harga produk tidak boleh bernilai negatif.")
        if stock < 0:
            raise InvalidProductDataError("stock", "Stok produk tidak boleh bernilai negatif.")

        product = Product(
            product_id=resolved_id,
            name=name,
            price=price,
            stock=stock,
        )
        self.products[product.product_id] = product
        self.save_state()
        return product

    def register_discounted_product(
            self,
            name: str,
            original_price: float,
            discount_pct: float,
            stock: int,
            product_id: str | None = None,
    ) -> Product:
        # Mendaftarkan produk promo menggunakan @classmethod factory Product.
        
        resolved_id = (product_id.strip() if product_id else self.generate_product_id())
        if resolved_id in self.products:
            raise DuplicateEntityError("Produk", resolved_id)
        if original_price < 0:
            raise InvalidProductDataError("original_price", "Harga asli tidak boleh bernilai negatif.")
        if not (0 <= discount_pct <= 100):
            raise InvalidProductDataError("discount_pct","Persentase diskon harus berada di antara 0 hingga 100.")
        if stock < 0:
            raise InvalidProductDataError("stock", "Stok produk tidak boleh bernilai negatif.")

        try:
            product = Product.create_discounted_product(
                product_id=resolved_id,
                name=name,
                original_price=original_price,
                discount_pct=discount_pct,
                stock=stock,
            )
        except (ValueError, TypeError) as err:
            raise InvalidProductDataError("product", str(err)) from err
        
        self.products[product.product_id] = product
        self.save_state()
        return product

    def get_product(self, product_id: str) -> Product:
        # Mengambil objek Product berdasarkan ID atau melempar eksepsi.
        
        product = self.products.get(product_id.strip())
        if product is None:
            raise EntityNotFoundError("Produk", product_id)
        return product

    def list_products(self) -> list[Product]:
        # Mengembalikan daftar seluruh produk yang tersedia di inventaris.
        return list(self.products.values())

    def restock_product(self, product_id: str, quantity: int) -> Product:
        # Menambah stok produk di inventaris lalu menyimpannya.
        product = self.get_product(product_id)
        if quantity <= 0:
            raise InvalidProductDataError("quantity", "Jumlah penambahan stok harus lebih dari 0.")
        
        try:
            product.add_stock(quantity)
        except (ValueError, TypeError) as err:
            raise InvalidProductDataError("quantity", str(err)) from err
        
        self.save_state()
        return product

    def update_product_price(self, product_id: str, new_price: float) -> Product:
        # Memperbarui harga produk melalui Setter tervalidasi.
        product = self.get_product(product_id)
        if new_price < 0:
            raise InvalidProductDataError("price", "Harga produk tidak boleh bernilai negatif.")
        
        try:
            product.price = new_price
        except (ValueError, TypeError) as err:
            raise InvalidProductDataError("price", str(err)) from err
        
        self.save_state()
        return product

    # MANAJEMEN PELANGGAN

    def register_customer(
            self,
            name: str,
            email: str,
            customer_id: str | None = None,
    ) -> Customer:
        # Mendaftarkan pelanggan baru lalu menyimpannya ke JSON.
        resolved_id = (customer_id.strip() if customer_id else self.generate_customer_id())
        if resolved_id in self.customers:
            raise DuplicateEntityError("Pelanggan", resolved_id)

        try:
            customer = Customer(customer_id=resolved_id, name=name, email=email)
        except(ValueError, TypeError) as err:
            raise ECommerceError(
                message=f"Data pelanggan tidak valid: {err}",
                error_code="CUST_INVALID_DATA",
            ) from err
        
        self.customers[customer.customer_id] = customer
        self.save_state()
        return customer

    def get_customer(self, customer_id: str) -> Customer:
        # Mengambil objek Customer berdasarkan ID atau melempar eksepsi.
        customer = self.customers.get(customer_id.strip())
        if customer is None:
            raise EntityNotFoundError("Pelanggan", customer_id)
        return customer

    def list_customers(self) -> list[Customer]:
        # Mengembalikan daftar seluruh pelanggan terdaftar.
        return list(self.customers.values())

    # ALUR PEMROSESAN PESANAN & CHECKOUT

    def create_order(
            self,
            customer_id: str,
            order_id: str | None = None,
    ) -> Order:
        # Membuat draft pesanan baru (status PENDING) untuk pelanggan.
        customer = self.get_customer(customer_id)
        resolved_id = order_id.strip() if order_id else self.generate_order_id()

        if any(existing.order_id == resolved_id for existing in self.orders):
            raise DuplicateEntityError("Pesanan", resolved_id)

        return Order(order_id=resolved_id, customer=customer)

    def add_item_to_order(
            self,
            order: Order,
            product_id: str,
            quantity: int,
    ) -> OrderItem:
        # Menambahkan produk ke keranjang pesanan dengan verifikasi stok.

        if order.status == "PAID":
            raise OrderError(f"Pesanan '{order.order_id}' sudah dibayar dan tidak dapat diubah.")
        if quantity <= 0:
            raise InvalidProductDataError("quantity", "Kuantitas pembelian harus lebih dari 0.")

        product = self.get_product(product_id)

        existing_qty = sum(
            item.quantity
            for item in order.items
            if item.product.product_id == product.product_id
        )
        total_requested = existing_qty + quantity

        if total_requested > product.stock:
            raise InsufficientStockError(
                product_name=product.name,
                available=product.stock,
                requested=total_requested,
            )

        return order.add_item(product=product, quantity=quantity)

    def get_order(self, order_id: str) -> Order:
        # Mencari pesanan tersimpan berdasarkan order_id.
        target = order_id.strip()
        for order in self.orders:
            if order.order_id == target:
                return order
        raise EntityNotFoundError("Pesanan", order_id)

    def list_orders(self) -> list[Order]:
        # Mengembalikan daftar seluruh riwayat pesanan.
        return list(self.orders)

    def checkout_order(
            self,
            order: Order,
            payment: PaymentGateway,
    ) -> bool:
        """Menjalankan alur transaksi checkout lengkap secara terkoordinasi.

        Tahapan alur bisnis:
        1. Memastikan pesanan belum berstatus PAID dan tidak kosong.
        2. Memvalidasi kecukupan stok seluruh item secara menyeluruh.
        3. Mengeksekusi pembayaran secara polimorfik via PaymentGateway.
        4. Mengurangi stok inventaris, memperbarui status PAID, dan menyimpan.
        """
        if order.status == "PAID":
            raise OrderError(f"Pesanan '{order.order_id}' sudah pernah dibayar sebelumnya.")
        if not order.items:
            raise EmptyOrderError(order.order_id)

        for item in order.items:
            if item.quantity > item.product.stock:
                raise InsufficientStockError(
                    product_name=item.product.name,
                    available=item.product.stock,
                    requested=item.quantity,
                )

        total_amount = order.calculate_total()
        payment_approved = payment.process_payment(total_amount)

        if not payment_approved:
            order.status = "FAILED"
            raise PaymentFailedError(gateway_name=payment.gateway_name, amount=total_amount)

        for item in order.items:
            item.product.reduce_stock(item.quantity)

        order.status = "PAID"
        if order not in self.orders:
            self.orders.append(order)

        self.save_state()
        return True

    def process_checkout_safe(
            self,
            order: Order,
            payment: PaymentGateway,
    ) -> dict[str, Any]:
        # Menjalankan checkout terproteksi penuh dengan blok `try-except-else-finally`.

        self._transaction_in_progress = True
        result: dict[str, Any] = {
            "success": False,
            "order_id": order.order_id,
            "status": order.status,
            "error_code": None,
            "message": "",
            "receipt": None,
        }
        log_status = "FAILED"

        try:
            self.checkout_order(order, payment)
        except EmptyOrderError as err:
            result["error_code"] = err.error_code
            result["message"] = str(err)
            result["status"] = order.status
        except InsufficientStockError as err:
            result["error_code"] = err.error_code
            result["message"] = str(err)
            result["status"] = order.status
            result["details"] = {
                "product_name": err.product_name,
                "available": err.available,
                "requested": err.requested,
            }
        except PaymentFailedError as err:
            result["error_code"] = err.error_code
            result["message"] = str(err)
            result["status"] = order.status
            result["details"] = {
                "gateway_name": err.gateway_name,
                "amount": err.amount,
                "reason": err.reason,
            }
        except ECommerceError as err:
            result["error_code"] = err.error_code
            result["message"] = str(err)
            result["status"] = order.status
        except Exception as err:
            result["error_code"] = "UNEXPECTED_ERR"
            result["message"] = (f"Terjadi kesalahan tak terduga saat checkout: {err}")
            result["status"] = order.status
        else:
            subtotal = order.calculate_subtotal()
            tax = Order.calculate_tax(subtotal, Order.DEFAULT_TAX_RATE)
            total = order.calculate_total()
            log_status = "SUCCESS"
            result["success"] = True
            result["status"] = order.status
            result["message"] = (f"Pesanan '{order.order_id}' berhasil dibayar melalui {payment.gateway_name}.")
            result["receipt"] = {
                "order_id": order.order_id,
                "customer_name": order.customer.name,
                "gateway": payment.gateway_name,
                "item_count": len(order.items),
                "subtotal": subtotal,
                "tax": tax,
                "total": total,
            }
        finally:
            self._transaction_in_progress = False
            self._record_log(
                action="CHECKOUT",
                status=log_status,
                message=result["message"],
                reference_id=order.order_id,
                error_code=result["error_code"],
            )
        return result