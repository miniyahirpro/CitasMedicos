# Matriz de Cumplimiento de Requisitos

## Requisito 1: Gestion de pacientes

- Registro con nombre, direccion, correo, telefono, edad, sexo, usuario y contrasena.
  - Endpoint: `POST /api/auth/register-patient`
  - Codigo: `app/api/routes/auth.py`, `app/services/auth_service.py`
- Consulta, modificacion y eliminacion de pacientes.
  - Endpoints: `GET/PUT/DELETE /api/patients/{patient_id}`
  - Codigo: `app/api/routes/patients.py`, `app/services/patient_service.py`

## Requisito 2: Gestion de reservas de citas

- Registro de cita por dia y hora.
  - Endpoint: `POST /api/appointments/`
  - Codigo: `app/services/appointment_service.py`
- Consulta, modificacion y eliminacion por paciente y medico.
  - Endpoints: `GET /api/appointments/mine`, `GET /api/appointments/`, `PUT/DELETE /api/appointments/{id}`
- Notificaciones al paciente cuando el medico crea/elimina citas.
  - Codigo: `app/services/appointment_service.py`, `app/services/notification_service.py`

## Requisito 3: Registro de historia clinica

- Registro medico de consulta (diagnostico, resultados, prescripciones, notas).
- Campos obligatorios de inicio de consulta:
  - `temperature_c`, `weight_kg`, `height_cm`, `blood_pressure`
- Cifrado en almacenamiento.
  - Codigo: `app/core/crypto.py`, `app/services/clinical_service.py`

## Requisito 4: Reportes con autenticacion

- Lista de pacientes (medico): `GET /api/reports/patients`
- Calendario de citas (medico): `GET /api/reports/calendar`
- Historial clinico por paciente (medico y paciente duenio): `GET /api/reports/clinical-history/{patient_id}`
- Codigo: `app/api/routes/reports.py`, `app/services/report_service.py`

## Arquitectura de tres capas

- Presentacion: `app/presentation/*`
- Logica de negocio: `app/services/*`, `app/api/*`
- Datos: `app/models/*`, `app/repositories/*`, `app/db/*`

## Concurrencia distribuida

- Candado Redis por ranura + validacion en seccion critica:
  - `app/core/locks.py`
  - `app/services/appointment_service.py`
- Restriccion unica en DB:
  - `app/models/appointment.py` (`uq_appointment_slot`)

## Seguridad

- JWT + login:
  - `app/core/security.py`, `app/api/deps.py`, `app/api/routes/auth.py`
- Hash de contrasena:
  - `app/core/security.py`
- Control por rol:
  - `app/api/deps.py`, `app/api/routes/*`
