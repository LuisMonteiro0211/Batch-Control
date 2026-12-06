CREATE TABLE produtos (
    id_produto INTEGER PRIMARY KEY,
    nome_produto TEXT NOT NULL,
    empresa TEXT,
    saldo_min INTEGER DEFAULT 0 CHECK (saldo_min >= 0),
    cod_sku INTEGER NOT NULL UNIQUE,
    consumo_mensal REAL DEFAULT 0 CHECK (consumo_mensal >= 0),
    ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1)),
    data_cadastro TEXT DEFAULT CURRENT_TIMESTAMP,
    data_atualizacao TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE lotes (
    id_lote INTEGER PRIMARY KEY,
    cod_produto INTEGER NOT NULL,
    lote TEXT NOT NULL,
    nota_fiscal INTEGER,
    data_fabricacao TEXT,
    data_validade TEXT,
    quantidade_entrada INTEGER NOT NULL CHECK (quantidade_entrada > 0),
    data_cadastro TEXT DEFAULT CURRENT_TIMESTAMP,
    data_atualizacao TEXT DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (cod_produto) REFERENCES produtos(cod_sku),
    UNIQUE (cod_produto, lote)
);
CREATE TABLE movimentacao (
    id_movimentacao INTEGER PRIMARY KEY,
    id_lote INTEGER NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    tipo_movimentacao TEXT NOT NULL CHECK (tipo_movimentacao IN (
        'ENTRADA', 'SAIDA', 'DESCARTE', 'AJUSTE_ENTRADA', 'AJUSTE_SAIDA')),
    observacao TEXT,
    data_criacao TEXT DEFAULT CURRENT_TIMESTAMP,
    data_atualizacao TEXT DEFAULT  CURRENT_TIMESTAMP,

    FOREIGN KEY (id_lote) REFERENCES lotes(id_lote)
);
CREATE INDEX idx_movimentacao_id_lote ON movimentacao(id_lote);

CREATE TRIGGER trg_produtos_atualizacao
    AFTER UPDATE ON produtos
    FOR EACH ROW
    BEGIN
        UPDATE produtos
        SET data_atualizacao = CURRENT_TIMESTAMP
        WHERE id_produto = OLD.id_produto;
    end;

CREATE TRIGGER trg_lotes_atualizacao
    AFTER UPDATE ON lotes
    FOR EACH ROW
    BEGIN
        UPDATE lotes
        SET data_atualizacao = CURRENT_TIMESTAMP
        WHERE id_lote = OLD.id_lote;
    end;

CREATE TRIGGER trg_movimentacao_atualizacao
    AFTER UPDATE ON movimentacao
    FOR EACH ROW
    BEGIN
        UPDATE movimentacao
        SET data_atualizacao = CURRENT_TIMESTAMP
        WHERE id_movimentacao = OLD.id_movimentacao;
    end;

CREATE VIEW saldo_lotes AS
    SELECT
        l.id_lote,
        l.cod_produto,
        l.lote,
        SUM(
        CASE
            WHEN m.tipo_movimentacao IN ('ENTRADA',  'AJUSTE_ENTRADA') THEN m.quantidade
            WHEN m.tipo_movimentacao IN ('SAIDA', 'DESCARTE', 'AJUSTE_SAIDA') THEN -m.quantidade
            ELSE 0
        END) AS saldo_atual
    FROM lotes AS l
    LEFT JOIN movimentacao AS m ON l.id_lote = m.id_lote
    GROUP BY l.id_lote, l.cod_produto, l.lote;

CREATE VIEW saldo_produtos AS
    SELECT
        p.id_produto,
        p.cod_sku,
        p.nome_produto,
        p.empresa,
        p.saldo_min,
        SUM(
            COALESCE(sl.saldo_atual, 0)
        ) AS saldo_produto
    FROM produtos AS p
    LEFT JOIN saldo_lotes AS sl ON p.cod_sku = sl.cod_produto
    GROUP BY p.cod_sku, p.nome_produto;

CREATE VIEW products_card AS
    SELECT
        p.id_produto,
        p.cod_sku,
        p.nome_produto,
        p.empresa,
        p.saldo_min,
        sp.saldo_produto,
        p.ativo
    FROM produtos AS p
    LEFT JOIN saldo_produtos AS sp ON p.id_produto = sp.id_produto
    GROUP BY p.id_produto, p.cod_sku, p.nome_produto;

CREATE VIEW products_information AS
    SELECT
        p.*,
        sp.saldo_produto
    FROM produtos AS p
    LEFT JOIN saldo_produtos AS sp ON p.id_produto = sp.id_produto
    GROUP BY p.id_produto, p.cod_sku, p.nome_produto;

CREATE TRIGGER trg_movimentacao_entrada
    AFTER INSERT ON lotes
    FOR EACH ROW
    BEGIN
        INSERT INTO movimentacao (id_lote, quantidade, tipo_movimentacao, observacao)
        VALUES(NEW.id_lote,
               NEW.quantidade_entrada,
               'ENTRADA',
               'MOVIMENTAÇÃO AUTOMÁTICA DE ENTRADA DE LOTE'
              );
        END;

CREATE TRIGGER trg_quantidade_entrada
    BEFORE INSERT ON lotes
    FOR EACH ROW
    WHEN NEW.quantidade_entrada <= 0
    BEGIN
        SELECT RAISE (ABORT, 'A quantidade de entrada deve ser maior que zero.');
    END;

CREATE TRIGGER trg_quantidade_movimentacao
    BEFORE INSERT ON movimentacao
    FOR EACH ROW
    WHEN NEW.quantidade <= 0
    BEGIN
        SELECT RAISE (ABORT, 'A quantidade de movimentação deve ser maior que zero.');
    END;

CREATE TRIGGER trg_bloqueio_modificacao_lote
    BEFORE UPDATE OF quantidade_entrada ON lotes
    FOR EACH ROW
    BEGIN
        SELECT RAISE (ABORT, 'A quantidade de entrada não pode ser alterada, utilize as movimentações de correções para ajustar o saldo do lote.');
    END;

CREATE TRIGGER trg_bloqueio_delete_lote
    BEFORE DELETE ON lotes
    FOR EACH ROW
    WHEN EXISTS (
        SELECT 1
        FROM movimentacao AS m
        WHERE m.id_lote = OLD.id_lote
        -- Não permite deletar um lote se houver movimentações associadas a ele
    ) <> 0
    BEGIN
        SELECT RAISE (ABORT, 'Não é possível deletar um lote que possui movimentações associadas.');
    END;

CREATE TRIGGER trg_bloqueio_delete_produto_por_lote
    BEFORE DELETE ON produtos
    FOR EACH ROW
    WHEN EXISTS (
        SELECT 1
        FROM lotes AS l
        WHERE l.cod_produto = OLD.cod_sku
    ) <> 0
    BEGIN
        SELECT RAISE (ABORT, 'Não é possível deletar um produto que possui lote associado.');
    END;

CREATE TRIGGER trg_bloqueio_delete_produto_por_saldo
    BEFORE DELETE ON produtos
    FOR EACH ROW
    WHEN (
        SELECT COALESCE(SUM(sl.saldo_atual), 0) AS saldo_total
        FROM saldo_lotes AS sl
        WHERE sl.cod_produto = OLD.cod_sku
    ) <> 0
    BEGIN
        SELECT RAISE (ABORT, 'Não é possível deletar um produto que possui saldo em estoque.');
    END;
