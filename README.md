# SoporteYa

Proyecto final de Programación Back End para la gestión de tickets de una mesa de ayuda TI.

## Estado actual

SoporteYa gestiona tickets, empresas, categorías, técnicos y comentarios con Django, Oracle y una interfaz React. El backend expone el CRUD y el reporte de SLA a través de una API REST.

La conexión SQLNet con Oracle FreeSQL 26ai fue validada y los scripts cargaron correctamente 5 empresas, 5 categorías, 5 técnicos, 5 tickets y 5 comentarios en el esquema configurado localmente.

## Avance de semana 1

Entrega individual que abarca las cinco entidades. El [Anexo A](docs/anexo_a.md) identifica el problema y el reparto; el número administrativo de grupo, la sección y la inscripción quedan por confirmar con el docente.

La [guía de semana 1](docs/semana_1.md) contiene el modelo, el diccionario, los scripts, la captura del informe de consulta real a Oracle y el comando `python manage.py verificar_semana1` para repetir la comprobación sin modificar datos.

## Avance de semana 2

Entrega individual. Se implementaron las entidades y puertos de las cinco tablas, las excepciones de negocio y el CRUD de empresas, categorías y técnicos mediante casos de uso y repositorios. Los repositorios devuelven entidades de dominio; los casos de uso no dependen de Django.

La [guía de semana 2](docs/semana_2.md) relaciona cada punto de la pauta con sus archivos y contiene los comandos para demostrarlo. Los aportes están registrados en la [bitácora](docs/bitacora.md) y en el historial de Git.

## Avance de semana 3

CRUD de las cinco tablas, tickets con comentarios anidados en una transacción, transiciones y reglas R1–R3 en los casos de uso, administrador con búsqueda y filtros, superusuario y dos roles con permisos distintos. Login, logout y `me` utilizan token en cookie HttpOnly y CSRF; el técnico solo accede a sus tickets.

Verificado con 117 pruebas automatizadas, una demostración transaccional en Oracle FreeSQL y revisión de las pantallas en navegador. La [guía de semana 3](docs/semana_3.md) contiene la evidencia, los comandos y el guion de demostración.

## Semana 4 — Revisión del backend

La Nota 1 reúne el CRUD de las cinco entidades, las reglas R1–R3, los permisos, Django Admin y el reporte SLA. La [guía de semana 4](docs/semana_4.md) muestra cómo repetir la revisión y consultar el reporte con ambos roles.

## Avance de semana 5 — API REST

DRF y CORS configurados, serializers de entrada y salida para las cinco entidades, comentarios anidados en tickets, rutas REST y errores JSON uniformes. Las cinco listas permiten búsqueda, filtros, orden y paginación; los permisos distinguen supervisor y técnico. El reporte incluye tickets vencidos y promedio de resolución por técnico.

Pasaron **166 pruebas**. La colección ejecutó **101 solicitudes HTTP y 281 comprobaciones**, cubriendo los 17 casos del Anexo B con bases temporales. La guía explica cómo repetir la demostración. [Guía de semana 5](docs/semana_5.md) · [Colección Postman](docs/postman_collection.json) · [Resultados](docs/evidencias/semana5_api.json).

En Oracle se comprobaron las cinco listas, el reporte y seis casos con una transacción temporal, entre ellos el RUT duplicado y el conflicto de SLA. Después de revertir la transacción había cinco registros en cada tabla. [Evidencia de Oracle](docs/evidencias/semana5_oracle.json).

## Avance de semana 6 — Interfaz web

La interfaz incluye login y logout, rutas por rol, mantenedores de las tres maestras, operación de tickets con comentarios y estados, mensajes de error de la API en formularios y pantalla del reporte SLA. Los listados de tickets y maestras tienen búsqueda y paginación. El detalle permite imprimir un ticket o guardarlo como PDF desde el navegador. [Guía de semana 6](docs/semana_6.md).

## Tecnologías requeridas

- Python 3.12+
- Django 5.2 LTS
- Django REST Framework
- Oracle FreeSQL con `oracledb` en modo thin
- React + Vite
- Node.js 22.12+ y pnpm

## Estructura

```text
soporteya/
├── backEnd/
│   └── sql/
├── docs/
├── frontend/
├── .env.example
├── .gitignore
└── README.md
```

## Reglas de negocio

