"""ЛР5. Калькулятор подсетей и планировщик адресного пространства (VLSM)."""
import csv
import ipaddress
 
 
# def subnet_info(cidr):
#     iface = ipaddress.ip_interface(cidr)
#     net = iface.network
#     has_hosts = net.num_addresses > 2     # у /31 и /32 обычных узлов нет
#     return {
#         "Адрес узла": str(iface.ip),
#         "Адрес сети": str(net.network_address),
#         "Маска": str(net.netmask),
#         "Префикс": f"/{net.prefixlen}",
#         "Broadcast": str(net.broadcast_address),
#         "Первый узел": str(net.network_address + 1) if has_hosts else "-",
#         "Последний узел": str(net.broadcast_address - 1) if has_hosts else "-",
#         "Количество узлов": net.num_addresses - 2 if has_hosts else 0,
#         # TODO (Задание 1): "Wildcard", "Маска (двоичная)", "Тип адреса"
#     }
def subnet_info(cidr):
    iface = ipaddress.ip_interface(cidr)
    net = iface.network
    ip = iface.ip
    has_hosts = net.num_addresses > 2

    mask = str(net.netmask)
    binary_mask = ".".join(f"{int(octet):08b}" for octet in mask.split("."))

    if ip.is_loopback:
        address_type = "loopback"
    elif ip.is_link_local:
        address_type = "link-local"
    elif ip.is_multicast:
        address_type = "multicast"
    elif ip.is_private:
        address_type = "частный"
    else:
        address_type = "публичный"

    return {
        "Адрес узла": str(ip),
        "Адрес сети": str(net.network_address),
        "Маска": mask,
        "Префикс": f"/{net.prefixlen}",
        "Broadcast": str(net.broadcast_address),
        "Первый узел": str(net.network_address + 1) if has_hosts else "-",
        "Последний узел": str(net.broadcast_address - 1) if has_hosts else "-",
        "Количество узлов": net.num_addresses - 2 if has_hosts else 0,
        "Wildcard": str(net.hostmask),
        "Маска (двоичная)": binary_mask,
        "Тип адреса": address_type,
    }
 
# def parse_cidr(text):
#     """TODO (Задание 2): принять '10.0.0.5/26' и '10.0.0.5 255.255.255.192'.
#     Вернуть ipaddress.ip_interface, при ошибке выбросить ValueError."""
#     return ipaddress.ip_interface(text.strip())
def parse_cidr(text):
    """Принимает IP с префиксом или маской и возвращает IP-интерфейс."""
    parts = text.split()

    if not parts:
        raise ValueError("введите IP-адрес и маску")

    if "/" in text:
        if text.count("/") != 1:
            raise ValueError("ожидается один символ /")
        address, mask = (part.strip() for part in text.split("/", 1))
    elif len(parts) == 2:
        address, mask = parts
    elif len(parts) == 1:
        address, mask = parts[0], ""
    else:
        raise ValueError("введите адрес в формате IP/префикс или IP маска")

    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        raise ValueError(f"некорректный IP-адрес: {address!r}") from None

    if not mask:
        raise ValueError("не указана маска")

    try:
        return ipaddress.ip_interface(f"{ip}/{mask}")
    except ValueError:
        raise ValueError(f"недопустимая маска или префикс: {mask!r}") from None


def same_subnet(a, b):
    """Проверяет, входит ли второй IP-адрес в подсеть первого."""
    network = parse_cidr(a).network
    address = ipaddress.ip_address(b.strip())
    return address in network
 
 
def with_growth(need, growth):
    """Число устройств с запасом роста growth % (округление вверх)."""
    return (need * (100 + growth) + 99) // 100
 
 
def prefix_for(hosts):
    """Минимальный префикс, которого хватит на hosts узлов."""
    prefix = 32
    while 2 ** (32 - prefix) - 2 < hosts:
        prefix -= 1
    return prefix
 
 
