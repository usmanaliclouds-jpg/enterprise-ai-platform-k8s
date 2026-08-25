import socket
import threading
import json

LISTEN_PORT = 11435
TARGET_HOST = '127.0.0.1'
TARGET_PORT = 11434

def handle_client(client_socket):
    target_socket = None
    try:
        request_data = bytearray()
        client_socket.settimeout(2.0)

        # Read HTTP request header
        while True:
            try:
                chunk = client_socket.recv(4096)
                if not chunk:
                    break
                request_data.extend(chunk)
                if b"\r\n\r\n" in request_data:
                    break
            except socket.timeout:
                break

        if not request_data:
            client_socket.close()
            return

        header_part, body_part = request_data.split(b"\r\n\r\n", 1)

        # Check if POST and has Content-Length to read rest of body
        if request_data.startswith(b"POST"):
            content_length = 0
            for line in header_part.split(b"\r\n"):
                if line.lower().startswith(b"content-length:"):
                    content_length = int(line.split(b":")[1].strip())
            
            while len(body_part) < content_length:
                try:
                    chunk = client_socket.recv(4096)
                    if not chunk: break
                    body_part.extend(chunk)
                except socket.timeout:
                    break

            # Strip 'tools' from POST body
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
                    body_part = new_body
            except Exception:
                pass

        full_request = header_part + b"\r\n\r\n" + body_part

        # Connect to real Ollama
        target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        target_socket.connect((TARGET_HOST, TARGET_PORT))
        target_socket.sendall(full_request)

        client_socket.settimeout(None)
        target_socket.settimeout(None)

        # Relay response back to client immediately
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
