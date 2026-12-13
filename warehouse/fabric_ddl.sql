-- TARGET TEMPLATE ONLY: execute in an approved Fabric Warehouse, not in local validation.
-- Load from the Gold publication through a configured pipeline, staging all tables per run.
CREATE TABLE dbo.DimCustomer (sk varchar(64) NOT NULL, customer_id varchar(64) NOT NULL,
 country varchar(8), currency varchar(3), segment varchar(100), valid_from datetime2(6), valid_to datetime2(6), is_current bit);
CREATE TABLE dbo.DimProduct (sk varchar(64) NOT NULL, product_id varchar(64) NOT NULL,
 category_id varchar(64), name varchar(200), brand varchar(100), valid_from datetime2(6), valid_to datetime2(6), is_current bit);
CREATE TABLE dbo.DimDate (business_date date NOT NULL);
CREATE TABLE dbo.DimStore (store_id varchar(64) NOT NULL,country varchar(8),currency varchar(3),timezone varchar(80));
CREATE TABLE dbo.DimCurrency (currency varchar(3) NOT NULL);
CREATE TABLE dbo.DimSalesChannel (channel_id varchar(64) NOT NULL,name varchar(100));
CREATE TABLE dbo.FactSales (line_id varchar(64) NOT NULL,order_id varchar(64),customer_sk varchar(64),
 product_sk varchar(64),store_id varchar(64),channel_id varchar(64),currency varchar(3),business_date date,
 quantity bigint,unit_price decimal(28,8),discount decimal(28,8),usd_per_unit decimal(28,8),unit_cost decimal(28,8),
 gross_usd decimal(28,8),discount_usd decimal(28,8),sold_cost_usd decimal(28,8));
CREATE TABLE dbo.FactReturns (refund_id varchar(64) NOT NULL,line_id varchar(64),order_id varchar(64),
 customer_sk varchar(64),product_sk varchar(64),store_id varchar(64),channel_id varchar(64),currency varchar(3),
 business_date date,sale_date date,quantity bigint,refund_usd decimal(28,8),restored_cost_usd decimal(28,8));
CREATE TABLE dbo.FactInventorySnapshot (business_date date,warehouse_id varchar(64),product_id varchar(64),
 available_quantity bigint,product_sk varchar(64),country varchar(8),currency varchar(3),inventory_value_usd decimal(28,8));
