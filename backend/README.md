# Business Listings Dashboard

Scrape business listings, store them in MySQL, serve them with Django REST Framework, and view them in a React dashboard.

```text
Scraper (OpenStreetMap) ──► MySQL (listing_master) ──► Django API ──► React dashboard
```

```text
assment/
├── backend/     Django + DRF API, scraper, settings (.env lives here)
├── frontend/    React + Vite dashboard (its own .env lives here)
└── database/    database_dump.sql (table definition only)
```

You need: **Python 3.10+**, **Node.js 18+**, **MySQL 8+** (running).
All commands below are for **Windows Command Prompt (cmd)**. Run them in order and do not skip steps.

---

## Step 1: Create the MySQL database

Do this once. Open **MySQL Workbench**, connect, and run this SQL:

```sql
CREATE DATABASE IF NOT EXISTS business_dashboard CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Or in cmd (it asks for your MySQL password):

```cmd
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS business_dashboard CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

Only create the **database**. Do not create the table by hand, Step 3 does that.

---

## Step 2: Backend setup and the `.env` file

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
notepad .env
```

(If `python` is not recognised, use `py` instead.)
You should now see `(.venv)` at the start of your cmd line. If you open a new cmd window later, run `.venv\Scripts\activate` again.

### Fill in `.env` correctly

The file must be named exactly `.env` and sit in the `backend` folder, next to `manage.py`. Change **only** `DB_PASSWORD` to your real MySQL password:

```env
SECRET_KEY=any-long-random-text
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=business_dashboard
DB_USER=root
DB_PASSWORD=your_real_mysql_password
DB_HOST=localhost
DB_PORT=3306

CORS_ORIGINS=http://localhost:5173
```

Rules that avoid 90% of problems:
- **No quotes** around values. Write `DB_PASSWORD=abc123`, not `DB_PASSWORD="abc123"`.
- **No spaces** around `=`. Write `DB_USER=root`, not `DB_USER = root`.
- **No trailing slash** in `CORS_ORIGINS`.
- `DB_NAME` must be the same name you created in Step 1.
- Save the file in Notepad before running anything. Restart the backend after every change to `.env`.
- Check Windows did not name the file `.env.txt`. In File Explorer, turn on View, Show, File name extensions.
- Want to try without MySQL? Add one line `DB_ENGINE=sqlite` to `.env`. Remove it when you want MySQL again.

---

## Step 3: Create the tables and test the connection

```cmd
python manage.py migrate
```

If this finishes with a list of "OK" lines, the database connection works and the `listing_master` table now exists.
You can double-check with:

```cmd
python manage.py showmigrations
```

---

## Step 4: Collect the data (scraping)

```cmd
python manage.py scrape_osm --dry-run
python manage.py scrape_osm
```

- The first command only downloads and counts, it saves nothing. Use it to test your internet.
- The second saves the listings in MySQL. It prints how many were saved and warns if the total is under 500.
- It takes a few minutes. Running it again will not create duplicate rows.
- Under 500? Add more cities: `python manage.py scrape_osm --cities Ratlam Sagar Satna`

You can also add data by pasting JSON into the dashboard's import box.

---

## Step 5: Start the backend

```cmd
python manage.py runserver
```

Leave this window open. Test it by opening these in your browser:
- http://127.0.0.1:8000/health shows `{"status": "ok"}`
- http://127.0.0.1:8000/api/dashboard/summary shows your totals

---

## Step 6: Start the frontend

Open a **second** cmd window:

```cmd
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open the address it prints (normally http://localhost:5173).
The frontend `.env` holds one line, `VITE_API_URL=http://127.0.0.1:8000/api`. Change it only if your backend runs on a different port, and **restart `npm run dev`** after any change.

---

## Troubleshooting (find your error message)

| What you see | Why | Fix |
|---|---|---|
| `Access denied for user 'root'@'localhost'` | Wrong `DB_PASSWORD` or `DB_USER` | Fix `.env`, save, restart. Test the same password in MySQL Workbench. |
| `Unknown database 'business_dashboard'` | Step 1 not done, or `DB_NAME` is different | Create the database, or fix `DB_NAME`. |
| `Can't connect to MySQL server on 'localhost'` | MySQL is not running, or wrong `DB_PORT` | Press Win+R, run `services.msc`, start "MySQL80". Check the port in Workbench. |
| `.env` changes seem ignored | File is `.env.txt`, is in the wrong folder, or the server was not restarted | Put `.env` next to `manage.py`, show file extensions, restart. |
| `ModuleNotFoundError: No module named 'django'` (or `rest_framework`) | The virtual environment is not active | Run `.venv\Scripts\activate`, then `pip install -r requirements.txt`. |
| `'python' is not recognized` | Python not on PATH | Use `py` instead, or reinstall Python and tick "Add to PATH". |
| `Table 'listing_master' doesn't exist` | Migrations not run | Run `python manage.py migrate`. |
| Dashboard says "Could not connect to the API" | Backend not running, or wrong port in `VITE_API_URL` | Start `runserver`, open `/health` in the browser, restart the frontend. |
| Browser console says "blocked by CORS policy" | `CORS_ORIGINS` does not match the frontend address | Make it exactly the address in your browser (for example `http://localhost:5173`), no slash at the end, then restart the backend. |
| Scraper prints "could not download" for a city | Internet problem, or the free OpenStreetMap server is busy (error 429 or 504) | Wait a minute and run it again. Cities that worked are not repeated. |
| Charts show nothing | The database is empty | Run Step 4, then click Refresh on the dashboard. |
| `npm` is not recognized | Node.js not installed | Install Node.js 18 or newer, then open a new cmd window. |

---

## API endpoints

| Method | Endpoint | What it does |
|---|---|---|
| GET | `/health` | Check the API is running |
| POST | `/api/listings/bulk` | Insert a JSON list of listings (max 5000) |
| GET | `/api/listings` | List, filter (`city`, `category`, `source`), search (`search`), paginate (`limit`, `offset`) |
| GET | `/api/listings/{id}` | One listing |
| GET | `/api/dashboard/summary` | Totals for the four cards |
| GET | `/api/dashboard/city-wise` | Count per city |
| GET | `/api/dashboard/category-wise` | Count per category |
| GET | `/api/dashboard/source-wise` | Count per source |

Bulk insert needs these fields per listing: `business_name`, `category`, `city`, `address`, `source` (and optional `phone`).

## Run the tests

```cmd
cd backend
.venv\Scripts\activate
pytest
```

More detail: `backend/README.md` (code layout) and `backend/SCRAPING_GUIDE.md` (how the scraper works).

## Notes

- Data comes from OpenStreetMap. Keep the credit "© OpenStreetMap contributors (ODbL)" if you share it.
- Never share or upload your `.env` file, it contains your database password.