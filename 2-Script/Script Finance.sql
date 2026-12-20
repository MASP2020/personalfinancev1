/* BORRAR BASE DE DATOS */
/*
	DROP DATABASE dbdashboard; 
*/


/* CREAR BASE DE DATOS */
	
	CREATE DATABASE finance CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

/* CREAR TABLAS */

Use finance:

/*  Tabla de Roles */
DROP TABLE IF EXISTS `roles`;

CREATE TABLE roles (
		id_rol 			int Not Null AUTO_INCREMENT,
		DescriptionRol	Varchar(20) Not Null,
		PRIMARY KEY (id_rol));
        
        
/* Tabla de usuarios */
DROP TABLE IF EXISTS `users`;

CREATE TABLE users (
		id_user 		int Not Null AUTO_INCREMENT,
		status			char(1) Not Null DEFAULT 'A',
		login			Varchar(12) Not Null,
		FistName		Varchar(25) Not Null,
		LastName		Varchar(25) Not Null,
		securekey		Varchar(12) Not Null,
		id_rol			int,
		PRIMARY KEY (id_user),
		key `rol_foreign` (id_rol),
		Constraint `rol_foreign_id_rol` Foreign Key (id_rol) References `roles` (id_rol) ON DELETE CASCADE ON UPDATE CASCADE,
        CONSTRAINT chk_estado_usuario CHECK (status IN ('A', 'I'))
		);

/* Tabla de Bancos */
DROP TABLE IF EXISTS `Banks`;

CREATE TABLE Banks (
		id_bank 		int Not Null AUTO_INCREMENT,
		BankName		Varchar(15) Not Null,
		ManagerAccount	Varchar(35) Not Null,
		ManagerPhone	Varchar(12) Not Null,
		ManagerEmail	Varchar(45) Not Null,
		PRIMARY KEY (id_bank)
		);

/* Tabla de Tipos de Cuentas de bancos */
DROP TABLE IF EXISTS `type_accounts`;

CREATE TABLE type_accounts (
		id_typeaccount 		int Not Null AUTO_INCREMENT,
		DescripTypeAccount	Varchar(15) Not Null,
		PRIMARY KEY (id_typeaccount)
		);

/* Tabla de Cuentas de bancos */
DROP TABLE IF EXISTS `accounts`;

CREATE TABLE accounts (
		id_accounts 		int Not Null AUTO_INCREMENT,
		Account				Varchar(20) Not Null,
		Currency			Char(3),
		id_bank				Int,
		Id_type_Account		Int,
		PRIMARY KEY (id_accounts),
		key `rol_foreign` (id_rol),
		Constraint `rol_foreign_id_bank` Foreign Key (id_bank) References `Banks` (id_bank) ON DELETE CASCADE ON UPDATE CASCADE
		);




/*


INSERT INTO diasfiestas (ano, mes, diasemana, diafiesta, descripcion, laborable_SN)
VALUES 
	('2026', 'Enero',		'Jueves',		STR_TO_DATE('01/01/2026', '%d/%m/%Y'),	'Año nuevo',				'N'),
	('2026', 'Enero',		'Lunes',		STR_TO_DATE('05/01/2026', '%d/%m/%Y'),	'Día de los Santos Reyes',	'N'),
	('2026', 'Enero',		'Miércoles',	STR_TO_DATE('21/01/2026', '%d/%m/%Y'),	'Día de la Altagracia',		'N'),
	('2026', 'Enero',		'Lunes',		STR_TO_DATE('26/01/2026', '%d/%m/%Y'),	'Día de Juan Pablo Duarte',	'N'),
	('2026', 'Febrero',		'Viernes',		STR_TO_DATE('27/02/2026', '%d/%m/%Y'),	'Independencia Nacional',	'N'),
	('2026', 'Abril',		'Viernes',		STR_TO_DATE('03/04/2026', '%d/%m/%Y'),	'Viernes Santos',			'N'),
	('2026', 'Mayo',		'Lunes',		STR_TO_DATE('04/05/2026', '%d/%m/%Y'),	'Día del trabajador',		'N'),
	('2026', 'Junio',		'Jueves',		STR_TO_DATE('04/06/2026', '%d/%m/%Y'),	'Corpus Christi',			'N'),
	('2026', 'Septiembre',	'Jueves',		STR_TO_DATE('24/09/2026', '%d/%m/%Y'),	'Día de Las Mercedes',		'N'),
	('2026', 'Noviembre',	'Lunes',		STR_TO_DATE('09/11/2026', '%d/%m/%Y'),	'Día de la Constitución',	'N'),
	('2026', 'Diciembre',	'Viernes',		STR_TO_DATE('25/12/2026', '%d/%m/%Y'),	'Día de Navidad',			'N');



*/