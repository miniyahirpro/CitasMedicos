# Guion de Presentacion del Proyecto

## 1. Problema y objetivo

- Problema: conflictos de concurrencia en reserva de citas, seguridad de acceso y manejo de historial clinico.
- Objetivo: sistema distribuido robusto de citas para consultorio medico con tres capas.

## 2. Arquitectura propuesta

- Presentacion: interfaz web.
- Logica de negocio: FastAPI + servicios de dominio.
- Datos: PostgreSQL + Redis.

## 3. Seguridad implementada

- JWT para autenticacion.
- Hash de contrasenas con bcrypt.
- Autorizacion por roles (medico/paciente).
- Cifrado de historia clinica en base de datos (Fernet).

## 4. Concurrencia distribuida

- Candado Redis por ranura de cita.
- Restriccion unica en PostgreSQL como segunda defensa.
- Evidencia con prueba automatizada concurrente.

## 5. Demostracion en vivo sugerida

1. Registrar paciente.
2. Iniciar sesion paciente y reservar cita.
3. Iniciar sesion medico, consultar calendario y pacientes.
4. Medico registra historia clinica del paciente.
5. Paciente consulta historial.
6. Ejecutar script de concurrencia y mostrar evidencia.

## 6. Cierre

- Se cumplieron los requisitos funcionales.
- Se implementaron mecanismos tecnicos de concurrencia y seguridad.
- Se entrega codigo, documentacion y pruebas reproducibles.
