import socket
import threading

def forward(src, dst):
    try:
        while True:
            data = src.recv(8192)
            if not data:
                break
            dst.sendall(data)
    except Exception:
        pass
    finally:
        try: src.close()
        except Exception: pass
        try: dst.close()
        except Exception: pass

def handle_client(client_socket):
    try:
        target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        target_socket.connect(('127.0.0.1', 11434))
        t1 = threading.Thread(target=forward, args=(client_socket, target_socket), daemon=True)
        t2 = threading.Thread(target=forward, args=(target_socket, client_socket), daemon=True)
        t1.start()
        t2.start()
    except Exception:
        client_socket.close()

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 11435))
    server.listen(64)
    print("Ollama Host Proxy running on 0.0.0.0:11435 -> 127.0.0.1:11434")
    while True:
        client, _ = server.accept()
        threading.Thread(target=handle_client, args=(client,), daemon=True).start()

if __name__ == "__main__":
    main()
