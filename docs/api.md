# LibreNexo API

`curl` examples for every endpoint. All business routes require JWT
authentication (`Authorization: Bearer <access_token>`).

Base URL: `http://localhost:8000`

> Note: the double prefix (`/companies/company/`, `/contacts/contact/`, etc.)
> is the result of the `include()` + `DefaultRouter` setup.

## 1. Authentication

### Register a user

```sh
curl -X POST http://localhost:8000/auth/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "ana",
    "email": "ana@example.com",
    "full_name": "Ana Lopez",
    "password": "Pass1234!",
    "confirm_password": "Pass1234!"
  }'
```

Returns `201` with the user data (no password).

### Login (get tokens)

```sh
curl -X POST http://localhost:8000/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "ana", "password": "Pass1234!"}'
```

Returns `200`:

```json
{ "refresh": "...", "access": "..." }
```

Save the `access` token for the next requests:

```sh
TOKEN="paste_the_access_token_here"
```

### Refresh the access token

```sh
curl -X POST http://localhost:8000/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "paste_the_refresh_token_here"}'
```

## 2. Companies (`/companies/company/`)

### Create a company

```sh
curl -X POST http://localhost:8000/companies/company/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name": "Central Hardware", "nit": "1234567890", "phone": "555-1234", "currency": "USD"}'
```

### List / retrieve / update / delete

```sh
curl http://localhost:8000/companies/company/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/companies/company/1/ -H "Authorization: Bearer $TOKEN"

curl -X PATCH http://localhost:8000/companies/company/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"phone": "555-9999"}'

curl -X DELETE http://localhost:8000/companies/company/1/ \
  -H "Authorization: Bearer $TOKEN"
```

> **Pending:** creating a company does not automatically create the owner's
> administrator membership yet. Create it once via the shell to use the other
> modules:
>
> ```sh
> python backend/manage.py shell -c "
> from django.contrib.auth import get_user_model
> from companies.models import Company, Membership
> u = get_user_model().objects.get(username='ana')
> e = Company.objects.get(id=1)
> Membership.objects.create(company=e, user=u, role='ADMINISTRATOR')
> "
> ```

## 3. Contacts (`/contacts/contact/`)

A contact can be a customer (`CUSTOMER`), a supplier (`SUPPLIER`) or both
(`BOTH`).

```sh
# Create
curl -X POST http://localhost:8000/contacts/contact/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{
    "company": 1,
    "full_name": "Juan Perez",
    "nit": "9876543",
    "phone_number": "555-0001",
    "email": "juan@example.com",
    "role": "CUSTOMER"
  }'

# List / retrieve
curl http://localhost:8000/contacts/contact/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/contacts/contact/1/ -H "Authorization: Bearer $TOKEN"

# Update
curl -X PATCH http://localhost:8000/contacts/contact/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"phone_number": "555-9999"}'

# Delete
curl -X DELETE http://localhost:8000/contacts/contact/1/ \
  -H "Authorization: Bearer $TOKEN"
```

## 4. Catalog

### Categories (`/catalog/category/`)

```sh
curl -X POST http://localhost:8000/catalog/category/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "name": "Tools", "description": "Hand tools"}'

curl http://localhost:8000/catalog/category/ -H "Authorization: Bearer $TOKEN"

curl -X PATCH http://localhost:8000/catalog/category/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"description": "Tools and accessories"}'

curl -X DELETE http://localhost:8000/catalog/category/1/ \
  -H "Authorization: Bearer $TOKEN"
```

### Products (`/catalog/product/`)

`purchase_price`, `sale_price` and `min_stock` are decimals (send them as
strings). The `code` must be unique within the company and the optional
`category` must belong to the same company.

```sh
curl -X POST http://localhost:8000/catalog/product/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{
    "company": 1,
    "category": 1,
    "code": "P-001",
    "name": "Hammer",
    "description": "Steel hammer",
    "unit": "unit",
    "purchase_price": "10.50",
    "sale_price": "15.00",
    "min_stock": "5"
  }'

curl http://localhost:8000/catalog/product/ -H "Authorization: Bearer $TOKEN"

curl -X PATCH http://localhost:8000/catalog/product/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"sale_price": "18.00"}'

curl -X DELETE http://localhost:8000/catalog/product/1/ \
  -H "Authorization: Bearer $TOKEN"
```

### Warehouses (`/catalog/warehouse/`)

