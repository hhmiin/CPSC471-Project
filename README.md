# Restaurant Operations Management System

CPSC 471 Group Project: a web app for running a single restaurant. Front-of-house (FOH) staff seat customers and take orders, back-of-house (BOH) staff prepares orders, and Management maintains the menu, recipes, inventory, suppliers and employees.

**Tech Stack** Django (Python) backend, MySQL database with stored procedures, HTML + Tailwind CSS + JavaScript frontend.

## Project Structure

 Restaurant Operations Management System

CPSC 471 group project: a web app for running a single restaurant. Front-of-house (FOH) staff seat customers and take orders, back-of-house (BOH) staff prepare orders, and Management maintains the menu, recipes, inventory, suppliers and employees.

**Tech stack:** Django (Python) backend, MySQL database with stored procedures, HTML + Tailwind CSS + JavaScript frontend.

## Project structure

```
backend/
    config/          Django settings and page URLs
  restaurant/      API: models, services (database logic), views, urls, tests
    management/commands/create_logins.py
  database/
    schema.sql             creates the 16 tables
    stored_procedures.sql  stored procedures used by the API
    seed_data.sql          sample data
webapp-frontend/   HTML pages (login, signup, index,        orders, updateOrder, inventory, menu, recipes, admin)
```

## Setup (one time)

**You need:** Python 3.10+ and MySQL 8+.

1. Go to the backend folder:
   ```
   cd backend
   ```
2. Create and turn on a virtual environment:
   - Mac: `python3 -m venv venv` then `source venv/bin/activate`
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
3. Install packages:
   ```
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env`, then set:
   ```
   DJANGO_SECRET_KEY=any-random-text
   DB_PASSWORD=your-mysql-password
   ```
5. Create the database and load the SQL files. Log into MySQL with `mysql -u root -p`, then run:
   ```
   CREATE DATABASE IF NOT EXISTS restaurant_db;
   USE restaurant_db;
   SOURCE database/schema.sql;
   SOURCE database/stored_procedures.sql;
   SOURCE database/seed_data.sql;
   exit
   ```
6. Create Django's tables and the login accounts:
   ```
   python manage.py migrate
   python manage.py create_logins
   ```

## Running the app

1. In the `backend` folder, turn on the virtual environment (step 2 above).
2. Start the server:
   ```
   python manage.py runserver
   ```
3. Open **http://localhost:8000/login.html**

Always use `runserver`. Opening the HTML files directly (or with Live Server) won't work, because the pages need Django for the API and logins.

## Test logins

All passwords are `password123` (set by `create_logins`).

| Role | Email |
|---|---|
| FOH | sarah@example.com, james@example.com |
| BOH | emily@example.com, daniel@example.com |
| Management | olivia@example.com, michael@example.com |

New accounts made on the signup page have no role. Management assigns one on the Admin page before they can log in.

To reset every password, run `python manage.py create_logins` again (or `python manage.py create_logins --password newpass`).

## What each role can do

| Role | Pages |
|---|---|
| FOH | Orders: seat customers at tables, create and modify orders, complete or cancel orders. View menu and recipes. |
| BOH | Inventory: see incoming orders, start them (uses up ingredients), mark them ready. View stock levels, menu and recipes. |
| Management | Everything above, plus: edit stock and add ingredients, edit the menu and recipes, and use the Admin page to manage employees, roles and suppliers. |


## Troubleshooting

- **"Database operation failed" on every page:** the tables or stored procedures weren't loaded. Redo setup step 5. (On Windows PowerShell, `mysql ... < file.sql` doesn't work. Use the `SOURCE` commands instead.)
- **"Access denied for user 'root'":** `DB_PASSWORD` in `backend/.env` doesn't match your MySQL password.
- **Error about `DJANGO_SECRET_KEY`:** `backend/.env` is missing or the key is empty (setup step 4).
- **"No module named django":** the virtual environment isn't turned on (setup step 2).
- **Can't log in as a seed employee:** run `python manage.py create_logins`.