- **R1.** Asignar exige un técnico activo. Resolver exige al menos un comentario. Si falta alguna de estas condiciones, la API devuelve `409` y conserva el estado anterior.
- **R2.** Al crear un ticket de una empresa `PREMIUM`, el sistema eleva `BAJA` o `MEDIA` a `ALTA` y conserva `CRITICA`. Intentar rebajar después la prioridad devuelve `409`.
- **R3.** Las horas de SLA se acumulan durante las 24 horas de lunes a viernes y se pausan los sábados, domingos y feriados nacionales de Chile. A las horas exactas del límite, el ticket sigue vigente; después se marca vencido si continúa abierto, asignado o en progreso. El calendario se consulta en Nager.Date y se conserva en una caché local persistente; si la API falla, se usa la última copia disponible. Si no existe una copia, se siguen excluyendo fines de semana y se informa que faltan feriados.

## Roles

- `SUPERVISOR`: acceso completo.
- `TECNICO`: ve y avanza únicamente sus tickets y puede agregar comentarios.

## Instalar el backend desde cero

Con Git y Python 3.12 o superior, abre PowerShell. Si ya tienes el repositorio, empieza desde su carpeta y conserva tu archivo `.env`.

```powershell
git clone https://github.com/Dyl4n19/soporteya.git
cd soporteya
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
cd backEnd
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

En una instalación nueva, guarda la clave generada en `DJANGO_SECRET_KEY` en el `.env` de la raíz. Completa `ORACLE_USER`, `ORACLE_PASSWORD` y `ORACLE_DSN` con el usuario, la contraseña y la cadena SQLNet de tu esquema. El motor de negocio predeterminado es Oracle.

**Esquema Oracle nuevo.** Ejecuta primero [01_crear_tablas.sql](backEnd/sql/01_crear_tablas.sql) y luego [02_datos_ejemplo.sql](backEnd/sql/02_datos_ejemplo.sql) desde FreeSQL. El primer script elimina y vuelve a crear las cinco tablas. Si tu esquema ya tiene los datos del proyecto, continúa directamente con estos comandos desde `backEnd`.

```powershell
.\.venv\Scripts\python.exe manage.py migrate --database default
.\.venv\Scripts\python.exe manage.py setup_demo
.\.venv\Scripts\python.exe manage.py verificar_semana1
.\.venv\Scripts\python.exe manage.py runserver
```

**Demostración con SQLite.** También puedes definir `BUSINESS_DB_ENGINE=sqlite` en `.env` y preparar las dos bases locales desde `backEnd`.

```powershell
.\.venv\Scripts\python.exe manage.py migrate --database default
.\.venv\Scripts\python.exe manage.py migrate --database negocio
.\.venv\Scripts\python.exe manage.py setup_demo
.\.venv\Scripts\python.exe manage.py seed_business
.\.venv\Scripts\python.exe manage.py runserver
```

## Respaldo de Oracle en Firestore

Oracle continúa siendo la base principal. Firestore guarda una copia de recuperación de las cinco tablas de negocio; la aplicación no cambia automáticamente a Firestore si Oracle deja de responder.

1. Crea un proyecto Firebase y activa Cloud Firestore en modo nativo.
2. En la configuración del proyecto, genera una clave privada de cuenta de servicio y guarda el archivo JSON en la raíz del proyecto como `firebase-service-account.json`. No lo subas a GitHub.
3. Completa `.env` con el ID del proyecto Firebase y la ruta del JSON:

```dotenv
FIREBASE_PROJECT_ID=tu-id-de-proyecto
FIREBASE_SERVICE_ACCOUNT_FILE=firebase-service-account.json
```

4. Instala las dependencias y genera una copia desde `backEnd`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py backup_oracle_firestore
```

El comando muestra el identificador de la copia y el total exportado por tabla. Guarda ese identificador para restaurar. Las copias incompletas quedan marcadas como `FAILED` y no se aceptan para restauración.

Para recuperar en un esquema Oracle vacío, configura sus datos en `.env`, ejecuta `backEnd/sql/01_crear_tablas.sql` en el esquema de destino y no ejecutes `02_datos_ejemplo.sql`. Luego, desde `backEnd`, ejecuta:

```powershell
.\.venv\Scripts\python.exe manage.py restore_oracle_firestore ID_DE_LA_COPIA
```

La restauración exige que las cinco tablas estén vacías y no sobrescribe registros existentes. Esta copia permite recuperar los datos en Oracle; por sí sola no mantiene el sitio operando mientras Oracle está fuera de servicio.

## Ejecutar el frontend

```powershell
cd frontend
pnpm install --frozen-lockfile
Copy-Item .env.example .env
pnpm dev
```

## Usuarios de demostración local

`python manage.py setup_demo` prepara estos usuarios. Las contraseñas de usuarios que ya existían se conservan.

