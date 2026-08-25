import asyncio
import json

LISTEN_PORT = 11435
TARGET_HOST = '127.0.0.1'
TARGET_PORT = 11434

async def handle_client(reader, writer):
    t_writer = None
    try:
        header_data = bytearray()
        while b"\r\n\r\n" not in header_data:
            chunk = await reader.read(4096)
            if not chunk:
                break
            header_data.extend(chunk)

        if not header_data:
            writer.close()
            await writer.wait_closed()
            return

        header_part, body_part = header_data.split(b"\r\n\r\n", 1)

        # Read remaining body for POST requests
        if header_data.startswith(b"POST"):
            content_length = 0
            for line in header_part.split(b"\r\n"):
                if line.lower().startswith(b"content-length:"):
                    content_length = int(line.split(b":")[1].strip())
            
            while len(body_part) < content_length:
                chunk = await reader.read(4096)
                if not chunk:
                    break
                body_part.extend(chunk)

            # Strip 'tools' from POST payload to avoid 400 errors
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

        # Connect to Ollama target
        t_reader, t_writer = await asyncio.open_connection(TARGET_HOST, TARGET_PORT)
        t_writer.write(full_request)
        await t_writer.drain()

        # Forward response back to client immediately
        while True:
            resp = await t_reader.read(8192)
            if not resp:
                break
            writer.write(resp)
            await writer.drain()

    except Exception:
        pass
    finally:
        if t_writer:
            try:
                t_writer.close()
                await t_writer.wait_closed()
            except Exception: pass
        try:
            writer.close()
            await writer.wait_closed()
        except Exception: pass

async def main():
    server = await asyncio.start_server(handle_client, '0.0.0.0', LISTEN_PORT)
    print(f"Async Ollama Proxy running on 0.0.0.0:{LISTEN_PORT} -> {TARGET_HOST}:{TARGET_PORT}")
    async with server:
        await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())
