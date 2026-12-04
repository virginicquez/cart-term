# Class Diagram — CartTerm (Opsi B: E-Commerce)

Diagram arsitektur awal untuk sistem **CartTerm** (Python 3.12+).

```mermaid
classDiagram
    %% ===== ABSTRAKSI & PEWARISAN =====
    class PaymentGateway {
        <<abstract>>
        +str gateway_name
        +process_payment(amount: float)* bool
    }

    class CreditCardPayment {
        +str card_number
        +str card_holder
        +float limit
        +process_payment(amount: float) bool
    }

    class EWalletPayment {
        +str phone_number
        +str provider
        -float __balance
        +process_payment(amount: float) bool
    }

    PaymentGateway <|-- CreditCardPayment : Inheritance
    PaymentGateway <|-- EWalletPayment : Inheritance

    %% ===== DOMAIN ENTITIES =====
    class Product {
        +str product_id
        +str name
        -float __price
        -int __stock
        +price() float
        +price(value: float) void
        +stock() int
        +stock(value: int) void
        +reduce_stock(qty: int) void
        +create_discounted_product(cls, id, name, price, discount_pct, stock)$ Product
        +to_dict() dict
    }

    class Customer {
        +str customer_id
        +str name
        +str email
        +to_dict() dict
    }

    class OrderItem {
        +Product product
        +int quantity
        +float unit_price
        +calculate_subtotal() float
        +to_dict() dict
    }

    class Order {
        +str order_id
        +Customer customer
        +list~OrderItem~ items
        +str status
        +add_item(product: Product, quantity: int) void
        +calculate_subtotal() float
        +calculate_total() float
        +calculate_tax(amount: float, rate: float)$ float
        +to_dict() dict
    }

    %% ===== RELASI ANTAROBJEK =====
    Order *-- "1..*" OrderItem : Composition (buat internal)
    Order o-- "1" Customer : Aggregation (referensi luar)
    OrderItem o-- "1" Product : Aggregation (referensi luar)

    %% ===== SERVICE & PERSISTENCE =====
    class OrderService {
        +dict~str, Product~ products
        +dict~str, Customer~ customers
        +list~Order~ orders
        +checkout_order(order: Order, payment: PaymentGateway) bool
    }

    class DataPersistence {
        +Path file_path
        +save_data(data: dict) void
        +load_data() dict
    }

    OrderService ..> Order : orchestrates
    OrderService ..> PaymentGateway : uses (polymorphism)
    OrderService ..> DataPersistence : persists via

    %% ===== PRESENTATION LAYER (TUI) =====
    class TerminalUI {
        +OrderService service
        +int selected_index
        +read_key() str
        +render_menu(title: str, options: list~str~) int
        +run() void
    }

    TerminalUI ..> OrderService : triggers actions
```