```sh
curl -X POST http://localhost:8000/catalog/warehouse/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "name": "Main Warehouse", "address": "Zone 1"}'

curl http://localhost:8000/catalog/warehouse/ -H "Authorization: Bearer $TOKEN"

curl -X PATCH http://localhost:8000/catalog/warehouse/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"address": "Zone 2"}'

curl -X DELETE http://localhost:8000/catalog/warehouse/1/ \
  -H "Authorization: Bearer $TOKEN"
```

## 5. Quotations (`/quotations/quotation/`)

A quotation holds nested `items`. `unit_price` defaults to the product's sale
price and `description` to the product name when omitted. `total` and each
`subtotal` are computed by the server. The `number` (`COT-XXXX`) is
auto-generated per company, and `created_by` is always the authenticated user.

```sh
# Create with items
curl -X POST http://localhost:8000/quotations/quotation/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{
    "company": 1,
    "customer": 1,
    "date": "2026-12-12",
    "expiration_date": "2026-12-27",
    "items": [
      {"product": 1, "quantity": "2", "unit_price": "15.00"},
      {"product": 1, "quantity": "3"}
    ]
  }'

# List / retrieve
curl http://localhost:8000/quotations/quotation/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/quotations/quotation/1/ -H "Authorization: Bearer $TOKEN"

# Update (replaces items and recalculates the total)
curl -X PATCH http://localhost:8000/quotations/quotation/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"status": "SENT"}'

curl -X DELETE http://localhost:8000/quotations/quotation/1/ \
  -H "Authorization: Bearer $TOKEN"
```

Statuses: `DRAFT`, `SENT`, `ACCEPTED`, `REJECTED`, `EXPIRED`. A quotation never
affects stock.

## 6. Purchases (`/purchases/purchase/`)

A purchase has nested `items`. `unit_cost` defaults to the product's purchase
price. Marking a purchase as `RECEIVED` creates one lot per item (with its
cost) plus an inbound stock movement. This operation is **idempotent**: saving
the purchase again never duplicates stock.

```sh
# Create
curl -X POST http://localhost:8000/purchases/purchase/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{
    "company": 1,
    "supplier": 2,
    "warehouse": 1,
    "supplier_reference": "INV-2026-001",
    "items": [
      {"product": 1, "quantity": "4"},
      {"product": 1, "quantity": "10", "unit_cost": "9.00"}
    ]
  }'

# List / retrieve
curl http://localhost:8000/purchases/purchase/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/purchases/purchase/1/ -H "Authorization: Bearer $TOKEN"

# Mark as received -> creates lots + inbound movements
curl -X PATCH http://localhost:8000/purchases/purchase/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"status": "RECEIVED"}'

# Delete
curl -X DELETE http://localhost:8000/purchases/purchase/1/ \
  -H "Authorization: Bearer $TOKEN"
```

Statuses: `DRAFT`, `RECEIVED`, `CANCELLED`.

## 7. Inventory

### Lots (`/inventory/lot/`)

A lot is a batch of a product in a warehouse. `current_quantity` is computed as
the sum of its movements (single source of truth, never stored separately) and
`unit_cost` as `total_cost / initial_quantity`. Lots are never deleted; stock
corrections are done with movements.

```sh
# Create manually (generates an initial inbound movement)
curl -X POST http://localhost:8000/inventory/lot/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{
    "company": 1,
    "product": 1,
    "warehouse": 1,
    "initial_quantity": "10",
    "total_cost": "100.00",
    "sale_price": "15.00"
  }'

# List / retrieve (current_quantity and unit_cost are included)
curl http://localhost:8000/inventory/lot/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/inventory/lot/1/ -H "Authorization: Bearer $TOKEN"

# Update (e.g. adjust the sale price)
curl -X PATCH http://localhost:8000/inventory/lot/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"sale_price": "16.00"}'
```

### Movements (`/inventory/movement/`)

Types: `INBOUND` (positive quantity), `OUTBOUND` (the server stores it as
negative) and `ADJUSTMENT` (signed). The stock can never go negative.
Movements are immutable: they cannot be updated or deleted; corrections are
done with compensating movements.

```sh
# Register a movement (e.g. an outbound sale of stock)
curl -X POST http://localhost:8000/inventory/movement/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"lot": 1, "type": "OUTBOUND", "quantity": "3", "reason": "Correction"}'

# List / retrieve the history
curl http://localhost:8000/inventory/movement/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/inventory/movement/1/ -H "Authorization: Bearer $TOKEN"
```

