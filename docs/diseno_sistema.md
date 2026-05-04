# Documento de Diseno

## 1. Objetivo del sistema

Desarrollar un sistema distribuido para gestion de citas medicas que resuelva:

- Concurrencia en reserva de horarios.
- Seguridad de acceso y operaciones.
- Integridad de datos en pacientes, citas e historial clinico.

## 2. Arquitectura de tres capas

### Capa de Presentacion

- Interfaz web en `app/presentation/templates` + `app/presentation/static/app.js`.
- Permite a pacientes y medico operar registro, citas, historial, notificaciones y reportes.
- Comunicacion por HTTP/JSON hacia la capa de logica mediante endpoints FastAPI.

### Capa de Logica de Negocio

- Servicios en `app/services/`:
  - `auth_service.py`
  - `patient_service.py`
  - `appointment_service.py`
  - `clinical_service.py`
  - `notification_service.py`
  - `report_service.py`
- Responsabilidades:
  - Reglas de autorizacion por rol (`doctor`, `patient`).
  - Exclusiones mutuas distribuidas para reservar horarios.
  - Generacion de notificaciones.
  - Cifrado/descifrado de historia clinica.
  - Exposicion de funcionalidades via servicios web REST.

### Capa de Datos

- Persistencia principal: PostgreSQL.
- Control de concurrencia distribuida: Redis.
- ORM: SQLAlchemy.
- Repositorios en `app/repositories/`.

## 3. Despliegue y componentes

- `api` (FastAPI) expuesto en puerto `8000`.
- `db` (PostgreSQL 16) en puerto `5432`.
- `redis` (Redis 7) en puerto `6379`.
- Orquestacion por `docker-compose.yml`.

## 4. Modelo de datos

### Tabla `users`

- `id` UUID PK
- `username` unico
- `password_hash`
- `role` (`doctor`/`patient`)
- `is_active`
- `created_at`

### Tabla `patient_profiles`

- `id` UUID PK
- `user_id` FK unico -> `users.id`
- `full_name`, `address`, `email` (unico), `phone`, `age`, `sex`
- `created_at`, `updated_at`

### Tabla `appointments`

- `id` UUID PK
- `patient_id` FK -> `users.id`
- `doctor_id` FK -> `users.id`
- `created_by_id` FK -> `users.id`
- `appointment_date`, `appointment_time`
- `reason`, `status`, `cancelled_by`
- `created_at`, `updated_at`
- Restriccion unica: `appointment_date + appointment_time`.

### Tabla `clinical_records`

- `id` UUID PK
- `appointment_id` FK opcional -> `appointments.id`
- `patient_id` FK -> `users.id`
- `doctor_id` FK -> `users.id`
- `encrypted_payload` (contenido cifrado)
- `created_at`, `updated_at`

### Tabla `notifications`

- `id` UUID PK
- `user_id` FK -> `users.id`
- `title`, `message`, `is_read`
- `created_at`

## 5. Especificacion de servicios web

Base URL: `/api`

### Autenticacion

- `POST /auth/register-patient`: registro de paciente.
- `POST /auth/login`: login OAuth2 form (`username`, `password`).
- `GET /auth/me`: usuario autenticado.

### Gestion de pacientes

- `GET /patients/`: lista pacientes (medico).
- `GET /patients/{patient_id}`: consulta (medico o paciente duenio).
- `PUT /patients/{patient_id}`: actualizacion.
- `DELETE /patients/{patient_id}`: eliminacion.

### Gestion de citas

- `POST /appointments/`: crear cita.
- `GET /appointments/mine`: citas del paciente autenticado.
- `GET /appointments/`: calendario de citas (medico).
- `PUT /appointments/{appointment_id}`: modificar cita.
- `DELETE /appointments/{appointment_id}`: eliminar cita.

### Historia clinica

- `POST /clinical-records/`: alta de registro clinico (medico).
- `GET /clinical-records/{patient_id}`: historial (medico o paciente duenio).

### Notificaciones

- `GET /notifications/`: listar notificaciones del usuario.
- `PATCH /notifications/{notification_id}/read`: marcar leida.

### Reportes (autenticados)

- `GET /reports/patients`: lista de pacientes (medico).
- `GET /reports/calendar?report_date=YYYY-MM-DD`: calendario de citas (medico).
- `GET /reports/clinical-history/{patient_id}`: historial clinico (medico o paciente duenio).

## 6. Mecanismo de concurrencia (exclusion mutua distribuida)

Para reservar/modificar citas en el mismo horario:

1. Se calcula una llave por ranura: `YYYY-MM-DD-HH:MM`.
2. Se solicita candado distribuido Redis por llave (`appointment-slot:*`).
3. Dentro de la seccion critica:
   - Se valida si la ranura ya esta tomada.
   - Se intenta insertar en DB.
4. Se libera el candado.
5. Se mantiene restriccion unica en PostgreSQL como barrera adicional.

Resultado: se evita condicion de carrera en reservas simultaneas del mismo horario.

## 7. Mecanismos de seguridad

- Autenticacion con JWT Bearer.
- Password hashing con bcrypt.
- Autorizacion por rol (`doctor` y `patient`).
- Cifrado de historia clinica con Fernet (`cryptography`) antes de guardar en DB.
- Endpoints de reportes protegidos por autenticacion y reglas de acceso.

## 8. Descripcion de la interfaz de usuario

- Pantalla de login y registro de pacientes.
- Dashboard operativo para:
  - CRUD de citas.
  - CRUD de pacientes.
  - Registro y consulta de historia clinica.
  - Consulta de reportes.
  - Lectura de notificaciones.

La interfaz consume unicamente servicios web REST del backend.
