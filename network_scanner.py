import socket
import threading
from queue import Queue
from datetime import datetime
import os

# ===== ВВОД =====
target = input("Введите IP / домен / диапазон (например 192.168.1.1-254): ")
start_port = int(input("Начальный порт: "))
end_port = int(input("Конечный порт: "))
threads_count = 300
save_to_file = True

# ===== СЕРВИСЫ =====
common_ports = {
    21: "FTP", 22: "SSH", 23: "TELNET", 25: "SMTP",
    53: "DNS", 80: "HTTP", 110: "POP3", 139: "NetBIOS",
    143: "IMAP", 443: "HTTPS", 445: "SMB",
    3306: "MySQL", 3389: "RDP", 8080: "HTTP-ALT"
}

# ===== ГЕНЕРАЦИЯ IP =====
def generate_ips(target):
    if "-" in target:
        base = ".".join(target.split(".")[:-1])
        start, end = target.split(".")[-1].split("-")
        return [f"{base}.{i}" for i in range(int(start), int(end)+1)]
    else:
        try:
            return [socket.gethostbyname(target)]
        except:
            print("Ошибка: не удалось найти хост")
            return []

# ===== ОПРЕДЕЛЕНИЕ ОС (примерно) =====
def guess_os(ttl):
    if ttl <= 64:
        return "Linux/Unix"
    elif ttl <= 128:
        return "Windows"
    else:
        return "Unknown"

# ===== БАННЕР =====
def grab_banner(ip, port):
    try:
        sock = socket.socket()
        sock.settimeout(1)
        sock.connect((ip, port))
        sock.send(b"HEAD / HTTP/1.0\r\n\r\n")
        banner = sock.recv(1024).decode(errors="ignore").strip()
        sock.close()
        return banner[:100]
    except:
        return ""

# ===== СКАН =====
def scan_worker():
    while not queue.empty():
        ip, port = queue.get()
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.3)
            result = sock.connect_ex((ip, port))

            if result == 0:
                service = common_ports.get(port, "Unknown")
                banner = grab_banner(ip, port)

                output = f"[+] {ip}:{port} ({service})"
                if banner:
                    output += f"\n    Banner: {banner}"

                print(output)
                results.append(output)

            sock.close()
        except:
            pass
        queue.task_done()

# ===== ПИНГ ХОСТА =====
def is_host_alive(ip):
    response = os.system(f"ping -c 1 -W 1 {ip} > /dev/null 2>&1")
    return response == 0

# ===== ЗАПУСК =====
ips = generate_ips(target)
queue = Queue()
results = []

print(f"\n🎯 Цели: {ips}")
print("⏳ Начало сканирования...\n")

start_time = datetime.now()

for ip in ips:
    if is_host_alive(ip):
        print(f"🟢 Хост активен: {ip}")
        for port in range(start_port, end_port+1):
            queue.put((ip, port))
    else:
        print(f"🔴 Хост не отвечает: {ip}")

# ===== ПОТОКИ =====
for _ in range(threads_count):
    t = threading.Thread(target=scan_worker)
    t.daemon = True
    t.start()

queue.join()

# ===== СОХРАНЕНИЕ =====
if save_to_file:
    with open("scan_results.txt", "w", encoding="utf-8") as f:
        for line in results:
            f.write(line + "\n")

# ===== ВЫВОД =====
end_time = datetime.now()
duration = end_time - start_time

print("\n====== ИТОГ ======")
print(f"Найдено открытых портов: {len(results)}")
print(f"⏱️ Время: {duration}")

if save_to_file:
    print("📁 Сохранено в scan_results.txt")

print("✅ Готово")