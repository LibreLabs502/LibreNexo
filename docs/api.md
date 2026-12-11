# API de LibreNexo

Ejemplos de peticiones a la API con `curl`. Todas las rutas de negocio requieren
autenticación JWT (`Authorization: Bearer <access_token>`).

Base: `http://localhost:8000`

> Nota: el doble prefijo (`/companies/company/`, `/contacts/contact/`,
> `/catalog/category/`, etc.) es el resultado del `include()` + `DefaultRouter`.

## 1. Autenticación

### Registrar usuario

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

Respuesta `201` con los datos del usuario (sin contraseña).

### Login (obtener tokens)

```sh
curl -X POST http://localhost:8000/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username": "ana", "password": "Pass1234!"}'
```

Respuesta `200`:

```json
{ "refresh": "...", "access": "..." }
```

Guarda el `access` para las siguientes peticiones:

```sh
TOKEN="pega_aqui_el_access_token"
```

### Renovar token de acceso

```sh
curl -X POST http://localhost:8000/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "pega_aqui_el_refresh_token"}'
```

## 2. Empresas (`/companies/company/`)

### Crear empresa

```sh
curl -X POST http://localhost:8000/companies/company/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name": "Ferreteria Central", "nit": "1234567890", "phone": "555-1234", "currency": "USD"}'
```

### Listar / ver / editar / borrar

```sh
curl http://localhost:8000/companies/company/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/companies/company/1/ -H "Authorization: Bearer $TOKEN"

curl -X PATCH http://localhost:8000/companies/company/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"phone": "555-9999"}'

curl -X DELETE http://localhost:8000/companies/company/1/ \
  -H "Authorization: Bearer $TOKEN"
```

> **Pendiente:** al crear una empresa todavía no se crea automáticamente la
> membresía del administrador. Mientras tanto, crea la membresía una vez por
> shell para poder usar contactos y catálogo:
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

## 3. Contactos (`/contacts/contact/`)

Un contacto puede ser cliente (`CUSTOMER`), proveedor (`SUPPLIER`) o ambos
(`BOTH`).

### Crear contacto

```sh
curl -X POST http://localhost:8000/contacts/contact/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "company": 1,
    "full_name": "Juan Perez",
    "nit": "9876543",
    "phone_number": "555-0001",
    "email": "juan@example.com",
    "role": "CUSTOMER"
  }'
```

### Listar / ver / editar / borrar

```sh
curl http://localhost:8000/contacts/contact/ -H "Authorization: Bearer $TOKEN"
curl http://localhost:8000/contacts/contact/1/ -H "Authorization: Bearer $TOKEN"

curl -X PATCH http://localhost:8000/contacts/contact/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"phone_number": "555-9999"}'

curl -X DELETE http://localhost:8000/contacts/contact/1/ \
  -H "Authorization: Bearer $TOKEN"
```

## 4. Categorías (`/catalog/category/`)

```sh
# Crear
curl -X POST http://localhost:8000/catalog/category/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "name": "Herramientas", "description": "Herramientas de mano"}'

# Listar
curl http://localhost:8000/catalog/category/ -H "Authorization: Bearer $TOKEN"

# Editar
curl -X PATCH http://localhost:8000/catalog/category/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"description": "Herramientas y accesorios"}'

# Borrar
curl -X DELETE http://localhost:8000/catalog/category/1/ \
  -H "Authorization: Bearer $TOKEN"
```

## 5. Productos (`/catalog/product/`)

`purchase_price`, `sale_price` y `min_stock` son decimales (enviar como string).
El `code` debe ser único dentro de la empresa y la `category` (opcional) debe
pertenecer a la misma empresa.

```sh
# Crear
curl -X POST http://localhost:8000/catalog/product/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{
    "company": 1,
    "category": 1,
    "code": "P-001",
    "name": "Martillo",
    "description": "Martillo de acero",
    "unit": "unit",
    "purchase_price": "10.50",
    "sale_price": "15.00",
    "min_stock": "5"
  }'

# Listar
curl http://localhost:8000/catalog/product/ -H "Authorization: Bearer $TOKEN"

# Editar
curl -X PATCH http://localhost:8000/catalog/product/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"sale_price": "18.00"}'

# Borrar
curl -X DELETE http://localhost:8000/catalog/product/1/ \
  -H "Authorization: Bearer $TOKEN"
```

## 6. Bodegas (`/catalog/warehouse/`)

```sh
# Crear
curl -X POST http://localhost:8000/catalog/warehouse/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"company": 1, "name": "Bodega Central", "address": "Zona 1"}'

# Listar
curl http://localhost:8000/catalog/warehouse/ -H "Authorization: Bearer $TOKEN"

# Editar
curl -X PATCH http://localhost:8000/catalog/warehouse/1/ \
  -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" \
  -d '{"address": "Zona 2"}'

# Borrar
curl -X DELETE http://localhost:8000/catalog/warehouse/1/ \
  -H "Authorization: Bearer $TOKEN"
```

## Aislamiento por empresa

Un usuario solo ve y modifica datos de las empresas donde tiene `Membership`.
Si intentas crear o editar un recurso con una `company` de la que no eres
miembro, la API responde `403 Forbidden`. Si no tienes membresía en ninguna
empresa, los listados devuelven `[]`.

## Consejos

- Para ver las respuestas formateadas, añade `| python -m json.tool` al final de
  cada `curl`.
- Los datos creados con estos ejemplos quedan en la base de datos real
  (`librenexo`).
