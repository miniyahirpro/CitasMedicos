# Reporte de Pruebas de Concurrencia

## 1. Objetivo

Demostrar que la exclusion mutua distribuida evita condicion de carrera al intentar reservar el mismo horario de cita en paralelo.

## 2. Mecanismo validado

- Candado distribuido por ranura horaria en Redis (`appointment-slot:YYYY-MM-DD-HH:MM`).
- Restriccion unica en PostgreSQL para `appointment_date + appointment_time`.

## 3. Escenario de prueba

Dos pacientes distintos intentan reservar simultaneamente la misma fecha/hora.

Resultado esperado:

- 1 solicitud `201 Created` (reserva exitosa).
- 1 solicitud rechazada (`400` por conflicto de horario).

## 4. Script de prueba

Archivo: `scripts/concurrency_test.py`

Comando:

```bash
python scripts/concurrency_test.py --base-url http://localhost:8000
```

El script:

1. Registra dos pacientes.
2. Inicia sesion para ambos.
3. Lanza dos `POST /api/appointments/` en paralelo para el mismo slot.
4. Verifica criterio de aprobacion.
5. Genera evidencia JSON en `docs/concurrency_last_run.json`.

## 5. Criterio de aprobacion

Se considera aprobada si:

- `success_count == 1`
- `failed_count == 1`
- `passed == true`

## 6. Evidencia

La evidencia consolidada se guarda en:

- `docs/concurrency_last_run.json`

Si el script retorna codigo de salida `0`, la prueba paso.
