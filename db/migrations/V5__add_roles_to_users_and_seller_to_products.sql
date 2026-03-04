-- Создаем тип для ролей если его еще нет (в PostgreSQL так)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'user_roles') THEN
        CREATE TYPE user_roles AS ENUM ('USER', 'SELLER', 'ADMIN');
    END IF;
END$$;

-- Добавляем колонку role в таблицу users
ALTER TABLE users ADD COLUMN IF NOT EXISTS role user_roles NOT NULL DEFAULT 'USER';

-- Добавляем колонку seller_id в таблицу products
ALTER TABLE products ADD COLUMN IF NOT EXISTS seller_id UUID DEFAULT NULL;
