# Manual de Usuario

## 1. Requisitos previos

- Docker Desktop activo.
- Docker Compose disponible.

## 2. Instalacion y arranque

1. Abrir terminal en la raiz del proyecto.
2. Copiar variables de entorno:

```bash
cp .env.example .env
```

3. Levantar servicios:

```bash
docker compose up -d --build
```

4. Verificar que la API responde:

```bash
curl http://localhost:8000/health
```

## 3. Acceso al sistema

- Interfaz web: `http://localhost:8000/`
- Dashboard: `http://localhost:8000/dashboard`
- Documentacion Swagger: `http://localhost:8000/docs`

Usuario medico inicial:

- Usuario: `doctor`
- Contrasena: `Doctor123*`

## 4. Flujo de uso recomendado

1. Registrar pacientes desde la pantalla de login.
2. Iniciar sesion como paciente para reservar citas.
3. Iniciar sesion como medico para:
   - Consultar lista de pacientes.
   - Consultar calendario de citas.
   - Agregar/eliminar citas para pacientes (genera notificaciones).
   - Registrar historia clinica.
4. Paciente o medico consultan historial clinico del paciente.
5. Revisar notificaciones en dashboard.

## 5. Operaciones clave

### Pacientes

- Registrar paciente: `POST /api/auth/register-patient`.
- Consultar/modificar/eliminar paciente: `/api/patients/{id}`.

### Citas

- Crear cita: `POST /api/appointments/`.
- Paciente consulta sus citas: `GET /api/appointments/mine`.
- Medico consulta calendario: `GET /api/appointments/`.
- Modificar/eliminar cita: `/api/appointments/{id}`.

### Historia clinica

- Registrar (medico): `POST /api/clinical-records/`.
- Consultar historial: `GET /api/clinical-records/{patient_id}`.

### Reportes

- Lista de pacientes: `GET /api/reports/patients`.
- Calendario de citas: `GET /api/reports/calendar`.
- Historial clinico por paciente: `GET /api/reports/clinical-history/{patient_id}`.

## 6. Detener el sistema

```bash
docker compose down
```

Si deseas eliminar volumen de datos:

```bash
docker compose down -v
```
