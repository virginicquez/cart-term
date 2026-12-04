from typing import Any, Self, override
from .base import PaymentGateway

class CreditCardPayment(PaymentGateway):
    # Implementasi metode pembayaran menggunakan kartu kredit.

    def __init__(
            self,
            card_number: str,
            card_holder: str,
            limit: float,
            gateway_name: str = "Credit Card Gateway",
    ) -> None:
        super().__init__(gateway_name=gateway_name)

        cleaned_number = card_number.replace("-", "").replace(" ", "")
        if not cleaned_number.isdigit() or len(cleaned_number) != 16:
            raise ValueError("Nomor kartu kredit harus terdiri dari 16 digit angka.")
        if not card_holder or not card_holder.strip():
            raise ValueError("Nama pemilik kartu tidak boleh kosong.")
        if limit < 0:
            raise ValueError("Limit kartu kredit tidak boleh bernilai negatif.")

        self.card_number: str = cleaned_number
        self.card_holder: str = card_holder.strip()
        self.limit: float = float(limit)

    @property
    def masked_card_number(self) -> str:
        # Mengembalikan nomor kartu tersamarkan untuk tampilan terminal.
        return f"****-****-****-{self.card_number[-4:]}"

    @override
    def process_payment(self, amount: float) -> bool:
        # Memproses pembayaran kartu kredit terhadap sisa limit tersedia.
        if amount <= 0 or amount > self.limit:
            return False
        self.limit -= amount
        return True

class EWalletPayment(PaymentGateway):
    # Implementasi metode pembayaran menggunakan e-wallet.

    def __init__(
            self,
            phone_number: str,
            provider: str,
            balance: float,
    ) -> None:
        if not provider or not provider.strip():
            raise ValueError("Nama provider e-wallet tidak boleh kosong.")

        super().__init__(gateway_name=f"E-Wallet ({provider.strip()})")

        cleaned_phone = (
            phone_number.replace("-", "").replace(" ", "").lstrip("+")
        )
        if not cleaned_phone.isdigit() or not (10 <= len(cleaned_phone) <= 15):
            raise ValueError("Nomor telepon e-wallet harus berupa 10 hingga 15 digit angka.")
        if balance < 0:
            raise ValueError("Saldo e-wallet tidak boleh bernilai negatif.")

        self.phone_number: str = cleaned_phone
        self.provider: str = provider.strip()
        self.__balance: float = float(balance)

    @property
    def balance(self) -> float:
        # Mengambil informasi sisa saldo e-wallet secara aman (Getter).
        return self.__balance

    @balance.setter
    def balance(self, value: float) -> None:
        # Memperbarui saldo e-wallet dengan validasi anti-negatif (Setter).
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Saldo e-wallet harus berupa angka (int atau float).")
        if value < 0:
            raise ValueError("Saldo e-wallet tidak boleh bernilai negatif.")
        self.__balance = float(value)

    @override
    def process_payment(self, amount: float) -> bool:
        # Memproses pembayaran e-wallet dengan memeriksa kecukupan saldo.
        if amount <= 0 or amount > self.__balance:
            return False
        self.__balance -= amount
        return True

    def __repr__(self) -> str:
        return(
            f"EWalletPayment(provider={self.provider}, "
            f"phone={self.phone_number!r}, balance={self.__balance:.2f})"
        )

