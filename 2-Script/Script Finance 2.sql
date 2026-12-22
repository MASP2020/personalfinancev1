/* BORRAR BASE DE DATOS */	
/*    DROP DATABASE finance; */

/* CREAR BASE DE DATOS */
/*	CREATE DATABASE finance CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; */

/* BORRAR TODAS LAS TABLAS SI EXISTEN */
Use finance;

DROP TABLE IF EXISTS `users`;
DROP TABLE IF EXISTS `roles`;
/* DROP TABLE IF EXISTS `transactions`; */
DROP TABLE IF EXISTS `accounts`;
DROP TABLE IF EXISTS `type_accounts`;
DROP TABLE IF EXISTS `Banks`;
DROP TABLE IF EXISTS `exchanges`;
DROP TABLE IF EXISTS `shops`;
DROP TABLE IF EXISTS `categories`;


/***********************************************************************************/
/*  Tabla de Roles */
CREATE TABLE IF NOT EXISTS rols (
    id_rol INT AUTO_INCREMENT PRIMARY KEY,
    descriptionrol VARCHAR(80) NOT NULL UNIQUE,
    status CHAR(1) NOT NULL DEFAULT 'A' COMMENT 'A = Activo, I = Inactivo',
    can_manage_users TINYINT(1) NOT NULL DEFAULT 0,
    can_manage_config TINYINT(1) NOT NULL DEFAULT 0,
    can_import TINYINT(1) NOT NULL DEFAULT 0,
    can_edit_transactions TINYINT(1) NOT NULL DEFAULT 1,
    can_view_reports TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_rols_status CHECK (status IN ('A', 'I'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

                
/* Tabla de usuarios */
CREATE TABLE IF NOT EXISTS Users (
    id_user INT AUTO_INCREMENT PRIMARY KEY,
    status CHAR(1) NOT NULL DEFAULT 'A' COMMENT 'A = Activo, I = Inactivo',
    login VARCHAR(60) NOT NULL,
    FirstName VARCHAR(100) NOT NULL,
    LastName VARCHAR(100) NOT NULL,
    email VARCHAR(150) NULL,
    securekey VARCHAR(255) NOT NULL COMMENT 'Almacenar hash encriptado (ej. PBKDF2/bcrypt), nunca texto plano',
    id_rol INT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_users_login UNIQUE (login),
    CONSTRAINT uq_users_email UNIQUE (email),
    CONSTRAINT chk_users_status CHECK (status IN ('A', 'I')),
    CONSTRAINT fk_users_rol FOREIGN KEY (id_rol) REFERENCES rols(id_rol)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

/* Tabla de Bancos */
CREATE TABLE banks (
		id_bank 		int Not Null AUTO_INCREMENT,
		BankName		Varchar(15) Not Null,
		ManagerAccount	Varchar(35) Not Null,
		ManagerPhone	Varchar(12) Not Null,
		ManagerEmail	Varchar(45) Not Null,
		PRIMARY KEY (id_bank)
		);

/* Tabla de Tipos de Cuentas de bancos */
CREATE TABLE type_accounts (
		id_type_Account 		int Not Null AUTO_INCREMENT,
		DescripTypeAccount	Varchar(25) Not Null,
		PRIMARY KEY (id_type_Account)
		);

/* Tabla de Cuentas de bancos */
CREATE TABLE accounts (
		id_account 			int Not Null AUTO_INCREMENT,
		Account				Varchar(20) Not Null,
		Currency			Char(4),
		Id_bank				Int,
		Id_type_Account		Int,
		PRIMARY KEY (id_account),
		key `accounts_foreign_id_bank` (id_bank),
		Constraint `accounts_foreign_id_bank` Foreign Key (id_bank) References `banks` (id_bank) ON DELETE CASCADE ON UPDATE CASCADE,
        key `accounts_foreign_id_type_account` (id_type_Account),
		Constraint `accounts_foreign_id_type_Account` Foreign Key (id_type_Account) References `type_accounts` (id_type_Account) ON DELETE CASCADE ON UPDATE CASCADE,
        CONSTRAINT account_Currency CHECK (status IN ('RD$', 'UDS$', 'EUR'))
		);
        
/* Tabla de Tipos de Cambios de moneda por día */
CREATE TABLE exchanges (
		id_exchange 		int Not Null AUTO_INCREMENT,
		date_exchange		DATETIME not null DEFAULT CURRENT_TIMESTAMP,
        exchange			decimal(12,2) not null,
		PRIMARY KEY (id_exchange)
		);

/* Tabla de Tipos de categoría del gasto */
CREATE TABLE categories (
		id_category 			int Not Null AUTO_INCREMENT,
		description_category	varchar(35),
		PRIMARY KEY (id_category)
		);

/* Tabla de Comercios */
CREATE TABLE shops (
		id_shop 				int Not Null AUTO_INCREMENT,
		description_shops		varchar(35),
		PRIMARY KEY (id_shop)
		);

/* Tabla de transacciones o movimientos por cuenta */
CREATE TABLE transactions (
		id_transaction 			int Not Null AUTO_INCREMENT,
        date_transaction		DATETIME not null,
        id_account				int Not Null,
        transaction_ref			Varchar(25),
        id_shop 				Int Not Null,
        id_category				int not null,
        Subtotal				Decimal(12,2) Not Null,
        tax						Decimal(12,2) Not Null,
        tip						Decimal(12,2) Not Null,
        totalMount				Decimal(12,2) Not Null,
		PRIMARY KEY (id_transaction),
		key `transaction_foreign_id_account` (id_account),
		Constraint `transaction_foreign_id_account` Foreign Key (id_account) References `accounts` (id_account) ON DELETE CASCADE ON UPDATE CASCADE,
        key `transaction_foreign_id_shop` (id_shop),
		Constraint `transaction_foreign_id_shop` Foreign Key (id_shop) References `shops` (id_shop) ON DELETE CASCADE ON UPDATE CASCADE,
		key `transaction_foreign_id_category` (id_category),
		Constraint `transaction_foreign_id_category` Foreign Key (id_category) References `categories` (id_category) ON DELETE CASCADE ON UPDATE CASCADE
		);
