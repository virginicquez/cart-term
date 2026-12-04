from abc import ABC, abstractmethod

class PaymentGateway(ABC):
    # Kelas induk abstrak yang mendefinisikan kontrak pembayaran.
    def __init__(self, gateway_name: str) -> None:
        # Inisialisasi identitas dasar payment gateway.
        if not gateway_name or not gateway_name.strip():
            raise ValueError("Nama payment gateway tidak boleh kosong.")
        self.gateway_name: str = gateway_name.strip()

    @abstractmethod
    def process_payment(self, amount: float) -> bool:
        # Memproses pembayaran sesuai nominal yang diberikan.
        raise NotImplementedError

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(gateway_name={self.gateway_name!r})"