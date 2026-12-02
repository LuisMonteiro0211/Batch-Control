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
    nota_fiscal TEXT,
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
    tipo_movimentacao TEXT NOT NULL CHECK (tipo_movimentacao IN ('ENTRADA', 'SAIDA', 'DESCARTE', 'AJUSTE_ENTRADA', 'AJUSTE_SAIDA')),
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
CREATE VIEW lote_view as
select * from lotes
/* lote_view(id_lote,cod_produto,lote,nota_fiscal,data_fabricacao,data_validade,quantidade_entrada,saldo_atual,data_cadastro,data_atualizacao) */;
CREATE VIEW movimentacao_view as
select * from movimentacao
/* movimentacao_view(id_movimentacao,cod_lote,cod_produto,quantidade,tipo_movimentacao,observacao,data_criacao,data_atualizacao) */;
CREATE VIEW produto_view as
select * from produtos
/* produto_view(id_produto,nome_produto,empresa,saldo_min,cod_sku,consumo_mensal,ativo,data_cadastro,data_atualizacao) */;
CREATE VIEW products_information AS
    SELECT p.*, l.saldo_atual FROM produtos AS p
    JOIN lotes AS l ON p.cod_sku = l.cod_produto
    GROUP BY  p.cod_sku
/* products_information(id_produto,nome_produto,empresa,saldo_min,cod_sku,consumo_mensal,ativo,data_cadastro,data_atualizacao,saldo_atual) */;
CREATE VIEW saldo_produto AS
    SELECT p.id_produto, p.cod_sku, l.saldo_atual FROM produtos AS p
    LEFT JOIN lotes AS l ON p.cod_sku = l.cod_produto
    GROUP BY p.id_produto, p.cod_sku, l.saldo_atual
/* saldo_produto(id_produto,cod_sku,saldo_atual) */;
CREATE VIEW products_card as
SELECT p.id_produto, p.cod_sku, p.nome_produto, p.empresa, p.saldo_min, p.ativo, l.saldo_atual FROM produtos AS p
    LEFT JOIN lotes AS l ON p.cod_sku = l.cod_produto
    GROUP BY P.cod_sku
/* products_card(id_produto,cod_sku,nome_produto,empresa,saldo_min,ativo,saldo_atual) */;
