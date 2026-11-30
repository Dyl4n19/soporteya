# Semana 4 — Mesa de ayuda TI

Versión para la revisión de la Nota 1. Verificación del 30 de noviembre de 2026.

| Punto de la pauta | Resultado comprobado |
| --- | --- |
| 1. CRUD y reglas R1–R3 | Se crearon, consultaron, editaron y eliminaron empresas, categorías, técnicos, tickets y comentarios. La API rechazó el comentario inválido con `400`, la consulta del ticket eliminado con `404` y los conflictos de negocio con `409`. Ninguno de esos casos devolvió `500`. |
| 2. Permisos en las vistas | Con sesión y CSRF válidos, el técnico obtuvo `200` al listar sus tickets y `403` al consultar empresas, crear un ticket o pedir el reporte. El supervisor pudo hacer las tres operaciones. Después del logout, `me` devolvió `401` a ambas cuentas. |
| 3. Admin, roles y usuarios | Una base nueva de usuarios recibió las migraciones y los usuarios `admin`, `supervisor` y `tecnico`. El superusuario inició sesión en Django Admin y abrió las cinco listas. Los permisos de los grupos `SUPERVISOR` y `TECNICO`, la búsqueda y los filtros se comprueban también en las pruebas. |
| 4. Instalación y bitácora | Se instaló el backend en un entorno virtual nuevo y se conectó al esquema existente en Oracle FreeSQL. El README reúne los pasos de instalación, las cuentas de prueba y las tres reglas. [Instalación](../README.md#instalar-el-backend-desde-cero) · [Usuarios](../README.md#usuarios-de-demostración-local) · [Reglas](../README.md#reglas-de-negocio) · [Bitácora](bitacora.md#semana-4--revisión-del-backend). |
| 5. Reporte del problema | `GET /api/reportes/soporte/` entregó los tickets vencidos y el promedio de resolución en horas por técnico. Cada vencido conserva la prioridad registrada en el ticket. |

## Qué mostrar del reporte

En la consulta de Oracle había **cuatro tickets vencidos**. «Impresora no responde» conservaba prioridad `BAJA` con un SLA de 24 horas. «Sin conexión en oficina central» conservaba `CRITICA` con un SLA de 4 horas. Un ticket que alcanza exactamente su SLA sigue vigente hasta que lo supera. Los resueltos y cerrados quedan fuera del listado.

**Martín Silva registró un promedio de 8 horas.** Para cada técnico se calcula la media de las horas transcurridas entre `fecha_creacion` y `fecha_cierre` de sus tickets con cierre registrado. Los tickets en curso todavía carecen de duración final. [Respuesta de Oracle y códigos por petición](evidencias/semana4_oracle.json).

![Reporte SLA del supervisor con las prioridades de los cuatro vencidos y el promedio de ocho horas](evidencias/semana4_reporte.png)

## Demostración desde la terminal

Abre PowerShell en la carpeta `backEnd` con el proyecto instalado. Esta prueba del CRUD utiliza datos temporales en la base de negocio configurada y revierte sus escrituras al terminar.

```powershell
.\.venv\Scripts\python.exe manage.py verificar_semana3 --crud
```

Para mostrar los códigos de respuesta, la validación del segundo comentario y el administrador, ejecuta estas 117 pruebas. Usan dos bases SQLite temporales.

```powershell
.\.venv\Scripts\python.exe -m pytest -q soporte/tests/test_master_crud.py soporte/tests/test_ticket_rules.py soporte/tests/test_ticket_lifecycle.py soporte/tests/test_week3_transactions.py soporte/tests/test_week3_security.py soporte/tests/test_week3_admin.py soporte/tests/test_week5_api.py::test_r3_contraste_de_vencimiento_usa_sla_y_revierte_los_cambios
```

Para consultar el **mismo reporte con los dos roles**, inicia el servidor con `.\.venv\Scripts\python.exe manage.py runserver`. En otra terminal PowerShell ejecuta el bloque con las cuentas iniciales de demostración.

```powershell
$api = 'http://127.0.0.1:8000/api'
function Abrir-SesionSoporte($usuario) {
    $csrf = Invoke-RestMethod "$api/auth/csrf/" -SessionVariable sesion
    $datos = @{ username = $usuario; password = 'Cambiar123!' } | ConvertTo-Json
    Invoke-RestMethod "$api/auth/login/" -Method Post -WebSession $sesion -ContentType 'application/json' -Headers @{ 'X-CSRFToken' = $csrf.csrfToken } -Body $datos | Out-Null
    return $sesion
}

$supervisor = Abrir-SesionSoporte 'supervisor'
Invoke-RestMethod "$api/reportes/soporte/" -WebSession $supervisor | ConvertTo-Json -Depth 5

$tecnico = Abrir-SesionSoporte 'tecnico'
try {
    Invoke-RestMethod "$api/reportes/soporte/" -WebSession $tecnico
} catch {
    [int]$_.Exception.Response.StatusCode
}
```

El supervisor recibe las listas `tickets_vencidos` y `promedio_resolucion_por_tecnico`. La última instrucción muestra `403` para el técnico. Para enseñar las cinco entidades en el panel, entra en `http://127.0.0.1:8000/admin/` con la cuenta `admin`.

## Evidencias de la revisión

- **Oracle FreeSQL.** El cliente de pruebas de Django envió 55 peticiones a las vistas, con autenticación por cookie y comprobación de CSRF. Después de revertir las escrituras seguían presentes los cinco registros originales de cada tabla. [Resultados](evidencias/semana4_oracle.json).
- **Pruebas de la aplicación.** Pasaron 168 pruebas con la colección Postman incluida. Se verificó, entre otros casos, que ingresar un comentario de una letra en el administrador muestra el error junto al campo y que reemplazar el único comentario de un ticket resuelto conserva el estado y el nuevo detalle.
- **Estructura de datos.** Las cinco tablas, sus relaciones y la consulta al esquema propio se pueden mostrar desde el repositorio. [Modelo ER](modelo_datos.md) · [Diccionario](diccionario_datos.md) · [Captura de las tablas en Oracle](evidencias/semana1_oracle.jpg).
