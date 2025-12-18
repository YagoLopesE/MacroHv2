import customtkinter as ctk
import tkinter as tk
import threading
import time
import keyboard
import mss
import numpy as np
import cv2
from pynput.mouse import Controller, Button
import sys

# ================= CONFIGURAÇÕES OPENCV =================
MIN_RADIUS = 18
MAX_RADIUS = 40
CLICK_COOLDOWN = 0.12
SCAN_DELAY = 0.005
# ========================================================

mouse = Controller()
macro_running = False
overlay_visible = False
last_click_time = 0

# ================= APP =================
ctk.set_appearance_mode("dark")
app = ctk.CTk()
app.title("Macro QTE - OpenCV")
app.geometry("600x420")
app.resizable(False, False)

# ================= TABS =================
tabs = ctk.CTkTabview(app, width=560, height=360)
tabs.pack(pady=15)

tab_control = tabs.add("Controle")
tab_log = tabs.add("Log")

# ================= LOG =================
log_box = ctk.CTkTextbox(tab_log, width=520, height=300)
log_box.pack(pady=10)
log_box.configure(state="disabled")

def log(msg):
    log_box.configure(state="normal")
    log_box.insert("end", msg + "\n")
    log_box.see("end")
    log_box.configure(state="disabled")
    print(msg)

# ================= CONTROLE TAB =================
info = ctk.CTkLabel(
    tab_control,
    text=(
        "F1 → Liga / Desliga Macro\n"
        "F2 → Mostrar / Ajustar Overlay\n"
        "F3 → Sair do App\n\n"
        "Dica:\n"
        "• Overlay pequeno = mais rápido\n"
        "• Ajuste só na área do QTE"
    ),
    justify="left"
)
info.pack(pady=15)

btn_frame = ctk.CTkFrame(tab_control)
btn_frame.pack(pady=10)

ctk.CTkButton(btn_frame, text="Toggle Macro (F1)", width=160,
              command=lambda: toggle_macro()).grid(row=0, column=0, padx=8, pady=5)

ctk.CTkButton(btn_frame, text="Overlay (F2)", width=160,
              command=lambda: toggle_overlay()).grid(row=0, column=1, padx=8, pady=5)

ctk.CTkButton(btn_frame, text="Sair (F3)", width=160,
              command=lambda: exit_app()).grid(row=0, column=2, padx=8, pady=5)

# ================= OVERLAY =================
overlay = tk.Toplevel()
overlay.overrideredirect(True)
overlay.attributes("-alpha", 0.22)
overlay.attributes("-topmost", True)
overlay.configure(bg="#6f5cff")
overlay.withdraw()

screen_w = overlay.winfo_screenwidth()
screen_h = overlay.winfo_screenheight()
overlay.geometry(f"{screen_w-300}x{screen_h-300}+150+150")

resize_margin = 14
resizing = {"right": False, "bottom": False}

def start_action(event):
    w = overlay.winfo_width()
    h = overlay.winfo_height()
    resizing["right"] = event.x > w - resize_margin
    resizing["bottom"] = event.y > h - resize_margin
    overlay._drag_x = event.x
    overlay._drag_y = event.y

def do_action(event):
    if resizing["right"] or resizing["bottom"]:
        w = overlay.winfo_width()
        h = overlay.winfo_height()
        if resizing["right"]:
            w = max(80, event.x_root - overlay.winfo_x())
        if resizing["bottom"]:
            h = max(80, event.y_root - overlay.winfo_y())
        overlay.geometry(f"{w}x{h}")
    else:
        x = overlay.winfo_x() + (event.x - overlay._drag_x)
        y = overlay.winfo_y() + (event.y - overlay._drag_y)
        overlay.geometry(f"+{x}+{y}")

def stop_action(event):
    resizing["right"] = False
    resizing["bottom"] = False

overlay.bind("<ButtonPress-1>", start_action)
overlay.bind("<B1-Motion>", do_action)
overlay.bind("<ButtonRelease-1>", stop_action)

# ================= OPENCV LOOP =================
def macro_loop():
    global macro_running, last_click_time
    log("[MACRO] Loop iniciado")

    with mss.mss() as sct:
        while macro_running:
            x = overlay.winfo_rootx()
            y = overlay.winfo_rooty()
            w = overlay.winfo_width()
            h = overlay.winfo_height()

            if w < 50 or h < 50:
                time.sleep(0.05)
                continue

            frame = np.array(sct.grab({
                "top": y, "left": x, "width": w, "height": h
            }))

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.GaussianBlur(gray, (9, 9), 1.5)

            circles = cv2.HoughCircles(
                gray,
                cv2.HOUGH_GRADIENT,
                dp=1.2,
                minDist=60,
                param1=100,
                param2=30,
                minRadius=MIN_RADIUS,
                maxRadius=MAX_RADIUS
            )

            now = time.time()

            if circles is not None:
                circles = np.uint16(np.around(circles))
                cx, cy, r = circles[0][0]

                if now - last_click_time >= CLICK_COOLDOWN:
                    mouse.position = (x + cx, y + cy)
                    mouse.click(Button.left, 1)
                    last_click_time = now
                    log(f"[CLICK] Círculo detectado (r={r})")

            time.sleep(SCAN_DELAY)

    log("[MACRO] Loop finalizado")

# ================= CONTROLES =================
def toggle_macro():
    global macro_running
    if macro_running:
        macro_running = False
        log("[MACRO] Pausado (F1)")
    else:
        macro_running = True
        threading.Thread(target=macro_loop, daemon=True).start()
        log("[MACRO] Ativado (F1)")

def toggle_overlay():
    global overlay_visible
    overlay_visible = not overlay_visible
    if overlay_visible:
        overlay.deiconify()
        overlay.attributes("-topmost", True)
        log("[OVERLAY] Visível")
    else:
        overlay.withdraw()
        log("[OVERLAY] Oculto")

def exit_app():
    global macro_running
    macro_running = False
    log("[APP] Encerrando...")
    app.after(200, app.destroy)
    sys.exit(0)

# ================= HOTKEYS =================
keyboard.add_hotkey("f1", toggle_macro)
keyboard.add_hotkey("f2", toggle_overlay)
keyboard.add_hotkey("f3", exit_app)

# ================= START =================
log("=== MACRO QTE (OpenCV) INICIADO ===")
log("Use a aba Controle para comandos")
log("Use a aba Log para debug")

app.mainloop()
