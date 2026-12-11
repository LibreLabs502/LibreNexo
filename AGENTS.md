# LibreNexo — guía para agentes de IA

## Qué es el proyecto

LibreNexo es un SaaS web de LibreLabs para pequeñas y medianas empresas.
Reunirá CRM y gestión comercial con inventario en una sola plataforma.
El cliente necesita controlar sus datos, cotizaciones, ventas, compras e
inventario y acceder remotamente desde un navegador.

Es **un proyecto Django con varias apps**, una base de datos compartida y
usuarios que pueden trabajar en distintas empresas mediante membresías.
CRM e inventario son módulos del mismo producto; no son dos proyectos Django
independientes.

## Cómo colaborar con el autor

- El autor está construyendo el proyecto a su manera y necesita entenderlo.
  Comunicarse en español, con explicaciones directas y ejemplos pequeños.
- Trabajar un módulo o problema a la vez. Respetar el alcance de cada petición.
  Pedir una explicación o un listado de modelos no autoriza implementarlos todos.
- Mantener código sencillo: modelos, `ModelSerializer`, views y URLs explícitas
  o routers, según el patrón que ya use la app.
- Preferir cambios pequeños y legibles. No introducir capas genéricas,
  arquitecturas complejas, paquetes o refactorizaciones sin una necesidad real.
- Explicar qué cambió, por qué y cómo se verificó. No entregar solamente código
  que el autor no pueda continuar por su cuenta.
- LibreDrop, en `../LibreDrop`, es una referencia de estilo cuando sea relevante.
  Consultar sus archivos concretos; no copiar módulos completos ni credenciales.
- Una implementación anterior más grande se descartó porque resultaba difícil
  de entender. La fuente de verdad es este checkout, no el historial del chat ni
  una versión anterior en Git. No restaurar aquella implementación sin solicitud.
- No crear un frontend, añadir módulos completos, hacer commit, push o publicar
  un despliegue salvo que la tarea lo pida.

## Estado actual: verificar antes de cambiar

Esta sección describe el checkout al escribir la guía. Leer siempre los archivos
actuales: el autor puede haber seguido trabajando desde entonces.

| Ubicación | Estado observado |
| --- | --- |
| `backend/config/` | Configuración y URLs principales de Django. |
| `backend/accounts/` | `User` basado en `AbstractUser`; registro y login/renovación JWT. |
| `backend/companies/` | Modelos `Company` y `Membership`, serializer y CRUD de empresas. |
| `backend/contacts/` | Modelo `Contact`, migración y serializer/view todavía en desarrollo. |
| `backend/catalog/` | App creada; modelos y vistas aún son esqueletos. |
| `backend/inventory/` | App creada; modelos y vistas aún son esqueletos. |
| `backend/purchases/` | App creada; modelos y vistas aún son esqueletos. |
| `backend/quotations/` | App creada; modelos y vistas aún son esqueletos. |
| `backend/payments/` | App creada; modelos y vistas aún son esqueletos. |
| `models` | Diseño de entidades en texto, en español; es una referencia de planificación. |

Actualmente están registradas las apps de negocio `accounts`, `companies` y
`contacts` en `INSTALLED_APPS`. No asumir que todas las carpetas ya están
habilitadas. Todavía no hay frontend ni apps de ventas o CRM implementadas.
Los archivos `tests.py` existentes son principalmente esqueletos; no afirmar
que hay cobertura ni repetir cifras de pruebas de implementaciones descartadas.

El archivo `models` no obliga a que el código use nombres en español. Los
modelos actuales usan nombres como `User`, `Company`, `Membership` y `Contact`.
Hay diferencias: `Contact` usa `role` con `CUSTOMER`, `SUPPLIER` o `BOTH`, en vez
de dos booleanos para cliente/proveedor.

Los valores actuales de membresía son `ADMINISTRATOR`, `SELLER` y `WHAREHOUSE`.
El último contiene una errata. No renombrar valores persistidos, campos ni
relaciones de forma silenciosa: revisar migraciones, referencias y compatibilidad.

## Flujo de usuarios y empresas acordado

1. La persona se registra y crea **solo su usuario**.
2. Después crea su empresa con un formulario independiente.
3. Al crear la empresa, el servidor debe crear también la membresía de
   administrador del creador, dentro de una transacción.
4. El administrador podrá gestionar usuarios y roles dentro de su empresa.

El paso 3 y la gestión completa del equipo son comportamiento previsto; no
asumir que ya están implementados. El registro no debe crear automáticamente
una empresa. `is_superuser` es un privilegio global de Django, diferente del
rol de administrador de una empresa.

El registro actual recibe `username`, `full_name`, `email`, `password` y
`confirm_password`. Debe quitar la confirmación y usar `create_user()` para
guardar el hash. No aceptar privilegios globales desde formularios públicos.

## Qué se va a construir

La prioridad es completar ventas e inventario. El flujo principal esperado es:

**Comprar → recibir mercadería → cotizar → vender → entregar → actualizar existencias.**

