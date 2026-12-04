# 🛍️ TcnoCO

Tienda web para productos tecnológicos. FastAPI expone el catálogo y los
pedidos; el portal Django permite explorar productos, administrar el inventario
y realizar compras. Los datos del catálogo se almacenan en MongoDB.

## 🧰 Tecnologías

| Componente | Tecnología |
|---|---|
| API | Python, FastAPI, Pydantic |
| Persistencia de la API | MongoDB con Motor/PyMongo |
| Portal web | Django, plantillas HTML y CSS propio adaptable |
| Comunicación web/API | HTTP con Requests y token Bearer entre servicios |
| Base de datos local del portal | SQLite |
| Pruebas | `unittest` y Django TestCase |
| Despliegue de la API | Vercel y Render |

## 📁 Estructura del proyecto

```text
techgear_api/
  auth.py                 Autenticación del portal a la API
  database.py             Configuración y conexión a MongoDB
  main.py                 Aplicación FastAPI, ruta raíz y health check
  models.py               Esquemas y validaciones
  routers/                Endpoints de productos y pedidos
  requirements.txt        Dependencias exclusivas de la API
main.py                   Entry point raíz para Vercel (reexporta FastAPI)
techgear_web/
  store/
    forms.py              Formularios de usuario, carrito y productos
    models.py             Perfil local del cliente
    services.py           Cliente HTTP de FastAPI
    views.py              Flujo de tienda, pedidos y administración
    templates/store/      Páginas HTML
    static/store/images/  Icono SVG de TcnoCO
  techgear_web/           Configuración del proyecto Django
src/                      Cliente CLI del proyecto original
catalogo/                 Catálogo de vehículos del proyecto original
test/                     Pruebas de FastAPI
render.yaml                Despliegue de la API y la tienda en Render
render.django.yaml         Plantilla opcional para el portal Django
.python-version            Versión de Python usada por Render
pyproject.toml             Punto de entrada FastAPI para Vercel
requirements.txt           Dependencias Python para desplegar FastAPI
```

## 🚀 Instalación y ejecución local

Requiere Python y una instancia de MongoDB. Abre dos terminales desde la raíz
del repositorio.

### 1. Configurar y ejecutar FastAPI

```powershell
python -m venv .venv-api
.\.venv-api\Scripts\Activate.ps1
pip install -r techgear_api\requirements.txt
```

En la raíz crea un archivo `.env` con la URI de MongoDB y un token privado. No
subas este archivo ni compartas sus credenciales:

```dotenv
MONGODB_URI=mongodb+srv://<usuario>:<contraseña>@<cluster>/
MONGODB_DATABASE=techgear
TECHGEAR_API_TOKEN=<token-privado>
```

También se acepta `MONGO_URL` en lugar de `MONGODB_URI` para conservar
configuraciones anteriores.

Activa el entorno y arranca la API:

```powershell
uvicorn techgear_api.main:app --reload --port 8000
```

La documentación interactiva estará en `http://127.0.0.1:8000/docs` y el health
check en `http://127.0.0.1:8000/health`.

### Desplegar la API en Vercel

Configura el directorio raíz del proyecto en Vercel como la raíz del repositorio.
`main.py` de la raíz reexporta la aplicación y `pyproject.toml` define
`main:app` como punto de entrada. El `requirements.txt` de la raíz contiene las
dependencias de FastAPI. `techgear_api/requirements.txt` mantiene las
dependencias del entorno local de la API. En Vercel usa el preset `Other`, sin
Build Command ni Output Directory personalizados. En la configuración de
entorno agrega `MONGODB_URI`, `MONGODB_DATABASE` (por ejemplo, `techgear`) y
`TECHGEAR_API_TOKEN`. No guardes estos valores en el repositorio.
Los endpoints incluyen `/`, `/health`, `/docs`, `/api/products` y `/api/orders`.
La tienda web se sirve desde la misma aplicación en `/tienda` (catálogo,
carrito y pedidos); `/web` redirige a ella. El despliegue actual está en
`https://taller2-ap.vercel.app/`.

### 2. Configurar y ejecutar Django

En la segunda terminal:

```powershell
python -m venv .venv-web
.\.venv-web\Scripts\Activate.ps1
pip install -r techgear_web\requirements.txt
python techgear_web\manage.py migrate
$env:TECHGEAR_API_TOKEN = "<el-mismo-token-privado>"
python techgear_web\manage.py runserver 8001
```

Abre `http://127.0.0.1:8001/`. Si no activas un entorno separado, usa el Python
del entorno virtual correspondiente para instalar dependencias y ejecutar los
comandos.

## 🛍️ Flujo de uso

1. Inicia FastAPI y Django con el mismo `TECHGEAR_API_TOKEN`.
2. Desde la tienda, registra una cuenta de cliente o inicia sesión.
3. El catálogo consulta los productos de FastAPI; se puede filtrar por
   categoría y agregar productos disponibles al carrito. Cada producto puede
   tener una URL opcional de imagen, que se agrega o cambia desde el formulario
   de administración. Para cargar imágenes de demostración en los cinco
   productos predefinidos (o completar las imágenes faltantes sin reemplazar
   las personalizadas), ejecuta `python techgear_web\manage.py seed_products`
   con ambas aplicaciones activas y `TECHGEAR_API_TOKEN` configurado en Django.
   Las imágenes de demostración se sirven desde Unsplash y requieren conexión
   a internet; puedes reemplazarlas usando cualquier URL directa HTTPS.