class Product:
    # Representasi produk di dalam inventaris CartTerm.

    def __init__(
            self,
            product_id: str,
            name: str,
            price: float,
            stock: int,
    ) -> None:
        if not product_id or not product_id.strip():
            raise ValueError("ID produk tidak boleh kosong.")
        if not name or not name.strip():
            raise ValueError("Nama produk tidak boleh kosong.")

        self.product_id: str = product_id.strip()
        self.name: str = name.strip()
        self.__price: float = 0.0
        self.__stock: int = 0
        self.price = price
        self.stock = stock

    @classmethod
    def create_discounted_product(
        cls,
        product_id: str,
        name: str,
        original_price: float,
        discount_pct: float,
        stock: int,
    ) -> Self:
        if isinstance(original_price, bool) or not isinstance(original_price, (int, float)):
            raise TypeError("Harga asli harus berupa angka (int atau float).")
        if original_price < 0:
            raise ValueError("Harga asli tidak boleh bernilai negatif.")
        if isinstance(discount_pct, bool) or not isinstance(discount_pct, (int, float)):
            raise TypeError("Persentase diskon harus berupa angka (int atau float).")
        if not (0 <= discount_pct <= 100):
            raise ValueError("Persentase diskon harus berada di antara 0 hingga 100.")

        discounted_price = round(float(original_price) * (1 - float(discount_pct) / 100), 2)
        return cls(
            product_id=product_id,
            name=name,
            price=discounted_price,
            stock=stock,
        )

    @property
    def price(self) -> float:
        # Mengambil harga satuan produk secara aman (Getter).
        return self.__price

    @price.setter
    def price(self, value: float) -> None:
        # Mengatur harga produk dengan validasi tipe dan nilai non-negatif.
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Harga produk harus berupa angka (int atau float).")
        if value < 0:
            raise ValueError("Harga produk tidak boleh bernilai negatif.")
        self.__price = float(value)

    @property
    def stock(self) -> int:
        # Mengambil jumlah stok produk secara aman (Getter).
        return self.__stock

    @stock.setter
    def stock(self, value: int) -> None:
        # Mengatur jumlah stok produk dengan validasi bilangan bulat non-negatif.
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError("Stok produk harus berupa bilangan bulat (int).")
        if value < 0:
            raise ValueError("Stok produk tidak boleh bernilai negatif.")
        self.__stock = value

    def add_stock(self, quantity: int) -> None:
        # Menambahkan stok produk (restock) ke inventaris.
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise TypeError("Jumlah penambahan stok harus berupa bilangan bulat.")
        if quantity <= 0:
            raise ValueError("Jumlah penambahan stok harus lebih dari 0.")
        self.__stock += quantity

    def reduce_stock(self, quantity: int) -> None:
        # Mengurangi jumlah stok produk sesuai kuantitas pembelian.
        if quantity <= 0:
            raise ValueError("Jumlah pengurangan stok harus lebih dari 0.")
        if quantity > self.stock:
            raise ValueError(
                f"Stok '{self.name}' tidak mencukupi"
                f"(tersedia: {self.stock}, diminta: {quantity})."
            )
        self.stock -= quantity

    def to_dict(self) -> dict[str, Any]:
        # Serialisasi status objek Product ke dictionary siap-JSON.
        return {
            "product_id": self.product_id,
            "name": self.name,
            "price": self.__price,
            "stock": self.__stock,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        # Deserialisasi dictionary JSON menjadi objek Product.
        return cls(
            product_id=str(data["product_id"]),
            name=str(data["name"]),
            price=float(data["price"]),
            stock=int(data["stock"]),
        )

    def __repr__(self) -> str:
        return(
            f"Product(id={self.product_id!r}, name={self.name!r}, "
            f"price={self.price:.2f}, stock={self.stock})"
        )

class Customer:
    # Representasi pelangga CartTerm yang hidup independen dari Order.

    def __init__(self, customer_id: str, name: str, email: str) -> None:
        if not customer_id or not customer_id.strip():
            raise ValueError("ID pelanggan tidak boleh kosong.")
        if not name or not name.strip():
            raise ValueError("Nama pelanggan tidak boleh kosong.")
        if not email or "@" not in email.strip():
            raise ValueError("Format email pelanggan tidak valid.")

        self.customer_id: str = customer_id.strip()
        self.name: str = name.strip()
        self.email: str = email.strip()

    def to_dict(self) -> dict[str, Any]:
        # Serialisasi data Customer ke dictionary siap-JSON.
        return {
            "customer_id": self.customer_id,
            "name": self.name,
            "email": self.email,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        # Deserialisasi dictionary JSON menjadi objek Customer.
        return cls(
            customer_id=str(data["customer_id"]),
            name=str(data["name"]),
            email=str(data["email"]),
        )

    def __repr__(self) -> str:
        return (
            f"Customer(id={self.customer_id!r}, "
            f"name={self.name!r}, email={self.email!r})"
        )

class OrderItem:
    # Rincian satu baris barang dalam pesanan.

    def __init__(
            self,
            product: Product,
            quantity: int,
            unit_price: float | None = None,
    ) -> None:
        if not isinstance(product, Product):
            raise TypeError("Parameter product harus berupa instance Product.")
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise TypeError("Kuantitas item pesanan harus berupa bilangan bulat.")
        if quantity <= 0:
            raise ValueError("Kuantitas item pesanan harus lebih dari 0.")

        if unit_price is None:
            resolved_price = product.price
        else:
            if isinstance(unit_price, bool) or not isinstance(unit_price, (int, float)):
                raise TypeError("Harga satuan item harus berupa angka.")
            if unit_price < 0:
                raise ValueError("Harga satuan item tidak boleh negatif.")
            resolved_price = float(unit_price)

        self.product: Product = product
        self.quantity: int = quantity
        self.unit_price: float = resolved_price

    def calculate_subtotal(self) -> float:
        return self.unit_price * self.quantity

    def to_dict(self) -> dict[str, Any]:
        # Serialisasi OrderItem ke dictionary siap-JSON.
        return {
            "product_id": self.product.product_id,
            "product_name": self.product.name,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
            "subtotal": self.calculate_subtotal(),
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        products: dict[str, Product],
    ) -> Self:
        # Deserialisasi dictionary JSON ke OrderItem dengan menautkan Product.
        product_id = str(data["product_id"])
        if product_id not in products:
            raise KeyError(f"Produk dengan ID '{product_id}' tidak ditemukan saat memuat item.")
        return cls(
            product=products[product_id],
            quantity=int(data["quantity"]),
            unit_price=float(data["unit_price"]),
        )

    def __repr__(self) -> str:
        return(
            f"OrderItem(product={self.product.name!r}, "
            f"qty={self.quantity}, unit_price={self.unit_price:.2f})"
        )

class Order:
    # Entitas pesanan utama yang menggabungkan Composition dan Aggregation

    DEFAULT_TAX_RATE: float = 0.11

    def __init__(self, order_id: str, customer: Customer) -> None:
        if not order_id or not order_id.strip():
            raise ValueError("ID pesanan tidak boleh kosong.")
        if not isinstance(customer, Customer):
            raise TypeError("Parameter customer harus berupa instance Customer.")

        self.order_id: str = order_id.strip()
        self.customer: Customer = customer
        self.items: list[OrderItem] = []
        self.status: str = "PENDING"

    @staticmethod
    def calculate_tax(amount: float, rate: float = 0.11) -> float:
        # Menghitung nominal pajak dari suatu jumlah transaksi.

        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise TypeError("Nominal transaksi harus berupa angka.")
        if amount < 0:
            raise ValueError("Nominal transaksi tidak boleh bernilai negatif.")
        if isinstance(rate, bool) or not isinstance(rate, (int, float)):
            raise TypeError("Tarif pajak harus berupa angka desimal.")
        if not (0.0 <= rate <= 1.0):
            raise ValueError("Tarif pajak harus berada di antara 0.0 hingga 1.0.")

        return round(float(amount) * float(rate), 2)

    def add_item(self, product: Product, quantity: int) -> OrderItem:
        # Menambahkan produk ke pesanan dengan membuat OrderItem secara internal.

        if not isinstance(product, Product):
            raise TypeError("Parameter product harus berupa instance Product.")
        if quantity <= 0:
            raise ValueError("Kuantitas pembelian harus lebih dari 0.")

        for existing_item in self.items:
            if existing_item.product.product_id == product.product_id:
                existing_item.quantity += quantity
                return existing_item

        new_item = OrderItem(product=product, quantity=quantity)
        self.items.append(new_item)
        return new_item

    def remove_item(self, product_id: str) -> bool:
        # Menghapus baris item berdasarkan produc_id dari daftar pesanan.

        for index, item in enumerate(self.items):
            if item.product.product_id == product_id:
                del self.items[index]
                return True
        return False

    def calculate_subtotal(self) -> float:
        # Menghitung total nilai seluruh OrderItem sebelum pajak.
        return sum(item.calculate_subtotal() for item in self.items)

    def calculate_total(self, tax_rate: float | None = None) -> float:
        # Menghitung total tagihan pesanan termasuk pajak (PPN).
        rate = self.DEFAULT_TAX_RATE if tax_rate is None else tax_rate
        subtotal = self.calculate_subtotal()
        tax = self.calculate_tax(subtotal, rate)
        return round(subtotal + tax, 2)

    def to_dict(self) -> dict[str, Any]:
        # Serialisasi Order beserta seluruh OrderItem ke dictionary siap-JSON.
        subtotal = self.calculate_subtotal()
        tax = self.calculate_tax(subtotal, self.DEFAULT_TAX_RATE)
        return {
            "order_id": self.order_id,
            "customer_id": self.customer.customer_id,
            "status": self.status,
            "items": [item.to_dict() for item in self.items],
            "subtotal": subtotal,
            "tax": tax,
            "total": self.calculate_total(),
        }

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
        customers: dict[str, Customer],
        products: dict[str, Product],
    ) -> Self:
        # Deserialisasi dictionary JSON ke Order dengan relasi utuh.
        customer_id = str(data["customer_id"])
        if customer_id not in customers:
            raise KeyError(
                f"Pelanggan dengan ID '{customer_id}' tidak ditemukan "
                f"saat memuat pesanan '{data.get('order_id')}'."
            )

        order = cls(
            order_id=str(data["order_id"]),
            customer=customers[customer_id],
        )
        order.status = str(data.get("status", "PENDING"))

        for item_data in data.get("items", []):
            item = OrderItem.from_dict(item_data, products)
            order.items.append(item)

        return order

    def __repr__(self) -> str:
        return(
            f"Order(id={self.order_id!r}, customer={self.customer.name!r}, "
            f"items={len(self.items)}, status={self.status!r},"
            f"total={self.calculate_total():.2f})"
        )