def vlsm(base_network, departments, growth=0):
    """departments: {название: число_устройств}. Возвращает список словарей."""
    base = ipaddress.ip_network(base_network, strict=False)
    plan = []
    # current = base.network_address
    # for name, need in sorted(departments.items(), key=lambda x: x[1], reverse=True):
    #     need_g = with_growth(need, growth)
    #     subnet = ipaddress.ip_network(f"{current}/{prefix_for(need_g)}")
    #     if not subnet.subnet_of(base):
    #         raise ValueError(f"Не хватает адресов для отдела «{name}»")
    #     plan.append({"name": name, "need": need, "need_g": need_g,
    #                  "subnet": subnet})
    #     current = subnet.broadcast_address + 1
    # return plan
    current = int(base.network_address)

    for name, need in sorted(
        departments.items(), key=lambda item: item[1], reverse=True
    ):
        need_g = with_growth(need, growth)
        if not 1 <= need_g <= 2**32 - 2:
            raise ValueError(f"Недопустимое число узлов для отдела «{name}»")

        prefix = prefix_for(need_g)
        size = 2 ** (32 - prefix)

        if current + size - 1 > int(base.broadcast_address):
            raise ValueError(f"Не хватает адресов для отдела «{name}»")

        subnet = ipaddress.IPv4Network((current, prefix))
        plan.append({
            "name": name,
            "need": need,
            "need_g": need_g,
            "subnet": subnet,
        })
        current += size

    return plan
 
 
# def plan_summary(base_network, plan):
#     """TODO (Задание 3): всего адресов, выделено, свободно, использование в %."""
#     raise NotImplementedError
 
 
# def check_plan(base_network, plan):
#     """TODO (Задание 3): вернуть список ошибок: подсеть вне базовой сети,
#     пересечение подсетей двух отделов. Пустой список - план корректен."""
#     raise NotImplementedError
 
 
# def min_base_prefix(base_network, departments, growth=0):
#     """TODO (Задание 3): если адресов не хватает, найти наименьшую сеть
#     (самый длинный префикс), в которую план помещается."""
#     raise NotImplementedError
 
 
# def summarize(plan):
#     """TODO (Задание 3): агрегировать подсети плана в один маршрут."""
#     raise NotImplementedError
def plan_summary(base, plan):
    network = ipaddress.ip_network(base, strict=False)
    allocated = sum(item["subnet"].num_addresses for item in plan)
    devices = sum(item["need"] for item in plan)
    usage = devices / allocated * 100 if allocated else 0

    return {
        "Всего адресов": network.num_addresses,
        "Выделено": allocated,
        "Свободно": network.num_addresses - allocated,
        "Использование, %": round(usage, 2),
    }


def check_plan(base, plan):
    network = ipaddress.ip_network(base, strict=False)
    errors = []

    for index, item in enumerate(plan):
        subnet = item["subnet"]
        if not subnet.subnet_of(network):
            errors.append(
                f"Подсеть отдела «{item['name']}» ({subnet}) "
                f"выходит за пределы {network}"
            )

        for other in plan[index + 1:]:
            if subnet.overlaps(other["subnet"]):
                errors.append(
                    f"Подсети отделов «{item['name']}» ({subnet}) и "
                    f"«{other['name']}» ({other['subnet']}) пересекаются"
                )

    return errors


def min_base_prefix(base, departments, growth=0):
    network = ipaddress.IPv4Network(base, strict=False)

    for prefix in range(network.prefixlen, -1, -1):
        candidate = ipaddress.IPv4Network(
            (network.network_address, prefix), strict=False
        )
        try:
            vlsm(candidate, departments, growth)
        except ValueError:
            continue
        return candidate

    raise ValueError("план не помещается ни в одну сеть IPv4")


def summarize(plan):
    subnets = [item["subnet"] for item in plan]
    if not subnets:
        return [], None

    routes = list(ipaddress.collapse_addresses(subnets))
    common = subnets[0]

    while any(not subnet.subnet_of(common) for subnet in subnets):
        common = common.supernet()

    return routes, common
 
 
def save_plan_csv(plan, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["department", "need", "need_with_growth", "subnet",
                    "gateway", "broadcast"])
        for p in plan:
            net = p["subnet"]
            w.writerow([p["name"], p["need"], p["need_g"], net,
                        net.network_address + 1, net.broadcast_address])
 
 
def print_plan(plan):
    print(f"\n{'Отдел':22}{'Нужно':>6}{'+запас':>8}  "
          f"{'Подсеть':20}{'Диапазон':34}Broadcast")
    for p in plan:
        net = p["subnet"]
        rng = f"{net.network_address + 1} - {net.broadcast_address - 1}"
        print(f"{p['name']:22}{p['need']:>6}{p['need_g']:>8}  "
              f"{str(net):20}{rng:34}{net.broadcast_address}")
 
 
