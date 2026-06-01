DROP TABLE IF EXISTS bills; 
DROP TABLE IF EXISTS appointments; 
DROP TABLE IF EXISTS patients; 
DROP TABLE IF EXISTS doctors; 
DROP TABLE IF EXISTS departments; 

CREATE TABLE departments( 
dept_id SERIAL PRIMARY KEY, 
dept_name VARCHAR(50) NOT NULL 
); 

CREATE TABLE doctors( 
doctor_id SERIAL PRIMARY KEY, 
doctor_name VARCHAR(100), 
specialization VARCHAR(100), 
salary NUMERIC(10,2), 
dept_id INT REFERENCES departments(dept_id) 
);

CREATE TABLE patients( 
patient_id SERIAL PRIMARY KEY, 
patient_name VARCHAR(100), 
age INT, 
gender VARCHAR(10), 
city VARCHAR(50) 
); 

CREATE TABLE appointments( 
appointment_id SERIAL PRIMARY KEY, 
patient_id INT REFERENCES patients(patient_id), 
doctor_id INT REFERENCES doctors(doctor_id), 
appointment_date DATE, 
status VARCHAR(20) 
); 

CREATE TABLE bills( 
bill_id SERIAL PRIMARY KEY, 
patient_id INT REFERENCES patients(patient_id), 
amount NUMERIC(10,2), 
payment_status VARCHAR(20) 
);