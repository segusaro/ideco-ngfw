#!/usr/bin/env python3
"""
Ideco NGFW API Example - Creating a Forward Rule
Based on: https://docs.ideco.ru/v21/ru/ngfw/api/examples/creating-a-forward-rule

Задача: создать правило FORWARD для протокола TCP и отредактировать, указав время действия.

Для правила создаются:
- Диапазон IP-адресов (192.168.0.1-192.168.0.20)
- Список адресов в качестве источника (9.9.9.9, 9.9.9.10)
- Время действия (с 09:00 по 18:00, с понедельника по пятницу)

ВАЖНО для macOS с LibreSSL:
Ideco NGFW поддерживает TLS 1.3, но LibreSSL 2.8.3 (встроенный в macOS) не поддерживает TLS 1.3.
Решения:
1. Установить Python с OpenSSL через Homebrew:
   brew install python@3.11
   /usr/local/bin/python3.11 ideco-api-example.py
   
2. Или понизить версию urllib3:
   pip3 install 'urllib3<2.0' --force-reinstall
   
3. Или использовать curl напрямую (как в оригинальной документации Ideco)
"""

import requests
import json
import ssl
from typing import Dict, Any, Optional

# Configuration
IDECO_HOST = "x.x.x.x"  # Replace with your Ideco NGFW IP address
IDECO_PORT = "8443"
USERNAME = "логин"  # Replace with your username
PASSWORD = "пароль"  # Replace with your password

# Base URL
BASE_URL = f"https://{IDECO_HOST}:{IDECO_PORT}"

# Disable SSL warnings
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configure session with TLS 1.2+ support
try:
    from requests.adapters import HTTPAdapter
    from urllib3.util.ssl_ import create_urllib3_context
    
    class TLS12Adapter(HTTPAdapter):
        """
        Custom adapter to use TLS 1.2+ (compatible with both LibreSSL and OpenSSL)
        Ideco NGFW supports TLS 1.3, but we use TLS 1.2 as minimum for LibreSSL compatibility
        """
        def init_poolmanager(self, *args, **kwargs):
            context = create_urllib3_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            # Try to set TLS 1.2 as minimum (works with both LibreSSL and OpenSSL)
            try:
                # For Python 3.7+
                if hasattr(ssl, 'TLSVersion'):
                    context.minimum_version = ssl.TLSVersion.TLSv1_2
                    context.maximum_version = ssl.TLSVersion.MAXIMUM_SUPPORTED
                else:
                    # Fallback for older Python
                    context.options |= ssl.OP_NO_SSLv2
                    context.options |= ssl.OP_NO_SSLv3
                    context.options |= ssl.OP_NO_TLSv1
                    context.options |= ssl.OP_NO_TLSv1_1
            except Exception as e:
                print(f"⚠ Предупреждение при настройке TLS версии: {e}")
            
            kwargs['ssl_context'] = context
            return super().init_poolmanager(*args, **kwargs)
    
    # Session for cookie management with custom adapter
    session = requests.Session()
    session.verify = False
    session.mount('https://', TLS12Adapter())
    print("✓ Используется кастомный TLS 1.2+ адаптер")
    
except Exception as e:
    # Fallback to basic session if custom adapter fails
    print(f"⚠ Предупреждение: Не удалось настроить кастомный SSL адаптер: {e}")
    print("  Используется стандартная конфигурация...")
    print("  Если возникнут ошибки SSL, попробуйте:")
    print("    pip3 install 'urllib3<2.0' --force-reinstall")
    session = requests.Session()
    session.verify = False


