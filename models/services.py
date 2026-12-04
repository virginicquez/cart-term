from exceptions import (
    DuplicateEntityError,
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
        self.load_state()

    # PERSISTENSI & UTILITAS ID

    def load_state(self) -> None:
        # Memuat ulang produk, pelanggan, dan pesanan dari berkas JSON.
        data = self.persistence.load_data()

        self.products = {
            item["product_id"]: Product.from_dict(item)
            for item in data.get("products", [])
        }
        self.customers = {
            item["customer_id"]: Customer.from_dict(item)
            for item in data.get("customers", [])
        }
        self.orders = [
            Order.from_dict(item, self.customers, self.products)
            for item in data.get("orders", [])
        ]

    def save_state(self) -> None:
        # Menyimpan seluruh status inventaris, pelanggan, dan pesanan ke JSON.
        
        payload = {
            "products": [product.to_dict() for product in self.products.values()],
            "customers": [customer.to_dict() for customer in self.customers.values()],
            "orders": [order.to_dict() for order in self.orders],
        }
        self.persistence.save_data(payload)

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

        product = Product.create_discounted_product(
            product_id=resolved_id,
            name=name,
            original_price=original_price,
            discount_pct=discount_pct,
            stock=stock,
        )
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
        product.add_stock(quantity)
        self.save_state()
        return product

    def update_product_price(self, product_id: str, new_price: float) -> Product:
        # Memperbarui harga produk melalui Setter tervalidasi.
        product = self.get_product(product_id)
        if new_price < 0:
            raise InvalidProductDataError("price", "Harga produk tidak boleh bernilai negatif.")
        product.price = new_price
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

        customer = Customer(customer_id=resolved_id, name=name, email=email)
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