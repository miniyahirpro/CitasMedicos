import argparse
import asyncio
import json
from datetime import date, timedelta
from time import time

import httpx


def unique_value(prefix: str) -> str:
    return f"{prefix}_{int(time() * 1000)}"


async def register_patient(client: httpx.AsyncClient, base_url: str, username: str) -> dict:
    payload = {
        "username": username,
        "password": "Paciente123*",
        "full_name": f"Paciente {username}",
        "address": "Direccion de prueba 123",
        "email": f"{username}@mail.com",
        "phone": "5551234567",
        "age": 25,
        "sex": "other",
    }
    response = await client.post(f"{base_url}/api/auth/register-patient", json=payload)
    response.raise_for_status()
    return response.json()


async def login(client: httpx.AsyncClient, base_url: str, username: str, password: str) -> str:
    response = await client.post(
        f"{base_url}/api/auth/login",
        data={"username": username, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    response.raise_for_status()
    return response.json()["access_token"]


async def create_appointment(
    client: httpx.AsyncClient,
    base_url: str,
    token: str,
    appointment_date: str,
    appointment_time: str,
) -> tuple[int, str]:
    response = await client.post(
        f"{base_url}/api/appointments/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "appointment_date": appointment_date,
            "appointment_time": appointment_time,
            "reason": "Prueba de concurrencia",
        },
    )
    detail = ""
    try:
        detail = response.json()
    except Exception:
        detail = response.text
    return response.status_code, str(detail)


async def run_test(base_url: str) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        user_a = unique_value("paciente_a")
        user_b = unique_value("paciente_b")

        await register_patient(client, base_url, user_a)
        await register_patient(client, base_url, user_b)

        token_a = await login(client, base_url, user_a, "Paciente123*")
        token_b = await login(client, base_url, user_b, "Paciente123*")

        target_date = (date.today() + timedelta(days=5)).isoformat()
        target_time = "10:00:00"

        results = await asyncio.gather(
            create_appointment(client, base_url, token_a, target_date, target_time),
            create_appointment(client, base_url, token_b, target_date, target_time),
        )

        success = [item for item in results if item[0] == 201]
        failed = [item for item in results if item[0] != 201]
        passed = len(success) == 1 and len(failed) == 1

        return {
            "base_url": base_url,
            "slot": {"date": target_date, "time": target_time},
            "attempts": [{"status_code": code, "detail": detail} for code, detail in results],
            "success_count": len(success),
            "failed_count": len(failed),
            "passed": passed,
            "criterion": "Debe existir exactamente 1 reserva exitosa y 1 rechazada para el mismo horario",
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prueba de concurrencia para reserva de citas")
    parser.add_argument("--base-url", default="http://localhost:8000", help="URL base del servicio")
    parser.add_argument(
        "--out",
        default="docs/concurrency_last_run.json",
        help="Archivo de salida JSON",
    )
    args = parser.parse_args()

    result = asyncio.run(run_test(args.base_url.rstrip("/")))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    with open(args.out, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=2, ensure_ascii=False)
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
