/* BORRAR BASE DE DATOS */	
/*    DROP DATABASE finance; */

/* CREAR BASE DE DATOS */
/*	CREATE DATABASE finance CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; */

/* BORRAR TODAS LAS TABLAS SI EXISTEN */
Use finance;

DROP TABLE IF EXISTS `users`;
DROP TABLE IF EXISTS `roles`;
DROP TABLE IF EXISTS `transactions`;
DROP TABLE IF EXISTS `accounts`;
DROP TABLE IF EXISTS `type_accounts`;
DROP TABLE IF EXISTS `Banks`;
DROP TABLE IF EXISTS `exchanges`;
DROP TABLE IF EXISTS `shops`;
DROP TABLE IF EXISTS `categories`;


/***********************************************************************************/
/*  Tabla de Roles */
CREATE TABLE roles (
		id_rol 			int Not Null AUTO_INCREMENT,
		DescriptionRol	Varchar(20) Not Null,
		PRIMARY KEY (id_rol));
                
/* Tabla de usuarios */
CREATE TABLE users (
		id_user 		int Not Null AUTO_INCREMENT,
		status			char(1) Not Null DEFAULT 'A',
		login			Varchar(12) Not Null,
		FirstName		Varchar(25) Not Null,
		LastName		Varchar(25) Not Null,
		securekey		Varchar(12),
		id_rol			int,
		PRIMARY KEY (id_user),
		key `users_foreign_foreign_id_rol` (id_rol),
		Constraint `users_foreign_foreign_id_rol` Foreign Key (id_rol) References `roles` (id_rol) ON DELETE CASCADE ON UPDATE CASCADE,
        CONSTRAINT chk_estado_usuario CHECK (status IN ('A', 'I'))
		);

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
