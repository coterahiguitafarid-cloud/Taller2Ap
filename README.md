# 🛍️ TcnoCO

Tienda web de productos tecnológicos con dos aplicaciones independientes:

- **API (FastAPI + MongoDB):** catálogo, usuarios y pedidos.
- **Portal (Django):** registro, inicio de sesión, carrito, historial y administración del inventario.

La raíz del repositorio solo contiene las dos carpetas de la aplicación, el
`README.md` y el `.gitignore`.

```text
.
├── backend/     API FastAPI + MongoDB
├── frontend/    Portal Django
├── README.md
└── .gitignore
```

## 🧰 Tecnologías

| Componente | Tecnología |
|---|---|
| API | Python 3.14, FastAPI, Pydantic |
| Persistencia de la API | MongoDB Atlas con Motor/PyMongo |
| Portal web | Django, plantillas HTML y CSS propio adaptable |
| Comunicación portal/API | HTTP con Requests y token Bearer |
| Base de datos local del portal | SQLite (o PostgreSQL con `DATABASE_URL`) |
| Pruebas | `unittest` y Django TestCase |
| Despliegue | Render (API y portal) |

## 🌐 Enlaces del proyecto

| Servicio | URL |
|---|---|
| Portal Django (Render) | https://taller2ap.onrender.com/ |
| API FastAPI (Render) | https://taller2ap-api.onrender.com/ |
| Documentación de la API | https://taller2ap-api.onrender.com/docs |
| Health check de la API | https://taller2ap-api.onrender.com/health |

> El portal ya está desplegado en Render. La API se despliega con el Blueprint
> `backend/render.yaml`; Render asignará la URL `https://taller2ap-api.onrender.com`
> si el servicio conserva ese nombre. Si cambia, actualiza esta tabla y la
> variable `FASTAPI_BASE_URL` del portal.

## 📁 Estructura

```text
backend/
  app/
    main.py            Aplicación FastAPI, raíz y health checks
    auth.py            Token Bearer entre el portal y la API
    database.py        Configuración y conexión a MongoDB
    models.py          Esquemas y validaciones
    web.py             Tienda integrada de FastAPI en /tienda
    routers/
      products.py      CRUD de productos
      users.py         CRUD de usuarios
      orders.py        Pedidos y descuento de inventario
  tests/               Pruebas de la API con unittest
  requirements.txt
  .python-version

frontend/
  manage.py
  techgear_web/        Configuración del proyecto Django
  store/
    forms.py           Formularios de usuario, carrito y productos
    models.py          Perfil local del cliente
    services.py        Cliente HTTP de FastAPI
    views.py           Flujo de tienda, pedidos y administración
    templates/store/   Páginas HTML
    static/store/      Icono SVG de TcnoCO
  requirements.txt
  .python-version
```

## 🚀 Ejecución local

Requiere Python 3.14 y una instancia de MongoDB (Atlas o local con soporte de
transacciones). Abre dos terminales.

### 1. API FastAPI

```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Crea `backend/.env` con:

```dotenv
MONGODB_URI=mongodb+srv://<usuario>:<contraseña>@<cluster>/
MONGODB_DATABASE=techgear
TECHGEAR_API_TOKEN=<token-privado>
```

Arranca la API:

```powershell
uvicorn app.main:app --reload --port 8000
```

- Documentación: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health
- Tienda integrada: http://127.0.0.1:8000/tienda

### 2. Portal Django

En otra terminal:

```powershell
cd frontend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
$env:FASTAPI_BASE_URL = "http://127.0.0.1:8000"
$env:TECHGEAR_API_TOKEN = "<el-mismo-token-privado>"
python manage.py runserver 8001
```

Abre http://127.0.0.1:8001/.

Para administrar productos crea una cuenta administradora:

```powershell
python manage.py createsuperuser
```

E inicia sesión en `/administracion/productos/`.

## 🔌 Endpoints de la API

Todas las rutas de escritura y las de usuarios/pedidos requieren el token
Bearer del portal (`Authorization: Bearer <TECHGEAR_API_TOKEN>`).

| Método | Ruta | Descripción | Token |
|---|---|---|---|
| `GET` | `/` | Mensaje de estado de la API | No |
| `GET` | `/health` | Liveness para Render | No |
| `GET` | `/health/db` | Readiness de MongoDB | No |
| `GET` | `/api/products` | Listar productos | No |
| `POST` | `/api/products` | Crear producto | Sí |
| `GET` | `/api/products/{id}` | Consultar producto | No |
| `PUT` | `/api/products/{id}` | Actualizar producto | Sí |
| `DELETE` | `/api/products/{id}` | Eliminar producto | Sí |
| `GET` | `/api/users` | Listar usuarios | Sí |
| `POST` | `/api/users` | Crear usuario | Sí |
| `GET` | `/api/users/{id}` | Consultar usuario | Sí |
| `PUT` | `/api/users/{id}` | Actualizar usuario | Sí |
| `DELETE` | `/api/users/{id}` | Eliminar usuario | Sí |
| `POST` | `/api/orders` | Crear pedido y descontar stock | Sí |
| `GET` | `/api/orders` | Listar pedidos | Sí |
| `GET` | `/api/orders/{id}` | Consultar pedido | Sí |

### Crear un usuario

```bash
curl -X POST https://taller2ap-api.onrender.com/api/users \
  -H "Authorization: Bearer $TECHGEAR_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Farid","email":"farid@example.com","role":"cliente"}'
