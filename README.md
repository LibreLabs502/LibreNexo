# LibreNexo

SaaS web de LibreLabs para pequeñas y medianas empresas. Reúne **CRM y gestión
comercial con inventario** en una sola plataforma: contactos, catálogo,
cotizaciones, compras, inventario, ventas y pagos, accesibles desde un navegador.

Es **un proyecto Django con varias apps** que comparten una misma base de datos.
Un usuario puede trabajar en distintas empresas mediante **membresías** con roles
(administrador, vendedor, bodeguero). CRM e inventario son módulos del mismo
producto, no proyectos independientes.

## Stack

- **Python** 3.x
- **Django** 6.1
- **Django REST Framework** 3.18
- **Simple JWT** (autenticación por tokens)
- **PostgreSQL** (driver `psycopg` 3)

Las versiones exactas están en `backend/requirements.txt`.

## Requisitos previos

- Python 3.x y `pip`
- PostgreSQL corriendo en local
- Una base de datos creada (por defecto el proyecto usa `librenexo`)

## Instalación

Desde la raíz del proyecto:

```sh
# Crear y activar el entorno virtual
python -m venv .venv
source .venv/bin/activate

# Instalar dependencias
python -m pip install -r backend/requirements.txt
```

## Configuración

La configuración de Django vive en `backend/config/settings.py`. La base de datos
se configura allí (PostgreSQL en `localhost:5432`). Los secretos y variables de
entorno locales van en `backend/.env`, que **está ignorado por git** y no debe
subirse al repositorio.

## Ejecutar el proyecto

```sh
source .venv/bin/activate

# Verificar que no haya errores de configuración
python backend/manage.py check

# Crear/aplicar migraciones
python backend/manage.py makemigrations
python backend/manage.py migrate

# (Opcional) crear un superusuario para el admin
python backend/manage.py createsuperuser

# Levantar el servidor de desarrollo
python backend/manage.py runserver
```

El servidor queda en `http://localhost:8000`. El admin de Django está en
`http://localhost:8000/admin/`.

## Ejecutar las pruebas

Las pruebas usan una base de datos de prueba aparte (no tocan `librenexo`):

```sh
python backend/manage.py test accounts companies contacts catalog quotations purchases inventory sales payments
```

## Estructura del proyecto

```
LibreNexo/
├── backend/
│   ├── config/        # Configuración y URLs principales de Django
│   ├── accounts/      # Usuario (AbstractUser), registro y login/refresh JWT
│   ├── companies/     # Company y Membership (roles por empresa)
│   ├── contacts/      # Contact (clientes, proveedores o ambos)
│   ├── catalog/       # Category, Product y Warehouse
│   ├── quotations/    # Quotation y QuotationItem (cotizaciones)
│   ├── purchases/     # Purchase y PurchaseItem (compras)
│   ├── inventory/     # Lot e InventoryMovement (lotes y movimientos de stock)
│   ├── sales/         # Sale y SaleItem (ventas)
│   ├── payments/      # Payment (pagos de ventas o compras)
│   └── manage.py
├── models             # Diseño de entidades en texto (referencia de planificación)
├── AGENTS.md          # Guía para agentes de IA
└── README.md
```

Todas las apps anteriores están habilitadas en `INSTALLED_APPS` e implementadas
con su CRUD, pruebas y aislamiento por empresa.

## Autenticación

La API usa **JWT** (Simple JWT). El flujo es:

1. **Registrarse** en `POST /auth/register/` (crea solo el usuario).
2. **Iniciar sesión** en `POST /auth/login/` → devuelve `access` y `refresh`.
3. Enviar el token en cada petición:

   ```
   Authorization: Bearer <access_token>
   ```

4. Cuando el `access` expire, renovarlo en `POST /auth/token/refresh/`.

## Endpoints

Todas las rutas de negocio requieren autenticación. El detalle con ejemplos está
en [`docs/api.md`](docs/api.md).

