# LibreNexo

SaaS web de LibreLabs para pequeñas y medianas empresas. Reúne **CRM y gestión
comercial con inventario** en una sola plataforma: contactos, catálogo,
cotizaciones, ventas, compras, inventario y pagos, accesibles desde un navegador.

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

## Estructura del proyecto

```
LibreNexo/
├── backend/
│   ├── config/        # Configuración y URLs principales de Django
│   ├── accounts/      # Usuario (AbstractUser), registro y login/refresh JWT
│   ├── companies/     # Company y Membership (roles por empresa)
│   ├── contacts/      # Contact (clientes, proveedores o ambos)
│   ├── catalog/       # Category, Product y Warehouse
│   ├── inventory/     # (esqueleto) lotes y movimientos de inventario
│   ├── purchases/     # (esqueleto) compras
│   ├── quotations/    # (esqueleto) cotizaciones
│   ├── payments/      # (esqueleto) pagos
│   └── manage.py
├── models             # Diseño de entidades en texto (referencia de planificación)
├── AGENTS.md          # Guía para agentes de IA
└── README.md
```

> Solo `accounts`, `companies`, `contacts` y `catalog` están habilitadas en
> `INSTALLED_APPS` e implementadas. El resto son apps creadas como esqueleto.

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

Todos los modelos de negocio incluyen `created_at` (`auto_now_add`) y
`updated_at` (`auto_now`).

## Reglas de negocio implementadas

- **Aislamiento por empresa**: un usuario solo ve y modifica los datos de las
  empresas donde tiene una `Membership`. Esto aplica a `contacts` y `catalog`
  (lectura y escritura; devuelve `403` si la empresa es ajena).
- **No confiar en IDs del cliente**: al crear o editar, se valida en el servidor
  que el usuario sea miembro de la empresa indicada.
- **Importes y cantidades** con `DecimalField` (nunca `float`).
- **Código de producto único por empresa**.
- La **categoría de un producto** debe pertenecer a la misma empresa.

## Flujo de usuarios y empresas

1. La persona se registra y crea **solo su usuario**.
2. Después crea su empresa.
3. Al crear la empresa, el servidor debe crear la membresía de administrador del
   creador dentro de una transacción. *(Pendiente: hoy la membresía se crea
   manualmente; ver `AGENTS.md`.)*
4. El administrador gestiona usuarios y roles dentro de su empresa.

## Documentación adicional

- [`docs/api.md`](docs/api.md): ejemplos de peticiones a la API (curl).
- [`AGENTS.md`](AGENTS.md): guía de colaboración y reglas del proyecto.
