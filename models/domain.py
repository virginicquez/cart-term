from typing import override
from .base import PaymentGateway

class CreditCardPayment(PaymentGateway):
    # Implementasi metode pembayaran menggunakan kartu kredit.

    def __init__(
        self,
        card_number: str, # Nomor kartu 16 digit (bisa menggunakan spasi atau strip).
        card_holder: str, # Nama pemilik kartu.
        limit: float, # Batas kredit tersedia.
        gateway_name: str = "Credit Card Gateway", # Nama penyedia layanan kartu kredit.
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
        phone_number: str, # Nomor ponsel terdaftar (10-15 digit).
        provider: str, # Nama penyedia e-wallet.
        balance: float, # Saldo awal dompet digital.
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
        # Mengambil informasi sisa salso e-wallet secara aman.
        return self.__balance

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