| Método | Ruta | Descripción |
| ------ | ---- | ----------- |
| POST | `/auth/register/` | Registrar usuario |
| POST | `/auth/login/` | Login (obtiene tokens JWT) |
| POST | `/auth/token/refresh/` | Renovar token de acceso |
| GET/POST | `/companies/company/` | Listar / crear empresas |
| GET/PATCH/DELETE | `/companies/company/<id>/` | Ver / editar / borrar empresa |
| GET/POST | `/contacts/contact/` | Listar / crear contactos |
| GET/PATCH/DELETE | `/contacts/contact/<id>/` | Ver / editar / borrar contacto |
| GET/POST | `/catalog/category/` | Listar / crear categorías |
| GET/PATCH/DELETE | `/catalog/category/<id>/` | Ver / editar / borrar categoría |
| GET/POST | `/catalog/product/` | Listar / crear productos |
| GET/PATCH/DELETE | `/catalog/product/<id>/` | Ver / editar / borrar producto |
| GET/POST | `/catalog/warehouse/` | Listar / crear bodegas |
| GET/PATCH/DELETE | `/catalog/warehouse/<id>/` | Ver / editar / borrar bodega |
| GET/POST | `/quotations/quotation/` | Listar / crear cotizaciones (con items) |
| GET/PATCH/DELETE | `/quotations/quotation/<id>/` | Ver / editar / borrar cotización |
| GET/POST | `/purchases/purchase/` | Listar / crear compras (con items) |
| GET/PATCH/DELETE | `/purchases/purchase/<id>/` | Ver / editar / borrar compra |
| GET/POST | `/inventory/lot/` | Listar / crear lotes |
| GET/PATCH | `/inventory/lot/<id>/` | Ver / editar lote (no se borra) |
| GET/POST | `/inventory/movement/` | Listar / registrar movimientos de stock |
| GET | `/inventory/movement/<id>/` | Ver movimiento (inmutable) |
| GET/POST | `/sales/sale/` | Listar / crear ventas (con items) |
| GET/PATCH/DELETE | `/sales/sale/<id>/` | Ver / editar / borrar venta |
| GET/POST | `/payments/payment/` | Listar / crear pagos |
| GET/PATCH/DELETE | `/payments/payment/<id>/` | Ver / editar / borrar pago |

> El doble prefijo (`/companies/company/`, `/contacts/contact/`, etc.) es el
> resultado del `include()` + `DefaultRouter` que usa el proyecto.

## Modelos de datos

| Modelo | App | Campos principales |
| ------ | --- | ------------------ |
| `User` | accounts | `username`, `email`, `full_name`, `password` |
| `Company` | companies | `name`, `nit`, `phone`, `address`, `slug`, `currency`, `is_active` |
| `Membership` | companies | `company`, `user`, `role` (`ADMINISTRATOR`, `SELLER`, `WHAREHOUSE`) |
| `Contact` | contacts | `company`, `full_name`, `nit`, `phone_number`, `email`, `address`, `role` (`CUSTOMER`, `SUPPLIER`, `BOTH`), `is_active` |
| `Category` | catalog | `company`, `name`, `description`, `is_active` |
| `Product` | catalog | `company`, `category` (opcional), `code`, `name`, `description`, `unit`, `purchase_price`, `sale_price`, `min_stock`, `is_active` |
| `Warehouse` | catalog | `company`, `name`, `address`, `is_active` |
| `Quotation` | quotations | `company`, `customer`, `created_by`, `number` (`COT-XXXX`), `date`, `expiration_date`, `status` (`DRAFT`, `SENT`, `ACCEPTED`, `REJECTED`, `EXPIRED`), `terms`, `notes`, `total` |
| `QuotationItem` | quotations | `quotation`, `product`, `description`, `quantity`, `unit_price`, `subtotal` |
| `Purchase` | purchases | `company`, `supplier`, `warehouse`, `created_by`, `number` (`COM-XXXX`), `supplier_reference`, `date`, `status` (`DRAFT`, `RECEIVED`, `CANCELLED`), `notes`, `total` |
| `PurchaseItem` | purchases | `purchase`, `product`, `description`, `quantity`, `unit_cost`, `subtotal` |
| `Lot` | inventory | `company`, `product`, `warehouse`, `purchase_item` (opcional), `code`, `initial_quantity`, `total_cost`, `sale_price`, `entry_date`, `notes` |
| `InventoryMovement` | inventory | `lot`, `sale_item` (opcional), `created_by`, `type` (`INBOUND`, `OUTBOUND`, `ADJUSTMENT`), `quantity` (positiva/negativa), `date`, `reason` |
| `Sale` | sales | `company`, `customer` (opcional), `quotation` (opcional), `warehouse`, `created_by`, `number` (`VEN-XXXX`), `date`, `status` (`DRAFT`, `CONFIRMED`, `DELIVERED`, `CANCELLED`), `notes`, `total` |
| `SaleItem` | sales | `sale`, `product`, `lot`, `description`, `quantity`, `unit_price`, `subtotal` |
| `Payment` | payments | `company`, `sale` o `purchase` (exactamente uno), `created_by`, `type` (`PAYMENT`, `REFUND`), `amount`, `method` (`CASH`, `TRANSFER`, `CARD`, `OTHER`), `date`, `reference`, `status` (`RECORDED`, `VOIDED`) |

