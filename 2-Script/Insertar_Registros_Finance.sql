Use finance;

/*

Select * from rols;
Select * from Users;
Select * from type_accounts;
Select * from banks;
Select * from accounts;
Select * from categories;
Select * from shops;
Select * from transactions;

*/

/* Insertar datos tabla roles */
INSERT IGNORE INTO rols (descriptionrol, status, can_manage_users, can_manage_config, can_import, can_edit_transactions, can_view_reports)
VALUES
    ('Administrador', 'A', 1, 1, 1, 1, 1),
    ('Operador', 'A', 0, 0, 1, 1, 1),
    ('Consulta', 'A', 0, 0, 0, 0, 1);

/* Insertar datos tabla Users */

INSERT INTO Users (
    status,
    login,
    FirstName,
    LastName,
    securekey,
    id_rol
) VALUES (
    'A',
    'msanchez',
    'Manuel',
    'Sanchez',
    'f23123e010426c1a4080ea2d494a7fbe:cf0a080907c0770dbdeb7e06e38daae7a07def299f2c5b3343d06e884b9b5473',
    (SELECT id_rol FROM rols WHERE descriptionrol = 'Administrador' LIMIT 1)
)
ON DUPLICATE KEY UPDATE
    status = VALUES(status),
    FirstName = VALUES(FirstName),
    LastName = VALUES(LastName),
    securekey = VALUES(securekey),
    id_rol = VALUES(id_rol);


/* Insertar datos tabla type_accounts */

INSERT INTO type_accounts (DescripTypeAccount)
VALUES 
	('Ahorro en RD$'),
    ('Ahorro en USD$'),
    ('Ahorro en EUR'),
    ('Debito en RD'),
    ('Cuenta Corriente en RD$'),
    ('Cuenta Corriente en USD$'),
    ('Tarjeta de Crédito RD$'),
    ('Tarjeta de Crédito USD$');

/* Insertar en la tabla de Bancos */

INSERT INTO Banks (BankName, ManagerAccount, ManagerPhone, ManagerEmail)
VALUES 
    ('Banco Popular', 	'María de Jesús', 			'809-111-1111', 'MariadeJesus@correo1.com'),
	('Banco BHD', 		'Pedro de la Iglesias', 	'809-222-2222', 'PedrodelaIglesias@correo2.com'),
    ('Wells Fargo', 	'Juan Bautista', 			'809-333-3333', 'JuanBautista@correo3.com'),
    ('Banco x', 		'Elías el Profeta', 		'809-444-4444', 'EliaselProfeta@correo4.com'),
    ('MASP', 		  	'MASP', 					'809-444-4444', 'masp@correo5.com');

/* Insertar datos tabla type_accounts */
INSERT INTO accounts (account, currency, id_bank, id_type_account)
VALUES 
	('Efectivo', 			'RD$', 	5, 1),
    ('234234234234', 		'USD$', 3, 2),
    ('345345345345', 		'EUR', 	1, 3),
    ('456456456456', 		'RD$', 	2, 4),
    ('XXXX-XXXX-XXXX-5137', 'RD$', 	2, 5);

/* Insertar datos en la tabla de categorías */
INSERT INTO categories (description_category)
VALUES 
	('Compra activos'),
    ('Gastos alimentación'),
    ('Gastos de combustibles'),
    ('Gastos vehículos'),
    ('Gastos Familia SC'),
    ('Gastos lavandería'),
    ('Gastos varios'),
    ('Gastos médicos o farmacias'),
    ('Gastos alquileres'),
    ('Gastos por reparaciones'),
    ('Gastos por hogar'),
    ('Gastos por clasificar');

/* Insertar nombre de los comercios más frecuentes en la tabla shops */
Select * from shops;
INSERT INTO shops (description_shops)
VALUES 
	('AAA'),
	('Amazon.com'),
	('American Auto Export LLC'),
	('AutoZone'),
	('BrandsMart USA'),
	('Bravo Supermarket'),
	('CHOWTIME GRILL & BUFFET'),
	('Churromanía'),
	('Dollar Tree'),
	('Exxon Mobil'),
	('Family Dollar'),
	('Home Depot'),
	('Hyundai'),
	('IKEA'),
	('Key Food Fresh'),
	('Pollo Tropical'),
	('Publix'),
	('Ross'),
	('Sedanos'),
	('Starbucks'),
	('Target Sawgrass'),
	('Walgreens'),
	('Walmart Supermarket'),
	('Shell'),
	('Shell'),
	('7ven Eleven'),
	('Avance Autoparts'),
	('Car Wash'),
	('Chevhron'),
	('CVS Pharmacy'),
	('El Imperio de la Comida'),
	('Fresco Supermarket'),
	('Jorge Luis Llona Vega'),
	('KWIK STOP'),
	('Little Caesars'),
	('Marathon'),
	('McDonals Restaurant'),
	('Navarro Discount Farmacy'),
	('NEW LEVEL AUTOMOTIVE TECH INC'),
	('Palacio de los jugos'),
	('Presidente Supermarket'),
	('RAM Retal Asset Management LLC'),
	('Reilly Auto Parts'),
	('Saver Auto Insurance'),
	('Seviano Gas'),
	('Super BINS (Amazon'),
	('Little Caesars'),
	('Pizza Hut'),
	('Sunshine Exxon 802'),
	('Best By'),
	('Don Pan Hialeah'),
	('Burlington'),
	('UPS Store');

    
    
/* Insertar transacciones realizadas en tabla transactions */    
/*
Select * from transactions;
INSERT INTO transactions (date_transaction, id_account, id_shop, id_category, transaction_ref, Subtotal, Tax, Tip, TotalMount)
VALUES
	('2026/09/20', 5, 	18, 1, 'N/P', 	36.99, 		2.59, 	0.00, 	39.58),
    ('2026/09/20', 5,	14, 1, 'N/P',  100.98, 	7.07, 	0.00, 	108.05), 
	('2026/09/20', 5,	23,	1, 'N/P', 	43.12, 	 	1.26,	0.00, 	44.38),
	('2026/09/21', 5,	11,	1, 'N/P', 	54.45, 	 	3.06, 	0.00, 	57.51), 
	('2026/09/22', 5,	23,	'N/P', 	13.84, 	 	0.97,	0.00, 	14.81), 
	('2026/09/22', 5,	23,	'N/P',	20.00, 	 	1.40, 	0.00, 	21.40); 
*/