### Base compartida

- Usuarios, empresas y membresías con roles de administrador, vendedor y bodeguero.
- Contactos que pueden ser clientes, proveedores o ambos.

### Catálogo e inventario

- Categorías y productos, con código, unidad y stock mínimo.
- Precio de compra y de venta de referencia por unidad en cada producto.
- Bodegas y lotes de un producto, con cantidad inicial, costo total y precio
  de venta por unidad propios del lote.
- Costo unitario del lote calculado como costo total dividido entre cantidad.
- Movimientos que expliquen las entradas, salidas y ajustes de existencias.

### Gestión comercial

- Cotizaciones y sus líneas, con cliente, cantidades, precios y vigencia.
- Compras y sus líneas, con proveedor, bodega y costos.
- Ventas y sus líneas, con producto, lote y precio acordado.
- Pagos, cobros, reembolsos y anulaciones.

### CRM, después del flujo comercial básico

- Oportunidades de venta, etapas, responsable y monto estimado.
- Seguimientos: llamadas, mensajes, reuniones y tareas.

Importaciones masivas, reportes avanzados, facturación electrónica y otras
integraciones no deben darse por incluidas ni implementadas. Confirmar su
alcance cuando se pidan. Tener el código local no significa que el SaaS esté
desplegado ni que su disponibilidad esté garantizada.

## Reglas de negocio para implementar cada módulo

- Aislar los datos por empresa. Filtrar querysets y validar que las FK pertenezcan
  a la misma empresa; `IsAuthenticated` por sí solo no hace ese aislamiento.
  El CRUD actual de empresas devuelve todas: esto sigue pendiente de resolver.
- Asignar empresa y usuario creador desde el contexto autorizado del servidor.
  No confiar en IDs enviados por el cliente para conceder acceso.
- Usar `DecimalField` y `Decimal` para importes y cantidades; no `float`.
- Mantener los precios y descripciones guardados en los detalles de documentos.
  Cambiar el producto o el lote no debe reescribir ventas o compras anteriores.
- Una cotización y un borrador no descuentan inventario.
- Definir una sola operación que registre la entrada de una compra/lote para
  no sumar dos veces la misma mercadería. La salida se registra al entregar.
- Los movimientos de inventario se conservan; un error se corrige con un
  movimiento compensatorio, no borrando el historial.
- Actualizar documentos y existencias de forma transaccional cuando se
  implementen sus operaciones. Evitar duplicados por solicitudes repetidas.
- Un pago se asocia a una venta o a una compra, nunca a ambas ni a ninguna.
- Usar `created_at = models.DateTimeField(auto_now_add=True)` y
  `updated_at = models.DateTimeField(auto_now=True)` en los nuevos modelos
  acordados. Las fechas de negocio son campos separados.
- Generar migraciones cuando cambien modelos. No reescribir migraciones ya
  aplicadas ni reiniciar tablas para evitar un error sin entenderlo primero.

## Stack y ejecución

- Python, Django, Django REST Framework, Simple JWT y PostgreSQL (`psycopg`).
- Las versiones concretas están en `backend/requirements.txt`.
- Entorno virtual local: `.venv/`. Proyecto de configuración: `config`.
- Configuración local disponible en `backend/.env`; verificar cómo la carga
  `settings.py` antes de asumir que sus variables ya están conectadas.

Desde la raíz:

```sh
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python backend/manage.py check
python backend/manage.py makemigrations
python backend/manage.py migrate
python backend/manage.py runserver
```

Ejecutar `makemigrations` y `migrate` cuando el cambio lo requiera, revisando
qué base de datos se usa. Para pruebas de comportamiento, usar las pruebas de
la app modificada, por ejemplo `python backend/manage.py test accounts`.
No usar la base real para crear datos de prueba persistentes.

### Rutas observadas

- `POST /auth/register/`
- `POST /auth/login/`
- `POST /auth/token/refresh/`
- `/companies/company/` y `/companies/company/<id>/` para el CRUD actual.

El doble prefijo de empresas es el resultado del `include()` y del router
actuales. No cambiar rutas sin considerar sus consumidores. Al usar un router,
registrar la **clase** del ViewSet; no `ViewSet.as_view()`.

## Límites y cuidado del repositorio

- No imprimir, copiar al chat, incluir en documentación ni subir contraseñas,
  tokens, secretos o URLs de conexión con credenciales. `.env` debe seguir ignorado.
- No sobrescribir el trabajo local del autor. Revisar `git status` y los diffs
  antes de editar; una modificación pendiente no es algo que se pueda descartar.
- No corregir todos los errores o erratas del proyecto como efecto secundario
  de una petición pequeña. Señalar lo relevante y mantener la tarea enfocada.
- Verificar lo apropiado para el cambio. Para documentación, revisar contenido
  y diff; no hace falta levantar servidores ni modificar la base de datos.
- Distinguir en el informe final lo implementado, lo probado y lo pendiente.
