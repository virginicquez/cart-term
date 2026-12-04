class ECommerceError(Exception):
    # Kelas induk seluruh eksepsi domain pada aplikasi CartTerm.

    def __init__(self, message: str, error_code: str = "ECOM_ERR") -> None:
        self.message: str = message
        self.error_code: str = error_code
        super().__init__(f"[{self.error_code}] {self.message}")

class InventoryError(ECommerceError):
    # Kategori eksepsi terkait pengelolaan stok dan data produk.
    def __init__(self, message: str, error_code: str = "INV_ERR") -> None:
        super().__init__(message=message, error_code=error_code)

class OrderError(ECommerceError):
    # Kategori eksepsi terkait pemrosesan pesanan dan pembayaran.

    def __init__(self, message: str, error_code: str = "ORD_ERR") -> None:
        super().__init__(message=message, error_code=error_code)

class EntityError(ECommerceError):
    # Kategori eksepsi terkait keberadaan dan keunikan entitas.

    def __init__(self, message: str, error_code: str = "ENT_ERR") -> None:
        super().__init__(message=message, error_code=error_code)

class InsufficientStockError(InventoryError):
    # Dipicu ketika stok produk tidak mencukupi jumlah permintaan pesanan.

    def __init__(
            self,
            product_name: str,
            available: int,
            requested: int,
    ) -> None:
        self.product_name: str = product_name
        self.available: int = available
        self.requested: int = requested
        message = (
            f"Stok produk '{product_name}' tidak mencukupi "
            f"(tersedia: {available}, diminta: {requested})."
        )
        super().__init__(message=message, error_code="INV_OUT_OF_STOCK")

class InvalidProductDataError(InventoryError):
    # Dipicu ketika atribut produk melanggar aturan validasi bisnis.

    def __init__(self, field_name: str, reason: str) -> None:
        self.field_name: str = field_name
        self.reason: str = reason
        message = f"Data produk tidak valid pada '{field_name}': {reason}"
        super().__init__(message=message, error_code="INV_INVALID_DATA")

class EmptyOrderError(OrderError):
    # Dipicu ketika mencoba memproses checkout pada pesanan tanpa item.

    def __init__(self, order_id: str) -> None:
        self.order_id: str = order_id
        message = (
            f"Pesanan '{order_id}' tidak dapat diproses karena keranjang masih kosong."
        )
        super().__init__(message=message, error_code="ORD_EMPRTY")

class PaymentFailedError(OrderError):
    # Dipicu ketika PaymentGateway menolak transaksi pembayaran.

    def __init__(
            self,
            gateway_name: str,
            amount: float,
            reason: str = "Limit atau saldo tidak mencukupi",
    ) -> None:
        self.gateway_name: str = gateway_name
        self.amount: float = amount
        self.reason: str = reason
        message = (f"Pembayaran melalui '{gateway_name}' sebesar Rp{amount:.2f} gagal: {reason}")
        super().__init__(message=message, error_code="ORD_PAYMENT_FAILED")

class EntityNotFoundError(EntityError):
    # Dipicu ketika entitas (produk/pelanggan/pesanan) tidak ditemukan.

    def __init__(self, entity_type: str, entity_id: str) -> None:
        self.entity_type: str = entity_type
        self.entity_id: str = entity_id
        message = f"{entity_type} dengan ID '{entity_id}' tidak ditemukan."
        super().__init__(message=message, error_code="ENT_NOT_FOUND")

class DuplicateEntityError(EntityError):
    # Dipicu ketika mencoba mendaftarkan entitas dengan ID yang sudah ada.

    def __init__(self, entity_type: str, entity_id: str) -> None:
        self.entity_type: str = entity_type
        self.entity_id: str = entity_id
        message = f"{entity_type} dengan ID '{entity_id}' sudah terdaftar."
        super().__init__(message=message, error_code="ENT_DUPLICATE")