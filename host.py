import socket
import random
import threading
import time
import tkinter as tk
import mss
import pyautogui
from PIL import Image
from io import BytesIO

# !!! PUT YOUR APPONFLY SERVER IP ADDRESS HERE ONCE !!!
SERVER_IP = "pythonconnector.duckdns.org"

pyautogui.PAUSE = 0

class GlobalHostApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Global Host Engine")
        self.root.geometry("350x250")
        self.root.configure(bg="#1e1e2e")

        self.my_code = str(random.randint(10, 99))

        tk.Label(root, text="GLOBAL CONNECTION CODE", font=("Helvetica", 10, "bold"), fg="#89b4fa", bg="#1e1e2e").pack(pady=(30, 5))
        self.code_label = tk.Label(root, text=self.my_code, font=("Helvetica", 48, "bold"), fg="#a6e3a1", bg="#1e1e2e")
        self.code_label.pack()
        
        self.status_label = tk.Label(root, text="Connecting to cloud proxy...", font=("Helvetica", 10), fg="#cdd6f4", bg="#1e1e2e")
        self.status_label.pack(pady=20)

        threading.Thread(target=self.bind_to_cloud, daemon=True).start()

    def bind_to_cloud(self):
        try:
            # 1. Register Code
            handshake = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            handshake.connect((SERVER_IP, 5555))
            handshake.sendall(f"HOST:{self.my_code}".encode())
            response = handshake.recv(1024).decode()
            handshake.close()

            if response == "SUCCESS":
                self.status_label.config(text="Cloud matching active. Linking pipelines...", fg="#f9e2af")
                
                # 2. Open Persistent Stream Pipeline
                self.stream_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.stream_sock.connect((SERVER_IP, 6666))
                self.stream_sock.sendall(f"HOST:{self.my_code}\n".encode())

                # 3. Open Persistent Input Control Pipeline
                self.input_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.input_sock.connect((SERVER_IP, 7777))
                self.input_sock.sendall(f"HOST:{self.my_code}\n".encode())

                self.status_label.config(text="Ready! Standby for client entry...", fg="#a6e3a1")
                
                # Launch background listeners
                threading.Thread(target=self.process_screen_loop, daemon=True).start()
                threading.Thread(target=self.process_input_loop, daemon=True).start()
        except Exception as e:
            self.status_label.config(text="Cloud Handshake Failed", fg="#f38ba8")

    def process_screen_loop(self):
        with mss.mss() as sct:
            monitor = sct.monitors[1]
            while True:
                try:
                    sct_img = sct.grab(monitor)
                    img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                    img = img.resize((800, 450))
                    
                    img_buffer = BytesIO()
                    img.save(img_buffer, format="JPEG", quality=45)
                    img_bytes = img_buffer.getvalue()
                    
                    self.stream_sock.sendall(len(img_bytes).to_bytes(4, byteorder='big') + img_bytes)
                    time.sleep(0.04)
                except Exception:
                    break

    def process_input_loop(self):
        screen_width, screen_height = pyautogui.size()
        while True:
            try:
                data = self.input_sock.recv(1024).decode().strip()
                if not data: break
                
                for command in data.split("\n"):
                    if not command: continue
                    parts = command.split(":")
                    action = parts[0]
                    click_x = int(float(parts[1]) * screen_width)
                    click_y = int(float(parts[2]) * screen_height)

                    if action == "MOVE":
                        pyautogui.moveTo(click_x, click_y)
                    elif action == "CLICK":
                        pyautogui.click(click_x, click_y)
            except Exception:
                break

if __name__ == "__main__":
    root = tk.Tk()
    app = GlobalHostApp(root)
    root.mainloop()