# if __name__ == "__main__":
#     base = "192.168.100.0/24"
#     deps = {"Студенты": 100, "Преподаватели": 50,
#             "Администрация": 20, "Серверы": 10}
#     plan = vlsm(base, deps, growth=10)
#     print_plan(plan)
#     save_plan_csv(plan, "plan.csv")
#     for k, v in subnet_info("192.168.10.35/24").items():
#         print(f"{k:18}: {v}")


# if __name__ == "__main__":
#     base = "192.168.100.0/24"
#     deps = {"Студенты": 100, "Преподаватели": 50,
#             "Администрация": 20, "Серверы": 10}
#     plan = vlsm(base, deps, growth=10)
#     print_plan(plan)
#     save_plan_csv(plan, "plan.csv")

#     addresses = (
#         "192.168.10.35/24",
#         "10.0.0.5/30",
#         "172.16.40.10/20",
#         "169.254.1.5/16",
#         "8.8.8.8/32",
#         "127.0.0.1/8",
#     )

#     for address in addresses:
#         print(f"\n{address}")
#         for key, value in subnet_info(address).items():
#             print(f"{key:22}: {value}")

def run_vlsm():
    base = ipaddress.IPv4Network(
        input("Базовая сеть IPv4: ").strip(), strict=False
    )
    growth = int(input("Запас роста, %: ").strip())
    if growth < 0:
        raise ValueError("запас роста должен быть неотрицательным")

    text = input("Отделы в формате Название=Количество через запятую: ")
    departments = {}

    for entry in text.split(","):
        name, separator, count = entry.partition("=")
        name = name.strip()

        if not separator or not name:
            raise ValueError("укажите отделы в формате Название=Количество")
        if name in departments:
            raise ValueError(f"отдел «{name}» указан дважды")

        need = int(count.strip())
        if need <= 0:
            raise ValueError(f"число устройств отдела «{name}» должно быть больше 0")

        departments[name] = need

    try:
        plan = vlsm(base, departments, growth)
    except ValueError as error:
        print(f"Ошибка: {error}")
        suggestion = min_base_prefix(base, departments, growth)
        print(f"Рекомендуемая сеть: {suggestion}")
        return

    print_plan(plan)

    print("\nИтоги")
    for label, value in plan_summary(base, plan).items():
        print(f"{label}: {value}")

    errors = check_plan(base, plan)
    if errors:
        for error in errors:
            print(f"Ошибка плана: {error}")
        return

    print("Проверка: план корректен")
    routes, common = summarize(plan)
    print("Точные маршруты:", ", ".join(str(route) for route in routes))
    print(f"Общий агрегированный маршрут: {common}")

    save_plan_csv(plan, "plan_v12.csv")
    print("План сохранён в plan_v12.csv")

def main():
    try:
        while True:
            print("\n==== Сетевой калькулятор ====")
            print("1 - Информация о подсети")
            print("2 - Находятся ли два узла в одной подсети")
            print("3 - План VLSM для своего варианта")
            print("0 - Выход")

            choice = input("Ваш выбор: ").strip()

            try:
                if choice == "1":
                    text = input("Введите IP-адрес с маской: ")
                    iface = parse_cidr(text)
                    for key, value in subnet_info(str(iface)).items():
                        print(f"{key:22}: {value}")

                elif choice == "2":
                    first = input("Введите первый IP-адрес с маской: ")
                    second = input("Введите второй IP-адрес без маски: ")
                    result = same_subnet(first, second)
                    if result:
                        print("Да, второй адрес находится в подсети первого.")
                    else:
                        print("Нет, второй адрес находится вне подсети первого.")

                # elif choice == "3":
                #     print("План VLSM будет добавлен в задании 3.")
                elif choice == "3":
                    run_vlsm()

                elif choice == "0":
                    break

                else:
                    print("Ошибка: выберите пункт 0, 1, 2 или 3.")

            except ValueError as error:
                print(f"Ошибка: {error}")

    except (KeyboardInterrupt, EOFError):
        print()

    print("Работа завершена")


if __name__ == "__main__":
    main()