CREATE DATABASE IF NOT EXISTS autogestor_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE autogestor_db;
SET NAMES utf8mb4;

DROP TABLE IF EXISTS sistema_ordemservico;
DROP TABLE IF EXISTS sistema_veiculo;
DROP TABLE IF EXISTS sistema_cliente;

CREATE TABLE sistema_cliente (
  id                       BIGINT       NOT NULL AUTO_INCREMENT PRIMARY KEY,
  nome                     VARCHAR(100) NOT NULL,
  email                    VARCHAR(254) NOT NULL,
  telefone                 VARCHAR(20)  NOT NULL,
  documento_criptografado  LONGTEXT     NOT NULL    
);

CREATE TABLE sistema_veiculo (
  id          BIGINT       NOT NULL AUTO_INCREMENT PRIMARY KEY,
  cliente_id  BIGINT       NOT NULL,
  placa       VARCHAR(10)  NOT NULL UNIQUE,
  modelo      VARCHAR(100) NOT NULL,
  ano         INT UNSIGNED NOT NULL,
  categoria   VARCHAR(20)  NOT NULL,               
  situacao    VARCHAR(10)  NOT NULL DEFAULT 'ATIVO',  
  FOREIGN KEY (cliente_id) REFERENCES sistema_cliente (id)
);


CREATE TABLE sistema_ordemservico (
  id                BIGINT       NOT NULL AUTO_INCREMENT PRIMARY KEY,
  cliente_id        BIGINT       NOT NULL,
  veiculo_id        BIGINT       NOT NULL,
  data_abertura     DATETIME(6)  NOT NULL,
  previsao_entrega  DATE         NOT NULL,
  descricao         LONGTEXT     NOT NULL,
  situacao          VARCHAR(20)  NOT NULL DEFAULT 'ABERTA',  
  observacoes       LONGTEXT     NOT NULL,
  FOREIGN KEY (cliente_id) REFERENCES sistema_cliente (id),
  FOREIGN KEY (veiculo_id) REFERENCES sistema_veiculo (id)
);

INSERT INTO sistema_cliente (id, nome, email, telefone, documento_criptografado) VALUES
  (1, 'Ana Beatriz Silva', 'ana.silva@exemplo.com', '(17) 99999-0001', 'gAAAAABrBI6abuSImyITuptnogSBxqCOMLo9fj68A4lS3IREW-2lU39uaqfZn0rjvwm4QPMwJYrQXC0haAV3uXuLuOmFBw9IWg=='),
  (2, 'Carlos Eduardo Pereira', 'carlos.pereira@exemplo.com', '(17) 99999-0002', 'gAAAAABrBI6aOc6zp6U4YfSAJRN6pBWbNmf7naxD0OAuE9706XvhQ5sNFueJYEE0RN8SkskrOD0g-LOerlmo032zo5sWzAo6QA=='),
  (3, 'Mariana Costa Souza', 'mariana.souza@exemplo.com', '(17) 99999-0003', 'gAAAAABrBI6a--PhRMAD-q3Y6eUGVu0ngYTYj7ilws5RjmtjZG6aRniZSoeYWHpAA3wicYCt_NUxYtlNUhPc_eZkXZbw28ZKFA=='),
  (4, 'João Pedro Almeida', 'joao.almeida@exemplo.com', '(17) 99999-0004', 'gAAAAABrBI6anVL3K8ty8k_mFTfT3nz6r7YtfIFzAp0TVYdTpLKEJrmm89pLj5kxP84Fo8DW-ntaqjbzPs322F3Ac_SD7KbsDg==');

INSERT INTO sistema_veiculo (id, cliente_id, placa, modelo, ano, categoria, situacao) VALUES
  (1, 1, 'ABC1D23', 'Fiat Uno', 2018, 'PASSEIO', 'ATIVO'),
  (2, 1, 'BRA2E19', 'Honda CG 160', 2021, 'MOTOCICLETA', 'ATIVO'),
  (3, 2, 'DEF4G56', 'Fiat Strada', 2020, 'UTILITARIO', 'ATIVO'),
  (4, 3, 'GHI7J89', 'Chevrolet Onix', 2019, 'PASSEIO', 'ATIVO'),
  (5, 4, 'JKL0M12', 'Volkswagen Gol', 2005, 'PASSEIO', 'INATIVO');

INSERT INTO sistema_ordemservico (id, cliente_id, veiculo_id, data_abertura, previsao_entrega, descricao, situacao, observacoes) VALUES
  (1, 1, 1, '2026-11-03 19:06:00', '2026-11-08', 'Revisão completa e troca de óleo', 'CONCLUIDA', ''),
  (2, 2, 3, '2026-11-13 19:06:00', '2026-11-16', 'Substituição de pastilhas e discos de freio', 'EM_EXECUCAO', ''),
  (3, 3, 4, '2026-11-18 19:06:00', '2026-11-22', 'Diagnóstico de ruído na suspensão dianteira', 'ABERTA', ''),
  (4, 1, 2, '2026-11-20 19:06:00', '2026-11-22', 'Troca de kit de transmissão', 'ABERTA', ''),
  (5, 4, 5, '2026-11-08 19:06:00', '2026-11-09', 'Orçamento de funilaria (cancelado pelo cliente)', 'CANCELADA', '');
  
  
USE autogestor_db;


SELECT id, nome, email, telefone FROM sistema_cliente ORDER BY id;


SELECT id, nome, documento_criptografado FROM sistema_cliente;


SELECT o.id, c.nome AS cliente, v.placa, v.modelo, o.situacao, o.data_abertura, o.previsao_entrega
FROM sistema_ordemservico o
JOIN sistema_cliente c ON c.id = o.cliente_id
JOIN sistema_veiculo v ON v.id = o.veiculo_id
ORDER BY o.data_abertura, o.id;

SELECT veiculo_id, COUNT(*) AS qtd FROM sistema_ordemservico
WHERE situacao = 'EM_EXECUCAO' GROUP BY veiculo_id HAVING COUNT(*) > 1;

SELECT o.id FROM sistema_ordemservico o JOIN sistema_veiculo v ON v.id = o.veiculo_id
WHERE o.cliente_id <> v.cliente_id;