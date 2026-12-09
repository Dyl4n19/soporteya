# Semana 6 — Interfaz web

| Punto | Implementación |
| --- | --- |
| Login, rutas protegidas, rol y logout | `frontend/src/App.jsx`: consulta inicial a `me`, formulario de ingreso, rutas privadas, navegación por rol y cierre de sesión. `frontend/src/api.js` envía cookies y CSRF. |
| Mantención de maestras | Pantallas de empresas, categorías y técnicos con búsqueda, páginas, creación, edición y eliminación. Los formularios muestran la respuesta de error de la API. |
| Operación principal con detalle y estados | Listado de tickets con búsqueda, filtro y páginas; creación con comentarios, detalle, asignación, edición de abiertos, transiciones y comentarios. |
| Errores de la API en formularios | El cliente conserva `message` y `field`; el ingreso, el formulario de ticket y los formularios de maestras muestran el mensaje y el nombre del campo. Los errores de operaciones del detalle también aparecen en pantalla. |
| Pantalla del reporte | `Reporte SLA` muestra los tickets vencidos con su prioridad real y el promedio de resolución por técnico. Acceso reservado al supervisor. |

Desde el detalle de un ticket, el botón **Guardar / imprimir PDF** abre el cuadro de impresión del navegador. Selecciona **Guardar como PDF** como destino. La vista imprimible incluye los datos y comentarios del ticket; oculta el menú y los controles de edición.

El sistema avisa cuando a un ticket activo le queda como máximo el 25 % de su SLA. El resumen muestra el total y destaca esos tickets; en las listas y el detalle aparecen como **Por vencer**. Los que ya superaron el plazo se muestran como **Vencido**. Los tickets resueltos y cerrados no generan este aviso.

## Demostración

Desde dos terminales en la raíz del proyecto:

```powershell
cd backEnd
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

```powershell
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Abrir `http://localhost:5173/`. Ingresar como `supervisor` para recorrer las tres maestras, crear un ticket con comentario, abrir el detalle, avanzar el estado y consultar `Reporte SLA`. Cerrar sesión y comprobar que la ruta privada vuelve al login. Ingresar como `tecnico`: aparecen sus tickets y las acciones autorizadas, sin los mantenedores ni el reporte.

Para comprobar la presentación de un error de API sin modificar registros, intentar crear una empresa con un RUT inválido o repetir un RUT existente. El formulario muestra el mensaje que devuelve el servidor. Los controles de acceso y las reglas siguen validándose en el backend.

```powershell
cd frontend
pnpm build
```

La base Oracle configurada es necesaria para la demostración con datos reales. Los usuarios locales y la instalación se describen en el [README](../README.md).

Verificación local: `pnpm build` terminó correctamente; 65 pruebas de API y seguridad pasaron. En el navegador se comprobaron el acceso de supervisor y técnico, la restricción del reporte para el técnico, el logout, el detalle del ticket, el reporte SLA y el error de RUT mostrado por el formulario.
