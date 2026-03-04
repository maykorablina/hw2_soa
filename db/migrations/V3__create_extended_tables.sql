-- ENUM тип для типа скидки
CREATE TYPE discount_type_enum AS ENUM ('PERCENTAGE', 'FIXED_AMOUNT');

-- Таблица promo_codes
CREATE TABLE promo_codes (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    code                VARCHAR(20)     NOT NULL UNIQUE,
    discount_type       discount_type_enum NOT NULL,
    discount_value      DECIMAL(12, 2)  NOT NULL,
    min_order_amount    DECIMAL(12, 2),
    max_uses            INTEGER,
    current_uses        INTEGER         NOT NULL DEFAULT 0,
    valid_from          TIMESTAMP WITH TIME ZONE,
    valid_until         TIMESTAMP WITH TIME ZONE,
    active              BOOLEAN         NOT NULL DEFAULT true
);

-- Таблица order_items
CREATE TABLE order_items (
    id              UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id        UUID            NOT NULL,
    product_id      UUID            NOT NULL,
    quantity        INTEGER         NOT NULL CHECK (quantity > 0),
    price_at_order  DECIMAL(12, 2)  NOT NULL,

    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT
);

-- Индекс для быстрого поиска позиций заказа
CREATE INDEX idx_order_items_order_id ON order_items (order_id);

-- ENUM тип для типа операции
CREATE TYPE operation_type_enum AS ENUM ('CREATE_ORDER', 'UPDATE_ORDER');

-- Таблица user_operations (используется для rate limiter)
CREATE TABLE user_operations (
    id              UUID                PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID                NOT NULL,
    operation_type  operation_type_enum NOT NULL,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Индекс для быстрого поиска операций пользователя (полезно для rate limiter)
CREATE INDEX idx_user_operations_user_id_created_at ON user_operations (user_id, created_at);

-- Добавляем внешний ключ для promo_code_id в таблицу orders
ALTER TABLE orders
    ADD CONSTRAINT fk_orders_promo_code
    FOREIGN KEY (promo_code_id) REFERENCES promo_codes(id) ON DELETE SET NULL;
