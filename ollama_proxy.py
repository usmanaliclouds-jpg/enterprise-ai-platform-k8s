import socket
import threading
import json
import re

LISTEN_PORT = 11435
TARGET_HOST = '127.0.0.1'
TARGET_PORT = 11434

def handle_client(client_socket):
    target_socket = None
    try:
        request_data = bytearray()
        client_socket.settimeout(5.0)

        while True:
            try:
                chunk = client_socket.recv(4096)
                if not chunk:
                    break
                request_data.extend(chunk)
                if b"\r\n\r\n" in request_data:
                    header_part, body_part = request_data.split(b"\r\n\r\n", 1)
                    content_length = 0
                    for line in header_part.split(b"\r\n"):
                        if line.lower().startswith(b"content-length:"):
                            content_length = int(line.split(b":")[1].strip())
                    if len(body_part) >= content_length:
                        break
            except socket.timeout:
                break

        if not request_data:
            client_socket.close()
            return

        # Strip 'tools' from POST body to avoid "does not support tools" 400 errors
        if b"POST" in request_data and b"\r\n\r\n" in request_data:
            header_part, body_part = request_data.split(b"\r\n\r\n", 1)
            try:
                data = json.loads(body_part.decode('utf-8'))
                if isinstance(data, dict) and 'tools' in data:
                    del data['tools']
                    new_body = json.dumps(data).encode('utf-8')
                    lines = header_part.split(b"\r\n")
                    new_lines = []
                    for l in lines:
                        if l.lower().startswith(b"content-length:"):
                            new_lines.append(f"Content-Length: {len(new_body)}".encode('utf-8'))
                        else:
                            new_lines.append(l)
                    header_part = b"\r\n".join(new_lines)
                    request_data = header_part + b"\r\n\r\n" + new_body
            except Exception:
                pass

        target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        target_socket.connect((TARGET_HOST, TARGET_PORT))
        target_socket.sendall(request_data)

        client_socket.settimeout(None)
        target_socket.settimeout(None)

        while True:
            resp_chunk = target_socket.recv(8192)
            if not resp_chunk:
                break
            client_socket.sendall(resp_chunk)

    except Exception:
        pass
    finally:
        try: client_socket.close()
        except Exception: pass
        if target_socket:
            try: target_socket.close()
            except Exception: pass

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', LISTEN_PORT))
    server.listen(128)
    print(f"Ollama Smart Proxy: 0.0.0.0:{LISTEN_PORT} -> {TARGET_HOST}:{TARGET_PORT}")
    while True:
        client, _ = server.accept()
        threading.Thread(target=handle_client, args=(client,), daemon=True).start()

if __name__ == "__main__":
    main()
