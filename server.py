import socket
import threading

# Global database to route traffic
# Structure: { "42": { "host_stream_conn": conn, "host_input_conn": conn } }
sessions = {}

def run_handshake_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 5555))
    server.listen()
    print("[SERVER] Registry listening on port 5555...")

    while True:
        conn, addr = server.accept()
        try:
            data = conn.recv(1024).decode().strip().split(":")
            role, code = data[0], data[1]

            if role == "HOST":
                if code not in sessions:
                    sessions[code] = {"host_stream": None, "host_input": None, "client_stream": None, "client_input": None}
                print(f"[SERVER] Code {code} initialized by Host.")
                conn.sendall(b"SUCCESS")
            elif role == "CLIENT":
                if code in sessions:
                    conn.sendall(b"FOUND")
                else:
                    conn.sendall(b"ERROR: NOT_FOUND")
        except Exception:
            pass
        finally:
            conn.close()

def run_stream_bridge():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 6666))
    server.listen()
    print("[SERVER] Video Bridge listening on port 6666...")

    while True:
        conn, addr = server.accept()
        threading.Thread(target=manage_stream_link, args=(conn,), daemon=True).start()

def manage_stream_link(conn):
    try:
        header = conn.recv(1024).decode().strip().split(":")
        role, code = header[0], header[1]
        
        if role == "HOST":
            sessions[code]["host_stream"] = conn
        elif role == "CLIENT":
            sessions[code]["client_stream"] = conn
            # Start bridging data once pair exists
            threading.Thread(target=pipe_bytes, args=(sessions[code]["host_stream"], sessions[code]["client_stream"]), daemon=True).start()
    except Exception:
        pass

def run_input_bridge():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(('0.0.0.0', 7777))
    server.listen()
    print("[SERVER] Control Bridge listening on port 7777...")

    while True:
        conn, addr = server.accept()
        threading.Thread(target=manage_input_link, args=(conn,), daemon=True).start()

def manage_input_link(conn):
    try:
        header = conn.recv(1024).decode().strip().split(":")
        role, code = header[0], header[1]
        
        if role == "HOST":
            sessions[code]["host_input"] = conn
        elif role == "CLIENT":
            sessions[code]["client_input"] = conn
            threading.Thread(target=pipe_bytes, args=(sessions[code]["client_input"], sessions[code]["host_input"]), daemon=True).start()
    except Exception:
        pass

def pipe_bytes(source, destination):
    """Continuously relays raw stream buffers from source to target across the cloud"""
    try:
        while True:
            buffer = source.recv(4096)
            if not buffer: break
            destination.sendall(buffer)
    except Exception:
        pass
    finally:
        try: source.close()
        except: pass
        try: destination.close()
        except: pass

if __name__ == "__main__":
    threading.Thread(target=run_handshake_server, daemon=True).start()
    threading.Thread(target=run_stream_bridge, daemon=True).start()
    threading.Thread(target=run_input_bridge, daemon=True).start()
    
    # Keep main thread alive
    while True:
        threading.Event().wait(1000)