4. El cliente autenticado confirma el pedido. La API valida y descuenta el
   inventario de forma transaccional; el historial muestra solo sus pedidos.
5. Para administrar productos, crea una cuenta administradora con
   `python techgear_web\manage.py createsuperuser`, inicia sesión y abre
   `/administracion/productos/`.

### ⚠️ Manejo de errores

- Si FastAPI no responde, la tienda muestra un aviso y no presenta inventario
  ficticio.
- Los productos con stock cero aparecen como agotados y no se pueden agregar.
- La API vuelve a validar el stock al confirmar el pedido. Si se agotó mientras
  el producto estaba en el carrito, muestra el error y conserva el carrito.
- Los errores de autenticación o de respuesta de la API se muestran al usuario
  sin ocultar el fallo.

## 🔌 Endpoints principales

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/products` | Listar productos |
| `POST` | `/api/products` | Crear producto (token requerido) |
| `GET` | `/api/products/{product_id}` | Consultar producto |
| `PUT` | `/api/products/{product_id}` | Actualizar producto (token requerido) |
| `DELETE` | `/api/products/{product_id}` | Eliminar producto (token requerido) |
| `POST` | `/api/orders` | Crear pedido (token requerido, valida stock) |
| `GET` | `/api/orders` | Listar pedidos (token requerido) |
| `GET` | `/api/orders/{order_id}` | Consultar pedido (token requerido) |

## ✅ Pruebas

Desde la raíz del repositorio:

```powershell
.\.venv-web\Scripts\python.exe techgear_web\manage.py check
.\.venv-web\Scripts\python.exe techgear_web\manage.py test store
.\.venv-api\Scripts\python.exe -m unittest test.test_api_auth -v
.\.venv-api\Scripts\python.exe -m unittest test.test_api_products -v
.\.venv-api\Scripts\python.exe -m unittest test.test_api_root test.test_web_store -v
```

## ☁️ Despliegue

### API en Render (servicio principal)

`render.yaml` define el servicio `t1-pyapi` en el plan gratuito. Ese servicio
ejecuta FastAPI y la tienda integrada en `/tienda`.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/coterahiguitafarid-cloud/Taller2Ap)

1. En Render abre **New > Blueprint** y conecta el repositorio
   `coterahiguitafarid-cloud/Taller2Ap` en la rama `main`.
2. Render detecta `render.yaml` y crea el servicio `t1-pyapi`.
3. En la variable secreta `MONGODB_URI` pega la cadena de conexión de MongoDB
   Atlas (la misma de tu `.env`). No la escribas en el repositorio.
4. `MONGODB_DATABASE=techgear` ya está definido y `TECHGEAR_API_TOKEN` se
   genera automáticamente.
5. Aplica el Blueprint y espera a que el health check responda.

URLs esperadas:

- ⚡ **API y documentación:** `https://t1-pyapi.onrender.com/docs`
- ❤️ **Health check:** `https://t1-pyapi.onrender.com/health`
- 🛍️ **Tienda integrada:** `https://t1-pyapi.onrender.com/tienda`
- 📦 **Productos:** `https://t1-pyapi.onrender.com/api/products`

El plan gratuito suspende el servicio tras 15 minutos de inactividad; la
primera petición después de ese tiempo puede tardar alrededor de un minuto.

### Portal Django (opcional)

`render.django.yaml` conserva la plantilla para desplegar también el portal
Django y PostgreSQL. Render no la aplica automáticamente. Si la necesitas,
copia su contenido a `render.yaml` antes de crear el Blueprint o crea los
servicios manualmente. El portal llama a la API mediante `FASTAPI_BASE_URL` y
comparte `TECHGEAR_API_TOKEN` con el servicio `t1-pyapi`.

Si despliegas el portal, crea la cuenta administradora desde la consola del
servicio:

```bash
cd techgear_web
python manage.py createsuperuser
```

### Despliegue anterior en Vercel

La tienda y la API también están publicadas en
`https://taller2-ap.vercel.app/` (health check en `/health`). Puedes mantenerla
como respaldo mientras validas Render.

### Seguridad

- `.env` está ignorado por Git; nunca lo subas al repositorio.
- Si una cadena de conexión de MongoDB llegó a publicarse en el historial del
  repositorio, **rota la contraseña del usuario de Atlas** y actualiza
  `MONGODB_URI` en Render y tu `.env` local.

### Enlaces

- 🖥️ **Vista local:** [http://127.0.0.1:8001/](http://127.0.0.1:8001/).
- 🧪 **API local:** [documentación](http://127.0.0.1:8000/docs).
- 🐙 **Repositorio:** [Taller2Ap en GitHub](https://github.com/coterahiguitafarid-cloud/Taller2Ap).

## 👤 Autoría

- **Autor:** `coterahiguitafarid-cloud`

## 🧩 Proyecto original

`src/` contiene el cliente CLI de aprendices y `catalogo/` conserva restos de
la aplicación Django de vehículos del proyecto original. El `manage.py` y
`config/` de la raíz pertenecen a ese proyecto anterior; el portal que se usa
actualmente es `techgear_web/`. Nada de esto interviene en el despliegue de
Render, que solo ejecuta `techgear_api`.
