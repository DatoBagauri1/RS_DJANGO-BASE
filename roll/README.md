# Roll Web App

A Django-based restaurant menu and ordering web application. The project uses SQLite for storage, JSON menu data import, and the Django admin for management.

## Requirements

- Python 3.12+ (tested with 3.12.10)
- Django 5.2.1

## Setup

1. Create a virtual environment:
   - Windows:
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```

2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

3. Apply migrations:
   ```powershell
   python manage.py migrate
   ```

4. Create a Django superuser for admin access:
   ```powershell
   python manage.py createsuperuser
   ```

5. Sync the JSON menu into the database:
   ```powershell
   python manage.py sync_menu
   ```

6. Start the development server:
   ```powershell
   cd roll
   python manage.py runserver
   ```

7. Open the site in your browser:
   - Frontend: http://127.0.0.1:8000/
   - Admin: http://127.0.0.1:8000/admin/

## What to check in the admin

Visit `/admin/` and log in with the superuser account.

### Check these models

- `Categories`
  - Confirm each category name is correct and unique.
  - Categories appear in the menu sections.

- `Products`
  - Confirm product name, category, price, description, and image URL.
  - Each product is linked to the correct category.
  - `Product` entries are used in the storefront, cart, and order pages.

- `Orders`
  - Confirm order information, customer details, payment method, and status.
  - Order items are stored inline under each order.
  - Use the `status` field to track order progress.

- `Carts`
  - Review guest carts and authenticated user carts if needed.
  - Cart items are visible inline.

### Admin details

- `Category` admin shows products inline for fast editing.
- `Product` admin supports search by name/description and filtering by category.
- `Order` admin supports filtering by `status` and `created_at`.

## How to add or update products via JSON

The menu data is stored in `app/data/menu.json`.

### JSON structure

Each entry in the file must look like this:

```json
[
  {
    "category": "Rolls",
    "items": [
      {
        "name": "Philadelphia with cream-cheese",
        "price": 39.00,
        "description": "Rice, salmon, cream cheese, ginger, wasabi, soy sauce",
        "image": "https://example.com/image.jpg"
      }
    ]
  }
]
```

Fields:
- `category`: string, category name
- `items`: list of products in that category
- `name`: product name
- `price`: numeric price
- `description`: product description
- `image`: image URL (optional)

### Add a new product

1. Open `app/data/menu.json`.
2. Find the category you want to add the product to.
3. Add a new product object inside that category's `items` array.
4. Save the file.
5. Run:
   ```powershell
   python manage.py sync_menu
   ```

### Add a new category

Add a new object with `category` and an `items` list.

Example:

```json
{
  "category": "Pokes",
  "items": [
    {
      "name": "Avocado Poke",
      "price": 29.00,
      "description": "Rice, avocado, soy sauce, sesame",
      "image": "https://example.com/avocado-poke.jpg"
    }
  ]
}
```

### Notes about the sync process

- Running `python manage.py sync_menu`:
  - Creates missing categories.
  - Creates new products.
  - Updates existing product price, description, and image if changed.
  - Removes products that are no longer listed in `menu.json` only if they are not referenced by any orders.
  - Removes categories that become empty and are not in use.

- If you update products directly in the Django admin but later run `sync_menu`, the JSON file is the source of truth and may overwrite admin changes to price/description/image.

## Useful commands

- `python manage.py makemigrations` — create new migrations after changing models
- `python manage.py migrate` — apply migrations
- `python manage.py createsuperuser` — create admin user
- `python manage.py sync_menu` — import `app/data/menu.json` into the database
- `python manage.py runserver` — run the development server

## Notes

- This project uses SQLite by default at `db.sqlite3`.
- Static files are served from `app/static` and `STATIC_URL = '/static/'`.
- Media files are configured to use `media/` via `MEDIA_ROOT`.
- The app is configured for development with `DEBUG = True`.