Todos los modelos de negocio incluyen `created_at` (`auto_now_add`) y
`updated_at` (`auto_now`).

## Cómo funciona el flujo comercial

**Comprar → recibir → cotizar → vender → entregar → actualizar existencias**

1. Se crea una **compra** con sus ítems; al marcarla como `RECEIVED` el servidor
   crea un **lote** (con su costo) por ítem y un movimiento de **entrada** de
   stock. Esta operación es idempotente: guardar la compra de nuevo no duplica
   la mercadería.
2. El **stock actual** de un lote se calcula como la suma de sus movimientos
   (entradas positivas, salidas negativas). Nunca se guarda aparte.
3. Una **venta** referencia el lote del que se vende. Un borrador o una venta
   confirmada **no descuentan stock**; solo al marcarla `DELIVERED` se registra
   la salida (también idempotente, y valida que haya stock suficiente).
4. Un **pago** se asocia a exactamente una venta **o** una compra (nunca a ambas,
   nunca a ninguna).

## Reglas de negocio implementadas

- **Aislamiento por empresa**: un usuario solo ve y modifica los datos de las
  empresas donde tiene una `Membership`. Aplica a todos los módulos de negocio
  (lectura y escritura; devuelve `403` si la empresa es ajena).
- **No confiar en IDs del cliente**: al crear o editar, se valida en el servidor
  que el usuario sea miembro de la empresa indicada.
- **`created_by` siempre del servidor**: se toma del usuario autenticado, nunca
  del cliente.
- **Importes y cantidades** con `DecimalField` (nunca `float`).
- **Códigos y FKs consistentes**: código de producto único por empresa; la
  categoría, proveedor, bodega, cliente, cotización, productos y lotes de cada
  documento deben pertenecer a la misma empresa (y el lote a su producto).
- **Totales calculados en el servidor**: `subtotal = cantidad × precio` y el
  total del documento es la suma de sus subtotales.
- **Stock calculado desde movimientos**: los movimientos son la única fuente de
  verdad; nunca se guarda el stock aparte. El stock nunca queda negativo.
- **Movimientos inmutables**: no se editan ni borran; los errores se corrigen con
  movimientos compensatorios. Los lotes tampoco se borran.
- **Pagos con objetivo único**: exactamente una venta o una compra, nunca ambas
  ni ninguna.

## Flujo de usuarios y empresas

1. La persona se registra y crea **solo su usuario**.
2. Después crea su empresa.
3. Al crear la empresa, el servidor debe crear la membresía de administrador del
   creador dentro de una transacción. *(Pendiente: hoy la membresía se crea
   manualmente; ver `AGENTS.md`.)*
4. El administrador gestiona usuarios y roles dentro de su empresa.

## Documentación adicional

- [`docs/api.md`](docs/api.md): referencia de la API con ejemplos de curl,
  incluido un recorrido completo del flujo comercial.
- [`AGENTS.md`](AGENTS.md): guía de colaboración y reglas del proyecto.
