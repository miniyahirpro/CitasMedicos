"""
Concurrency test for medical appointment reservations.

Scenarios:
  basic   - 2 patients try to reserve the same slot at the same time.
  stress  - N patients try to reserve the same slot using real threads.
  multi   - 2 patients reserve different slots at the same time.
  all     - runs every scenario.

Examples:
  python scripts/concurrency_test.py --mode basic
  python scripts/concurrency_test.py --mode stress --workers 10
  python scripts/concurrency_test.py --mode all --base-url http://localhost:8000
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import threading
from datetime import date, timedelta
from pathlib import Path
from time import time
from typing import Any, Awaitable

import httpx

PATIENT_PASSWORD = "Paciente123*"


def unique_value(prefix: str) -> str:
    return f"{prefix}_{int(time() * 1000)}"


def unique_slot(days_seed: int = 5, offset: int = 0) -> tuple[str, str]:
    """Build a future slot that is unlikely to collide with previous test runs."""
    seed = int(time() * 1000) + (offset * 997)
    days_ahead = days_seed + ((seed // 1000) % 90)
    hour = 8 + ((seed // 10) % 10)
    minute = (seed // 100) % 60
    second = (seed // 1000) % 60
    return (date.today() + timedelta(days=days_ahead)).isoformat(), f"{hour:02d}:{minute:02d}:{second:02d}"


async def check_api(base_url: str) -> None:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{base_url}/health")
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(
            f"No se pudo conectar a {base_url}. Levanta la app con: docker compose up -d --build"
        ) from exc


async def register_patient(client: httpx.AsyncClient, base_url: str, username: str) -> dict[str, Any]:
    payload = {
        "username": username,
        "password": PATIENT_PASSWORD,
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


async def login(client: httpx.AsyncClient, base_url: str, username: str) -> str:
    response = await client.post(
        f"{base_url}/api/auth/login",
        data={"username": username, "password": PATIENT_PASSWORD},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    response.raise_for_status()
    return str(response.json()["access_token"])


async def create_appointment(
    base_url: str,
    token: str,
    appointment_date: str,
    appointment_time: str,
    patient_id: str = "",
) -> dict[str, Any]:
    # Each call owns its client so threaded stress runs do not share httpx internals.
    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            f"{base_url}/api/appointments/",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "appointment_date": appointment_date,
                "appointment_time": appointment_time,
                "reason": "Prueba de concurrencia",
            },
        )
        try:
            body: Any = response.json()
        except json.JSONDecodeError:
            body = response.text

        return {
            "patient_id": patient_id,
            "status_code": response.status_code,
            "detail": body,
        }


def _thread_worker(
    coro: Awaitable[dict[str, Any]],
    results: list[dict[str, Any] | None],
    index: int,
    barrier: threading.Barrier,
    errors: list[dict[str, Any]],
) -> None:
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        barrier.wait()
        results[index] = loop.run_until_complete(coro)
    except Exception as exc:
        errors.append({"index": index, "error": str(exc)})
    finally:
        loop.close()


def launch_concurrent_requests(coros: list[Awaitable[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Launch each coroutine in its own thread and release them with one barrier."""
    results: list[dict[str, Any] | None] = [None] * len(coros)
    errors: list[dict[str, Any]] = []
    barrier = threading.Barrier(len(coros))

    threads = [
        threading.Thread(
            target=_thread_worker,
            args=(coro, results, index, barrier, errors),
            daemon=True,
        )
        for index, coro in enumerate(coros)
    ]

    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    if errors:
        raise RuntimeError(f"Errores en hilos: {errors}")
    if any(result is None for result in results):
        raise RuntimeError("Algunos hilos terminaron sin resultado")

    return [result for result in results if result is not None]


async def prepare_patients(base_url: str, count: int, prefix: str = "p") -> list[dict[str, str]]:
    async with httpx.AsyncClient(timeout=20) as client:
        usernames = [unique_value(f"{prefix}_{index}") for index in range(count)]

        await asyncio.gather(*(register_patient(client, base_url, username) for username in usernames))
        tokens = await asyncio.gather(*(login(client, base_url, username) for username in usernames))

    return [{"username": username, "token": token} for username, token in zip(usernames, tokens)]


def evaluate(
    results: list[dict[str, Any]],
    slot_date: str,
    slot_time: str,
    base_url: str,
    scenario: str,
    criterion: str,
    passed_fn: Any,
) -> dict[str, Any]:
    success = [result for result in results if result["status_code"] == 201]
    failed = [result for result in results if result["status_code"] != 201]

    return {
        "scenario": scenario,
        "base_url": base_url,
        "slot": {"date": slot_date, "time": slot_time},
        "attempts": results,
        "success_count": len(success),
        "failed_count": len(failed),
        "passed": passed_fn(success, failed),
        "criterion": criterion,
    }