```

Roles válidos: `cliente` y `administrador`. El correo se guarda en minúsculas y
no puede repetirse.

## ✅ Pruebas

Desde la raíz del repositorio:

```powershell
cd backend
py -3.14 -m unittest discover -s tests -v

cd ..\frontend
py -3.14 manage.py check
py -3.14 manage.py test store
```

## ☁️ Despliegue en Render

### API (servicio `taller2ap-api`)

La forma más rápida es crear un Blueprint con el archivo
`backend/render.yaml`:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/coterahiguitafarid-cloud/Taller2Ap&path=backend/render.yaml)

1. Pulsa el botón (o abre **New > Blueprint** en Render) y conecta
   `coterahiguitafarid-cloud/Taller2Ap` en la rama `main`.
2. En **Blueprint Path** escribe `backend/render.yaml`.
3. Aplica el Blueprint y define el secreto `MONGODB_URI` con la cadena de
   conexión de MongoDB Atlas. `MONGODB_DATABASE=techgear` y
   `TECHGEAR_API_TOKEN` se configuran automáticamente.
4. Espera a que el health check `/health` responda.

También puedes crear el servicio manualmente con **New > Web Service**:

| Campo | Valor |
|---|---|
| Root Directory | `backend` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` |

Variables de entorno de la API:

| Variable | Valor |
|---|---|
| `MONGODB_URI` | Cadena de conexión de MongoDB Atlas (secreto) |
| `MONGODB_DATABASE` | `techgear` |
| `TECHGEAR_API_TOKEN` | Token privado compartido con el portal |

### Portal Django (servicio `taller2ap`)

El portal ya está publicado en https://taller2ap.onrender.com/. Configura el
servicio existente así:

| Campo | Valor |
|---|---|
| Root Directory | `frontend` |
| Build Command | `pip install -r requirements.txt && python manage.py collectstatic --noinput` |
| Start Command | `python manage.py migrate --noinput && gunicorn techgear_web.wsgi:application --bind 0.0.0.0:$PORT` |
| Health Check Path | `/` |

Variables de entorno del portal:

| Variable | Valor |
|---|---|
| `DJANGO_DEBUG` | `false` |
| `DJANGO_SECRET_KEY` | Valor aleatorio seguro |
| `DJANGO_ALLOWED_HOSTS` | `taller2ap.onrender.com` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | `https://taller2ap.onrender.com` |
| `FASTAPI_BASE_URL` | `https://taller2ap-api.onrender.com` |
| `TECHGEAR_API_TOKEN` | El mismo token del servicio de la API |
| `DATABASE_URL` | Opcional: PostgreSQL. Si se omite se usa SQLite |

> El plan gratuito de Render suspende los servicios tras 15 minutos de
> inactividad. La primera petición puede tardar alrededor de un minuto.
>
> Para conservar los usuarios y perfiles del portal entre despliegues, agrega
> una base PostgreSQL en Render y define `DATABASE_URL`. Sin esa variable se
> usa SQLite, que es efímero en el plan gratuito.

## 🔐 Seguridad

- `backend/.env` está ignorado por Git; nunca lo subas al repositorio.
- No escribas tokens ni cadenas de conexión en el código ni en el README.
- Si una credencial llegó a publicarse, rótala en MongoDB Atlas y actualiza las
  variables de entorno en Render.
- El token `TECHGEAR_API_TOKEN` debe ser idéntico en la API y en el portal.

## 👤 Autoría

- **Autor:** `coterahiguitafarid-cloud`
- **Repositorio:** https://github.com/coterahiguitafarid-cloud/Taller2Ap