def login(username: str, password: str) -> bool:
    """
    Шаг 1: Авторизация администратора
    
    Args:
        username: Логин администратора
        password: Пароль администратора
    
    Returns:
        True if login successful
    """
    url = f"{BASE_URL}/web/auth/login"
    data = {
        "login": username,
        "password": password,
        "rest_path": "/"
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        print(f"✓ Шаг 1: Авторизация успешна (Status: {response.status_code})")
        return True
    except requests.exceptions.RequestException as e:
        print(f"✗ Ошибка авторизации: {e}")
        return False


def create_ip_range(title: str, comment: str, start_ip: str, end_ip: str) -> Optional[str]:
    """
    Шаг 2: Создание объекта Диапазон IP-адресов
    
    Args:
        title: Название диапазона
        comment: Комментарий
        start_ip: Начальный IP-адрес
        end_ip: Конечный IP-адрес
    
    Returns:
        ID созданного объекта или None
    """
    url = f"{BASE_URL}/aliases/ip_ranges"
    data = {
        "title": title,
        "comment": comment,
        "start": start_ip,
        "end": end_ip
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        ip_range_id = result.get("id")
        print(f"✓ Шаг 2: Создан диапазон IP-адресов: {ip_range_id}")
        print(f"  Диапазон: {start_ip} - {end_ip}")
        return ip_range_id
    except requests.exceptions.RequestException as e:
        print(f"✗ Ошибка создания диапазона IP: {e}")
        return None


def create_ip_address(title: str, comment: str, ip_address: str) -> Optional[str]:
    """
    Шаг 3a: Создание объекта IP-адрес
    
    Args:
        title: Название
        comment: Комментарий
        ip_address: IP-адрес
    
    Returns:
        ID созданного объекта или None
    """
    url = f"{BASE_URL}/aliases/ip_addresses"
    data = {
        "title": title,
        "comment": comment,
        "value": ip_address
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        ip_id = result.get("id")
        print(f"  ✓ Создан IP-адрес {ip_address}: {ip_id}")
        return ip_id
    except requests.exceptions.RequestException as e:
        print(f"  ✗ Ошибка создания IP-адреса {ip_address}: {e}")
        return None


def create_address_list(title: str, comment: str, ip_ids: list) -> Optional[str]:
    """
    Шаг 3b: Создание объекта Список IP-объектов
    
    Args:
        title: Название списка
        comment: Комментарий
        ip_ids: Список ID IP-адресов
    
    Returns:
        ID созданного списка или None
    """
    url = f"{BASE_URL}/aliases/lists/addresses"
    data = {
        "title": title,
        "comment": comment,
        "values": ip_ids
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        list_id = result.get("id")
        print(f"✓ Шаг 3: Создан список IP-объектов: {list_id}")
        print(f"  Содержит: {len(ip_ids)} адресов")
        return list_id
    except requests.exceptions.RequestException as e:
        print(f"✗ Ошибка создания списка адресов: {e}")
        return None


def create_time_range(title: str, comment: str, weekdays: list, start_time: str, end_time: str) -> Optional[str]:
    """
    Шаг 4: Создание объекта Время
    
    Args:
        title: Название
        comment: Комментарий
        weekdays: Список дней недели (1=Пн, 2=Вт, ..., 7=Вс)
        start_time: Время начала (формат HH:MM)
        end_time: Время окончания (формат HH:MM)
    
    Returns:
        ID созданного объекта или None
    """
    url = f"{BASE_URL}/aliases/time_ranges"
    data = {
        "title": title,
        "comment": comment,
        "weekdays": weekdays,
        "start": start_time,
        "end": end_time,
        "period": None
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        time_range_id = result.get("id")
        print(f"✓ Шаг 4: Создан объект Время: {time_range_id}")
        print(f"  Расписание: {comment}")
        return time_range_id
    except requests.exceptions.RequestException as e:
        print(f"✗ Ошибка создания объекта Время: {e}")
        return None


def create_forward_rule(
    action: str,
    source_addresses: list,
    destination_addresses: list,
    protocol: str = "protocol.tcp",
    source_ports: list = None,
    destination_ports: list = None,
    timetable: list = None,
    comment: str = "",
    enabled: bool = True,
    parent_id: str = "f3ffde22-a562-4f43-ac04-c40fcec6a88c"
) -> Optional[int]:
    """
    Шаг 5: Создание правила межсетевого экрана FORWARD
    
    Args:
        action: Действие ('accept' или 'drop')
        source_addresses: Список ID источников
        destination_addresses: Список ID назначений
        protocol: Протокол (по умолчанию 'protocol.tcp')
        destination_ports: Список портов назначения
        timetable: Список ID расписаний
        comment: Комментарий
        enabled: Включено ли правило
        parent_id: ID родительского элемента
    
    Returns:
        ID созданного правила или None
    """
    url = f"{BASE_URL}/firewall/rules/forward"
    
    if source_ports is None:
        source_ports = ["any"]
    
    if destination_ports is None:
        destination_ports = ["any"]
    
    if timetable is None:
        timetable = ["any"]
    
    # Format sources and destinations as objects with addresses field
    sources_formatted = [{"addresses": source_addresses, "addresses_negate": False}]
    destinations_formatted = [{"addresses": destination_addresses, "addresses_negate": False}]
    
    data = {
        "action": action,
        "comment": comment,
        "destinations": destinations_formatted,
        "destination_ports": destination_ports,
        "source_ports": source_ports,
        "dpi_enabled": False,
        "dpi_profile": "",
        "ips_enabled": False,
        "ips_profile": "",
        "logging": False,
        "enabled": enabled,
        "hip_profiles": [],
        "hip_profiles_negate": False,
        "incoming_interface": "any",
        "outgoing_interface": "any",
        "protocol": protocol,
        "sources": sources_formatted,
        "timetable": timetable,
        "parent_id": parent_id
    }
    
    try:
        response = session.post(url, json=data)
        response.raise_for_status()
        result = response.json()
        rule_id = result.get("id")
        print(f"✓ Шаг 5: Создано правило FORWARD: ID {rule_id}")
        print(f"  Действие: {action}")
        print(f"  Протокол: {protocol}")
        return rule_id
    except requests.exceptions.RequestException as e:
        print(f"✗ Ошибка создания правила: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Ответ сервера: {e.response.text}")
        return None


def update_forward_rule(
    rule_id: int,
    action: str,
    source_addresses: list,
    destination_addresses: list,
    timetable: list,
    protocol: str = "protocol.tcp",
    source_ports: list = None,
    destination_ports: list = None,
    comment: str = "",
    enabled: bool = True,
    parent_id: str = "f3ffde22-a562-4f43-ac04-c40fcec6a88c"
) -> bool:
    """
    Шаг 6: Редактирование правила с указанием времени действия
    
    Args:
        rule_id: ID правила для редактирования
        action: Действие ('accept' или 'drop')
        source_addresses: Список ID источников
        destination_addresses: Список ID назначений
        timetable: Список ID расписаний
        protocol: Протокол
        destination_ports: Список портов назначения
        comment: Комментарий
        enabled: Включено ли правило
        parent_id: ID родительского элемента
    
    Returns:
        True если успешно
    """
    url = f"{BASE_URL}/firewall/rules/forward/{rule_id}"
    
    if source_ports is None:
        source_ports = ["any"]
    
    if destination_ports is None:
        destination_ports = ["any"]
    
    # Format sources and destinations as objects with addresses field
    sources_formatted = [{"addresses": source_addresses, "addresses_negate": False}]
    destinations_formatted = [{"addresses": destination_addresses, "addresses_negate": False}]
    
    data = {
        "action": action,
        "comment": comment,
        "destinations": destinations_formatted,
        "destination_ports": destination_ports,
        "source_ports": source_ports,
        "dpi_enabled": False,
        "dpi_profile": "",
        "ips_enabled": False,
        "ips_profile": "",
        "logging": False,
        "enabled": enabled,
        "hip_profiles": [],
        "hip_profiles_negate": False,
        "incoming_interface": "any",
        "outgoing_interface": "any",
        "protocol": protocol,
        "sources": sources_formatted,
        "timetable": timetable,
        "parent_id": parent_id
    }
    
    try:
        response = session.patch(url, json=data)
        response.raise_for_status()
        print(f"✓ Шаг 6: Правило {rule_id} успешно отредактировано")
        print(f"  Добавлено расписание: {timetable}")
        return True
    except requests.exceptions.RequestException as e:
        print(f"✗ Ошибка редактирования правила: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"  Ответ сервера: {e.response.text}")
        return False


def main():
    """
    Основная функция - выполнение всех шагов примера
    """
    print("=" * 70)
    print("Ideco NGFW API - Создание правила FORWARD")
    print("=" * 70)
    print()
    
    # Шаг 1: Авторизация
    print("Шаг 1: Авторизация администратора")
    print("-" * 70)
    if not login(USERNAME, PASSWORD):
        print("Не удалось авторизоваться. Проверьте учетные данные.")
        return
    print()
    
    # Шаг 2: Создание диапазона IP-адресов
    print("Шаг 2: Создание диапазона IP-адресов")
    print("-" * 70)
    ip_range_id = create_ip_range(
        title="test ip range",
        comment="test ip range",
        start_ip="192.168.0.1",
        end_ip="192.168.0.20"
    )
    if not ip_range_id:
        print("Не удалось создать диапазон IP-адресов")
        return
    print()
    
    # Шаг 3: Создание списка IP-объектов
    print("Шаг 3: Создание списка IP-объектов")
    print("-" * 70)
    
    # Создаем два IP-адреса
    ip_ids = []
    for ip in ["9.9.9.9", "9.9.9.10"]:
        ip_id = create_ip_address(
            title=f"IP {ip}",
            comment=f"IP адрес {ip}",
            ip_address=ip
        )
        if ip_id:
            ip_ids.append(ip_id)
    
    if len(ip_ids) != 2:
        print("Не удалось создать IP-адреса")
        return
    
    # Создаем список адресов
    address_list_id = create_address_list(
        title="Список источников",
        comment="9.9.9.9, 9.9.9.10",
        ip_ids=ip_ids
    )
    if not address_list_id:
        print("Не удалось создать список адресов")
        return
    print()
    
    # Шаг 4: Создание объекта Время
    print("Шаг 4: Создание объекта Время")
    print("-" * 70)
    time_range_id = create_time_range(
        title="Рабочее время",
        comment="пн-пт 09:00-18:00",
        weekdays=[1, 2, 3, 4, 5],  # Понедельник-Пятница
        start_time="09:00",
        end_time="18:00"
    )
    if not time_range_id:
        print("Не удалось создать объект Время")
        return
    print()
    
    # Шаг 5: Создание правила FORWARD
    print("Шаг 5: Создание правила межсетевого экрана FORWARD")
    print("-" * 70)
    rule_id = create_forward_rule(
        action="drop",
        source_addresses=[address_list_id],
        destination_addresses=[ip_range_id],
        protocol="protocol.tcp",
        destination_ports=["any"],
        timetable=["any"],
        comment="",
        enabled=True
    )
    if not rule_id:
        print("Не удалось создать правило")
        return
    print()
    
    # Шаг 6: Редактирование правила с добавлением времени
    print("Шаг 6: Редактирование правила - добавление расписания")
    print("-" * 70)
    success = update_forward_rule(
        rule_id=rule_id,
        action="drop",
        source_addresses=[address_list_id],
        destination_addresses=[ip_range_id],
        timetable=[time_range_id],  # Теперь используем созданное расписание
        protocol="protocol.tcp",
        destination_ports=["any"],
        comment="",
        enabled=True
    )
    print()
    
    if success:
        print("=" * 70)
        print("✓ Все шаги выполнены успешно!")
        print("=" * 70)
        print()
        print("Создано:")
        print(f"  - Диапазон IP: {ip_range_id} (192.168.0.1-192.168.0.20)")
        print(f"  - Список адресов: {address_list_id} (9.9.9.9, 9.9.9.10)")
        print(f"  - Расписание: {time_range_id} (пн-пт 09:00-18:00)")
        print(f"  - Правило FORWARD: ID {rule_id}")
        print()
    else:
        print("Не удалось завершить все шаги")


if __name__ == "__main__":
    # Проверка конфигурации
    if IDECO_HOST == "x.x.x.x" or USERNAME == "логин" or PASSWORD == "пароль":
        print("⚠ ВНИМАНИЕ: Необходимо настроить параметры подключения!")
        print()
        print("Обновите следующие переменные в скрипте:")
        print("  - IDECO_HOST: IP-адрес вашего Ideco NGFW")
        print("  - USERNAME: Логин администратора")
        print("  - PASSWORD: Пароль администратора")
        print()
        print("Пример:")
        print('  IDECO_HOST = "192.168.1.1"')
        print('  USERNAME = "admin"')
        print('  PASSWORD = "your_password"')
        print()
    else:
        main()