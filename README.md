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


