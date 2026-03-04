-- ENUM тип для статусов заказов
CREATE TYPE order_status AS ENUM (
    'CREATED',
    'PAYMENT_PENDING',
    'PAID',
    'SHIPPED',
    'COMPLETED',
    'CANCELED'
);

-- Таблица заказов
CREATE TABLE orders (
    id              UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID            NOT NULL,
    status          order_status    NOT NULL DEFAULT 'CREATED',
    promo_code_id   UUID,          -- nullable
    total_amount    DECIMAL(12, 2)  NOT NULL,
    discount_amount DECIMAL(12, 2)  NOT NULL DEFAULT 0,
    created_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Индекс на user_id для быстрого поиска заказов пользователя
CREATE INDEX idx_orders_user_id ON orders (user_id);

-- Триггер для автообновления updated_at в orders
CREATE TRIGGER trg_orders_updated_at
    BEFORE UPDATE ON orders
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
