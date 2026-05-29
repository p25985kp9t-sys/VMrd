import socket
import threading
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
from io import BytesIO

# !!! PUT YOUR APPONFLY SERVER IP ADDRESS HERE ONCE !!!
SERVER_IP = "pythonconnector.duckdns.org"

class GlobalClientApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Global Client Login")
        self.root.geometry("350x200")
        self.root.configure(bg="#1e1e2e")

        tk.Label(root, text="ENTER 2-DIGIT CODE", font=("Helvetica", 11, "bold"), fg="#89b4fa", bg="#1e1e2e").pack(pady=(30, 5))
        self.code_entry = tk.Entry(root, font=("Helvetica", 18, "bold"), width=5, justify="center", bg="#313244", fg="#cdd6f4", insertbackground="white")
        self.code_entry.pack(pady=10)
        self.code_entry.focus()

        self.connect_btn = tk.Button(root, text="Connect", font=("Helvetica", 10, "bold"), bg="#a6e3a1", fg="#11111b", command=self.verify_code)
        self.connect_btn.pack(pady=15)
        
        self.input_socket = None

    def verify_code(self):
        code = self.code_entry.get().strip()
        if len(code) != 2 or not code.isdigit():
            messagebox.showerror("Error", "Enter a valid 2-digit number.")
            return
        threading.Thread(target=self.query_proxy, args=(code,), daemon=True).start()

    def query_proxy(self, code):
        try:
            handshake = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            handshake.connect((SERVER_IP, 5555))
            handshake.sendall(f"CLIENT:{code}".encode())
            response = handshake.recv(1024).decode()
            handshake.close()

            if "ERROR" in response:
                messagebox.showerror("Error", "Session code not found on cloud server.")
            else:
                self.root.after(0, self.initialize_streaming_ui, code)
        except Exception as e:
            messagebox.showerror("Error", f"Cloud server unreachable: {e}")

    def initialize_streaming_ui(self, code):
        for widget in self.root.winfo_children():
            widget.destroy()
        
        self.root.geometry("800x450")
        self.canvas = tk.Canvas(self.root, width=800, height=450, bg="black")
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<Motion>", self.send_mouse_move)
        self.canvas.bind("<Button-1>", self.send_mouse_click)

        threading.Thread(target=self.attach_streams, args=(code,), daemon=True).start()

    def attach_streams(self, code):
        try:
            # Attach out to input pipe
            self.input_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.input_socket.connect((SERVER_IP, 7777))
            self.input_socket.sendall(f"CLIENT:{code}\n".encode())

            # Attach out to video pipe
            stream_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            stream_socket.connect((SERVER_IP, 6666))
            stream_socket.sendall(f"CLIENT:{code}\n".encode())

            while True:
                size_bytes = stream_socket.recv(4)
                if not size_bytes: break
                size = int.from_bytes(size_bytes, byteorder='big')

                data = b""
                while len(data) < size:
                    packet = stream_socket.recv(size - len(data))
                    if not packet: break
                    data += packet

                img_iter = Image.open(BytesIO(data))
                self.render_frame = ImageTk.PhotoImage(img_iter)
                self.canvas.create_image(0, 0, anchor="nw", image=self.render_frame)
                self.root.update_idletasks()
        except Exception:
            pass

    def send_mouse_move(self, event):
        if self.input_socket:
            pct_x = event.x / 800
            pct_y = event.y / 450
            try: self.input_socket.sendall(f"MOVE:{pct_x}:{pct_y}\n".encode())
            except Exception: pass

    def send_mouse_click(self, event):
        if self.input_socket:
            pct_x = event.x / 800
            pct_y = event.y / 450
            try: self.input_socket.sendall(f"CLICK:{pct_x}:{pct_y}\n".encode())
            except Exception: pass

if __name__ == "__main__":
    root = tk.Tk()
    app = GlobalClientApp(root)
    root.mainloop()
