# Sistema Distribuido para la Gestion de Citas Medicas

Implementacion completa del proyecto final de Sistemas Distribuidos usando:

- FastAPI (servicios web + interfaz web)
- PostgreSQL (persistencia)
- Redis (exclusion mutua distribuida)
- Docker Compose (despliegue local)

## Levantar el proyecto con Docker

1. Copiar variables de entorno:

```bash
cp .env.example .env
```

2. Construir y levantar servicios:

```bash
docker compose up -d --build
```

3. Verificar servicio:

```bash
curl http://localhost:8000/health
```

4. Abrir interfaz web:

- Login: `http://localhost:8000/`
- Dashboard: `http://localhost:8000/dashboard`
- Swagger: `http://localhost:8000/docs`

5. Credenciales iniciales del medico:

- Usuario: `doctor`
- Contrasena: `Doctor123*`

## Prueba de concurrencia

El script `scripts/concurrency_test.py` valida que dos o mas pacientes no puedan reservar el mismo horario al mismo tiempo.

1. Levantar la aplicacion:

```bash
docker compose up -d --build
```

2. Instalar dependencias locales si todavia no existen:

```bash
pip install -r requirements.txt
```

3. Ejecutar la prueba basica:

```bash
python scripts/concurrency_test.py --mode basic
```

4. Ejecutar la prueba completa:

```bash
python scripts/concurrency_test.py --mode all --workers 10
```

El script genera un reporte JSON en `docs/concurrency_last_run.json`. Para pasar, en los escenarios donde varios pacientes intentan el mismo horario debe existir exactamente una reserva exitosa y las demas deben ser rechazadas.


