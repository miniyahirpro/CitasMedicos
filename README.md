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

## Capas implementadas

- Capa de presentacion: plantillas HTML + JS en `app/presentation`.
- Capa de logica de negocio: servicios en `app/services`.
- Capa de datos: modelos/repositorios/sesion en `app/models`, `app/repositories`, `app/db`.

## Documentacion entregable

- Diseno tecnico: [`docs/diseno_sistema.md`](docs/diseno_sistema.md)
- Manual de usuario: [`docs/manual_usuario.md`](docs/manual_usuario.md)
- Pruebas de concurrencia: [`docs/reporte_concurrencia.md`](docs/reporte_concurrencia.md)
- Guion de presentacion: [`docs/guion_presentacion.md`](docs/guion_presentacion.md)
- Matriz de requisitos: [`docs/matriz_requisitos.md`](docs/matriz_requisitos.md)

## Prueba de concurrencia automatizada

Con el sistema arriba:

```bash
python scripts/concurrency_test.py --base-url http://localhost:8000
```

Salida esperada: exactamente una reserva exitosa y una rechazada para el mismo horario.