async def scenario_basic(base_url: str) -> dict[str, Any]:
    print("\n[basic] Registrando pacientes...")
    patients = await prepare_patients(base_url, 2, prefix="basic")
    slot_date, slot_time = unique_slot(days_seed=5)

    print(f"[basic] Disparando 2 requests simultaneos -> {slot_date} {slot_time}")
    results = await asyncio.gather(
        *(
            create_appointment(base_url, patient["token"], slot_date, slot_time, patient["username"])
            for patient in patients
        )
    )

    return evaluate(
        list(results),
        slot_date,
        slot_time,
        base_url,
        scenario="basic",
        criterion="Exactamente 1 exitosa y 1 rechazada para el mismo horario",
        passed_fn=lambda ok, fail: len(ok) == 1 and len(fail) == 1,
    )


async def scenario_stress(base_url: str, workers: int = 10) -> dict[str, Any]:
    if workers < 2:
        raise ValueError("--workers debe ser 2 o mayor para probar concurrencia")

    print(f"\n[stress] Registrando {workers} pacientes...")
    patients = await prepare_patients(base_url, workers, prefix="stress")
    slot_date, slot_time = unique_slot(days_seed=6)

    print(f"[stress] Disparando {workers} requests con threading.Barrier -> {slot_date} {slot_time}")
    coros = [
        create_appointment(base_url, patient["token"], slot_date, slot_time, patient["username"])
        for patient in patients
    ]
    results = launch_concurrent_requests(coros)

    return evaluate(
        results,
        slot_date,
        slot_time,
        base_url,
        scenario=f"stress ({workers} workers)",
        criterion="Exactamente 1 exitosa, el resto rechazadas por el mutex distribuido",
        passed_fn=lambda ok, fail: len(ok) == 1 and len(fail) == workers - 1,
    )


async def scenario_multi_slot(base_url: str) -> dict[str, Any]:
    print("\n[multi] Registrando 2 pacientes para slots distintos...")
    patients = await prepare_patients(base_url, 2, prefix="multi")

    slot_a_date, slot_a_time = unique_slot(days_seed=7, offset=1)
    slot_b_date, slot_b_time = unique_slot(days_seed=7, offset=2)
    if slot_a_date != slot_b_date:
        slot_b_date = slot_a_date

    print(f"[multi] Disparando requests en slots diferentes: {slot_a_time} y {slot_b_time}")
    results = launch_concurrent_requests(
        [
            create_appointment(base_url, patients[0]["token"], slot_a_date, slot_a_time, patients[0]["username"]),
            create_appointment(base_url, patients[1]["token"], slot_b_date, slot_b_time, patients[1]["username"]),
        ]
    )

    return evaluate(
        results,
        slot_a_date,
        f"{slot_a_time} y {slot_b_time}",
        base_url,
        scenario="multi_slot",
        criterion="Ambas deben ser exitosas; slots distintos no deben bloquearse entre si",
        passed_fn=lambda ok, fail: len(ok) == 2 and len(fail) == 0,
    )


def print_result(result: dict[str, Any]) -> None:
    status = "PASO" if result["passed"] else "FALLO"
    print(f"\n{'-' * 60}")
    print(f"  Escenario : {result['scenario']}")
    print(f"  Resultado : {status}")
    print(f"  Criterio  : {result['criterion']}")
    print(f"  Exitos    : {result['success_count']}  |  Rechazadas: {result['failed_count']}")
    for attempt in result["attempts"]:
        patient_id = attempt.get("patient_id", "?")
        code = attempt["status_code"]
        detail = str(attempt["detail"])[:140]
        marker = "OK" if code == 201 else "NO"
        print(f"    {marker} [{code}] {patient_id}: {detail}")


def write_report(path: str, output: dict[str, Any]) -> None:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Prueba de concurrencia para reserva de citas",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument(
        "--mode",
        choices=["basic", "stress", "multi", "all"],
        default="basic",
        help="Escenario a ejecutar (default: basic)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=10,
        help="Numero de hilos para el escenario stress (default: 10)",
    )
    parser.add_argument(
        "--out",
        default="docs/concurrency_last_run.json",
        help="Archivo de salida JSON",
    )
    args = parser.parse_args()
    base_url = args.base_url.rstrip("/")

    async def run_selected() -> list[dict[str, Any]]:
        await check_api(base_url)
        results: list[dict[str, Any]] = []
        if args.mode in ("basic", "all"):
            results.append(await scenario_basic(base_url))
        if args.mode in ("stress", "all"):
            results.append(await scenario_stress(base_url, workers=args.workers))
        if args.mode in ("multi", "all"):
            results.append(await scenario_multi_slot(base_url))
        return results

    all_results = asyncio.run(run_selected())

    for result in all_results:
        print_result(result)

    overall_passed = all(result["passed"] for result in all_results)
    print(f"\n{'=' * 60}")
    print(f"  RESULTADO GLOBAL: {'TODOS PASARON' if overall_passed else 'ALGUNO FALLO'}")
    print(f"{'=' * 60}\n")

    output: dict[str, Any] = {
        "mode": args.mode,
        "base_url": base_url,
        "workers": args.workers,
        "overall_passed": overall_passed,
        "scenarios": all_results,
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    write_report(args.out, output)

    if not overall_passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
