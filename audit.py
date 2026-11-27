"""ЛР5. Аудит IP-адресов устройств по плану адресации."""

import csv
import ipaddress
import sys


def load_plan(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return {
            row["department"].strip(): ipaddress.IPv4Network(row["subnet"])
            for row in csv.DictReader(file)
        }


def load_devices(path):
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def audit(plan, devices):
    """Возвращает список кортежей (hostname, код, описание)."""
    problems = []
    seen_ips = {}

    for device in devices:
        host = device["hostname"].strip()
        department = device["department"].strip()
        net = plan.get(department)
        addresses = {}

        for field, label in (("ip", "IP-адреса"), ("gateway", "шлюза")):
            value = device[field].strip()
            try:
                addresses[field] = ipaddress.IPv4Address(value)
            except ValueError:
                problems.append((host, "E1", f"неверный формат {label}: {value!r}"))

        ip = addresses.get("ip")
        gateway = addresses.get("gateway")

        if ip is not None:
            if ip in seen_ips:
                problems.append((host, "E5", f"адрес {ip} уже занят: {seen_ips[ip]}"))
            else:
                seen_ips[ip] = host

        if net is None:
            problems.append((host, "E2", f"неизвестный отдел: {department}"))
            continue

        if ip is not None:
            if ip not in net:
                problems.append((host, "E3", f"{ip} не входит в подсеть отдела {net}"))
            elif ip in (net.network_address, net.broadcast_address):
                problems.append((host, "E4", f"{ip} — адрес сети или broadcast"))

        if gateway is not None:
            if gateway not in net:
                problems.append((host, "E6", f"шлюз {gateway} вне подсети {net}"))

            if gateway == ip:
                problems.append((host, "E7", f"шлюз {gateway} совпадает с IP узла"))

            first_host = net.network_address + 1
            if gateway in net and gateway != ip and gateway != first_host:
                problems.append((
                    host, "W1", f"шлюз {gateway} отличается от первого адреса {first_host}"
                ))

    return problems


def main():
    plan_file = sys.argv[1] if len(sys.argv) > 1 else "plan.csv"
    device_file = sys.argv[2] if len(sys.argv) > 2 else "devices.csv"

    try:
        plan = load_plan(plan_file)
        devices = load_devices(device_file)
        problems = audit(plan, devices)

        with open("audit_report.csv", "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["hostname", "code", "description"])
            writer.writerows(problems)

    except (OSError, ValueError, KeyError, csv.Error) as error:
        print(f"Не удалось выполнить аудит: {error}")
        return

    for host, code, description in problems:
        print(f"[{code}] {host:15} {description}")

    errors = sum(code.startswith("E") for _, code, _ in problems)
    warnings = sum(code.startswith("W") for _, code, _ in problems)
    flagged_hosts = {host for host, _, _ in problems}
    clean = sum(device["hostname"].strip() not in flagged_hosts for device in devices)

    print(
        f"\nПроверено устройств: {len(devices)}, ошибок: {errors}, "
        f"предупреждений: {warnings}, без замечаний: {clean}."
    )
    print("Замечания сохранены в audit_report.csv")


if __name__ == "__main__":
    main()