## 8. Sales (`/sales/sale/`)

A sale has nested `items`, and **each item references the lot it sells from**.
`unit_price` defaults to the lot's sale price. Outbound stock is only recorded
when the sale is marked as `DELIVERED` (drafts and confirmed sales do not
deduct stock). The delivery is **idempotent** and validates there is enough
stock.

```sh
# Create
curl -X POST http://localhost:8000/sales/sale/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{
    "company": 1,
    "customer": 1,
    "warehouse": 1,
    "items": [{"product": 1, "lot": 1, "quantity": "2"}]
  }'

# List / retrieve
curl http://localhost:8000/sales/sale/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/sales/sale/1/ -H "Authorization: Bearer $TOKEN"

# Deliver -> registers outbound stock (repeated calls do not deduct twice)
curl -X PATCH http://localhost:8000/sales/sale/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"status": "DELIVERED"}'

# Delete
curl -X DELETE http://localhost:8000/sales/sale/1/ \
  -H "Authorization: Bearer $TOKEN"
```

Statuses: `DRAFT`, `CONFIRMED`, `DELIVERED`, `CANCELLED`.

## 9. Payments (`/payments/payment/`)

A payment references **exactly one** of a sale or a purchase (never both,
never neither), and it must belong to the same company. `amount` must be
positive.

```sh
# Pay a sale
curl -X POST http://localhost:8000/payments/payment/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "sale": 1, "amount": "100.00", "method": "TRANSFER", "reference": "TRX-001"}'

# Pay a purchase
curl -X POST http://localhost:8000/payments/payment/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "purchase": 1, "amount": "40.00", "method": "CASH"}'

# List / retrieve
curl http://localhost:8000/payments/payment/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/payments/payment/1/ -H "Authorization: Bearer $TOKEN"

# Void a payment (do not delete it)
curl -X PATCH http://localhost:8000/payments/payment/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"status": "VOIDED"}'

# Delete
curl -X DELETE http://localhost:8000/payments/payment/1/ \
  -H "Authorization: Bearer $TOKEN"
```

Types: `PAYMENT`, `REFUND`. Methods: `CASH`, `TRANSFER`, `CARD`, `OTHER`.
Statuses: `RECORDED`, `VOIDED`.

## 10. Full workflow

A complete commerce cycle, step by step. Replace the IDs with the ones returned
by each response.

```sh
# 1. Create the product (see section 4)
# 2. Create the supplier contact and the warehouse (see sections 3 and 4)

# 3. Buy stock
curl -X POST http://localhost:8000/purchases/purchase/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "supplier": 2, "warehouse": 1,
       "items": [{"product": 1, "quantity": "10"}]}'
# -> purchase id (e.g. 1)

# 4. Receive it -> creates a lot with 10 units
curl -X PATCH http://localhost:8000/purchases/purchase/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"status": "RECEIVED"}'

# 5. Check the lot (current_quantity = 10)
curl http://localhost:8000/inventory/lot/ -H "Authorization: Bearer $TOKEN"

# 6. Sell from that lot
curl -X POST http://localhost:8000/sales/sale/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "customer": 1, "warehouse": 1,
       "items": [{"product": 1, "lot": 1, "quantity": "3"}]}'
# -> sale id (e.g. 1)

# 7. Deliver it -> stock becomes 7
curl -X PATCH http://localhost:8000/sales/sale/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"status": "DELIVERED"}'

# 8. Verify the stock and the movements history
curl http://localhost:8000/inventory/lot/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/inventory/movement/ -H "Authorization: Bearer $TOKEN"

# 9. Record the customer's payment
curl -X POST http://localhost:8000/payments/payment/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "sale": 1, "amount": "45.00", "method": "CASH"}'
```

## Company isolation

A user only sees and modifies data of the companies where they have a
`Membership`. If you try to create or edit a resource with a `company` you do
not belong to, the API returns `403 Forbidden`. If you have no membership at
all, list endpoints return `[]`. Related records (customers, suppliers,
warehouses, products, lots, quotations) must belong to the same company as the
document.

## Tips

- Append `| python -m json.tool` to any `curl` to pretty-print the response.
- Data created with these examples is written to the real database
  (`librenexo`).