| Usuario | Contraseña inicial | Acceso |
| --- | --- | --- |
| `admin` | `CambiarAdmin123!` | Superusuario y panel Django. |
| `supervisor` | `Cambiar123!` | Rol `SUPERVISOR`, CRUD completo y panel de negocio; no es superusuario. |
| `tecnico` | `Cambiar123!` | Rol `TECNICO`, consulta y avance de sus tickets y creación de comentarios. |

Administrador: `http://localhost:8000/admin/`. El técnico de demostración se asocia por correo a Camila Rojas. Estos usuarios y contraseñas son exclusivamente para desarrollo local.

## Seguridad y firewall

El firewall de Django permite acceder a `/admin/` desde el propio equipo. Una red denegada recibe `403` antes de llegar a las vistas. Las respuestas de la API y del administrador indican al navegador que mantenga los datos fuera de la caché.

El login de la API y el del administrador comparten un contador en la base SQLite de Django. Cinco fallos para la misma combinación de usuario e IP activan un bloqueo de 15 minutos con respuesta `429` y cabecera `Retry-After`. Un acceso correcto antes del bloqueo reinicia el contador de esa combinación. [Configuración de django-axes](https://django-axes.readthedocs.io/en/stable/4_configuration.html).

Para actualizar una instalación existente y demostrar los controles, ejecuta desde `backEnd`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate --database default
.\.venv\Scripts\python.exe -m pytest -q soporte/tests/test_firewall.py
```

| Ajuste en `.env` | Efecto |
| --- | --- |
| `FIREWALL_ADMIN_NETWORKS` | IP o redes CIDR con acceso al administrador, separadas por comas. El valor inicial es `127.0.0.0/8,::1/128`. Una lista vacía cierra el panel a todas las redes. |
| `FIREWALL_DENY_NETWORKS` | Redes bloqueadas en todo el backend. Tienen prioridad sobre los permisos del panel. |
| `FIREWALL_TRUSTED_PROXIES` | Direcciones de los proxies que controlas. Cada uno debe sobrescribir `X-Real-IP` con una sola IP válida y `X-Forwarded-Proto` con el protocolo que recibió. Un proxy registrado que omita la IP recibe `403`. Con conexión directa, se usa la IP del socket. |
| `DJANGO_HTTPS_ONLY=True` | Activa redirección a HTTPS, cookies seguras de sesión, token y CSRF, y HSTS de un día para el dominio. Desactiva la depuración y exige una `DJANGO_SECRET_KEY` fuerte. |

En un despliegue con TLS, configura el certificado en el servidor web, registra la IP del proxy, el dominio en `DJANGO_ALLOWED_HOSTS` y el origen HTTPS en `FRONTEND_ORIGIN`. En el equipo de desarrollo puedes seguir usando HTTP local. [Guía de despliegue de Django](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).

**Firewall de Windows.** La regla opcional bloquea conexiones TCP entrantes a los puertos de desarrollo `5173` y `8000` en el perfil de red público. Desde la raíz se puede previsualizar con `.\backEnd\scripts\firewall_windows.ps1 -WhatIf`. Para aplicarla, ejecuta el script en PowerShell como administrador. La opción `-Quitar` retira la regla del proyecto. [Reglas del Firewall de Windows](https://learn.microsoft.com/en-us/powershell/module/netsecurity/new-netfirewallrule).

## Inactividad del administrador

Las cuentas con `is_superuser=True`, incluida `admin`, tienen un límite de 10 minutos de inactividad. Al llegar al minuto 9 se muestra un aviso con el botón **Continuar sesión**. Confirmarlo renueva el plazo si el acceso sigue vigente.

El control se aplica tanto a la aplicación React como al panel de Django. La navegación y las operaciones autenticadas renuevan la actividad. Mientras se escribe o interactúa en la página, el navegador comunica actividad como máximo una vez cada 30 segundos. Las consultas automáticas de estado cada 15 segundos verifican el plazo sin renovarlo.

Django comprueba el vencimiento antes de permitir nuevas operaciones. Al vencer, invalida el token o la sesión correspondiente, solicita un nuevo login y registra **Sesión vencida por inactividad** en el historial. El token de la API es compartido por los navegadores de la misma cuenta; al iniciar sesión nuevamente como administrador se genera uno nuevo. El panel Django controla cada sesión por separado.

El control comienza en el siguiente acceso para las credenciales que ya estaban abiertas al actualizar el proyecto. Las cuentas de supervisor y técnico mantienen su comportamiento de acceso. Para comprobarlo con tiempos simulados, ejecuta desde `backEnd`:

```powershell
.\.venv\Scripts\python.exe manage.py migrate --database default
.\.venv\Scripts\python.exe -m pytest -q soporte/tests/test_admin_idle.py
```

## Historial de acciones

El supervisor puede consultar **Historial** en la barra de navegación. Permite buscar por usuario o recurso, filtrar por acción, entidad, ID y fechas, recorrer páginas y abrir el detalle de cada evento.

Se registran altas, modificaciones, eliminaciones y cambios de estado de las cinco entidades realizados desde la web o Django Admin, además de login, logout, accesos rechazados y cambios de grupos y permisos. Cada evento identifica al usuario, rol, fecha, IP, recurso, registro y solicitud. Los valores anteriores y nuevos incluyen los campos de control, como estado, prioridad, asignación y permisos. Para textos, correos, RUT y contraseñas se registra el nombre del campo modificado.

El registro comienza al instalar esta versión. Las operaciones directas por SQL y los comandos de terminal quedan fuera del historial de peticiones. Los eventos confirmados se generan después del commit de su operación; un rollback descarta los cambios pendientes de registrar.

El historial se guarda en SQLite junto con las tablas internas de Django. API y administrador ofrecen consulta de solo lectura. Quien administra el archivo de la base conserva acceso directo a sus datos. Oracle y SQLite tienen transacciones independientes; si falla el guardado del historial después del commit de negocio, se registra el error en el servidor con el identificador de solicitud para investigarlo.

Para actualizar la base y comprobarlo desde `backEnd`:

```powershell
.\.venv\Scripts\python.exe manage.py migrate --database default
.\.venv\Scripts\python.exe -m pytest -q soporte/tests/test_historial.py
```

La consulta REST es `GET /api/historial/` y requiere el rol `SUPERVISOR`. Acepta `search`, `accion`, `entidad`, `registro`, `desde`, `hasta`, `page` y `page_size`. Las fechas se interpretan según la zona horaria del proyecto. La respuesta usa la paginación habitual y la cabecera `X-Request-ID` identifica la petición. El superusuario también puede consultar los eventos en Django Admin.

## API principal

- `GET /api/auth/csrf/`
- `POST /api/auth/login/`
- `GET /api/auth/me/`
- `POST /api/auth/logout/`
- CRUD `/api/empresas/`, `/api/categorias/`, `/api/tecnicos/`
- CRUD `/api/tickets/`, `/api/tickets/{id}/`
- Comentarios: `GET/POST /api/tickets/{id}/comentarios/`
- Comentario individual: `GET/PUT/PATCH/DELETE /api/tickets/{id}/comentarios/{numero}/`
- `POST /api/tickets/{id}/estado/`
- `GET /api/reportes/soporte/`

Antes del login, pedir `GET /api/auth/csrf/` y enviar el valor recibido en `X-CSRFToken`. Al iniciar sesión se renueva el CSRF y el navegador recibe la cookie de autenticación HttpOnly. Postman también puede enviar el token en la cabecera `Authorization: Token <valor>`. Las escrituras y el logout exigen la cookie CSRF y el encabezado correspondiente en ambos modos.

## Pruebas

```powershell
cd backEnd
python -m pytest -q
```

Pytest utiliza `soporteya_project.test_settings`: las dos bases de prueba son SQLite en memoria y no modifican Oracle ni las bases locales de la aplicación.

Para verificar la conexión y las entidades de las cinco tablas en la base configurada:

```powershell
python manage.py verificar_semana2
```

Para demostrar además el CRUD de las tres maestras con registros temporales y una transacción que se revierte al terminar:

```powershell
python manage.py verificar_semana2 --crud
```

Para demostrar la semana 3 en la base configurada, incluidos el CRUD de las cinco tablas, las reglas y un fallo controlado del segundo comentario:

```powershell
python manage.py verificar_semana3 --crud
```

La demostración utiliza registros temporales y revierte la transacción al finalizar. Para ejecutar solo las comprobaciones de roles y consultas, omitir `--crud`.

Para verificar esta entrega de API REST, incluida la colección Postman ejecutada por HTTP con cookies y CSRF:

```powershell
python manage.py verificar_semana5 --postman
```

Requiere Node.js y pnpm; Newman 6.2.1 se descarga la primera vez. El comando fuerza la configuración de pruebas y prepara sus usuarios y datos en bases temporales. Para ejecutar solo las pruebas de Python, usar `python manage.py verificar_semana5`. Las consultas de listas responden con `count`, `next`, `previous` y `results`; `page_size` admite de 1 a 100 y el tamaño predeterminado es 10.
