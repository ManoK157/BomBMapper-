import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pygame
import keyboard
import json
import sys
import os
import win32api
import win32con
from pynput.mouse import Controller, Button

mouse = Controller()

DEADZONE_CAM = 0.15
SENSIBILIDADE_CAM = 8
LIMIAR_ANALOGICO = 0.5

PASTA_PRESETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Presets")
if not os.path.exists(PASTA_PRESETS):
    os.makedirs(PASTA_PRESETS)

class MapperGenericControl:
    def __init__(self, root):
        self.root = root
        self.root.title("Mapper for Generic Control")
        self.root.geometry("600x740")
        self.root.resizable(False, False)
        
        self.mapeamentos = {} 
        self.eixos_camera = {"x": None, "y": None}
        
        self.joystick = None
        self.modo_escuta = False
        self.entradas_ativas = set()
        
        self.inicializar_controle()
        self.criar_interface()
        self.loop_eventos()

    def inicializar_controle(self):
        pygame.init()
        pygame.joystick.init()
        
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            self.status_controle = f"Connected: {self.joystick.get_name()}"
        else:
            self.status_controle = "No controller detected!"

    def criar_interface(self):
        frame_cabecalho = tk.Frame(self.root)
        frame_cabecalho.pack(fill="x", pady=(10, 5))

        lbl_titulo = tk.Label(
            frame_cabecalho, 
            text="Mapper for Generic Control", 
            font=("Helvetica", 16, "bold"),
            fg="#1c1c1c"
        )
        lbl_titulo.pack()

        lbl_credito = tk.Label(
            frame_cabecalho, 
            text="Totally made by manok", 
            font=("Helvetica", 10, "italic"),
            fg="#555555"
        )
        lbl_credito.pack()

        frame_topo = tk.Frame(self.root)
        frame_topo.pack(fill="x", pady=5, padx=15)
        
        self.lbl_status = tk.Label(frame_topo, text=self.status_controle, font=("Arial", 9, "bold"))
        self.lbl_status.pack(side="left")
        
        ttk.Button(frame_topo, text="Refresh Controller", command=self.atualizar_controle).pack(side="right")

        frame_camera = ttk.LabelFrame(self.root, text=" 1. Map 3D Camera (Right Stick) ")
        frame_camera.pack(fill="x", pady=5, padx=15, ipady=3)

        frame_btns_cam = tk.Frame(frame_camera)
        frame_btns_cam.pack(pady=3)

        ttk.Button(frame_btns_cam, text="Camera (Left/Right)", command=lambda: self.iniciar_escuta_camera("x")).grid(row=0, column=0, padx=5)
        ttk.Button(frame_btns_cam, text="Camera (Up/Down)", command=lambda: self.iniciar_escuta_camera("y")).grid(row=0, column=1, padx=5)

        frame_captura = ttk.LabelFrame(self.root, text=" 2. Map Keys, Clicks or Mouse Scroll ")
        frame_captura.pack(fill="x", pady=5, padx=15, ipady=3)

        frame_inputs = tk.Frame(frame_captura)
        frame_inputs.pack(pady=3)

        tk.Label(frame_inputs, text="Key:").grid(row=0, column=0, padx=2)
        self.entrada_tecla = ttk.Entry(frame_inputs, width=10, justify="center")
        self.entrada_tecla.grid(row=0, column=1, padx=3)

        ttk.Button(frame_inputs, text="Left Click", command=lambda: self.definir_acao_rapida("left_click")).grid(row=0, column=2, padx=2)
        ttk.Button(frame_inputs, text="Right Click", command=lambda: self.definir_acao_rapida("right_click")).grid(row=0, column=3, padx=2)
        ttk.Button(frame_inputs, text="Scroll UP ⬆", command=lambda: self.definir_acao_rapida("scroll_up")).grid(row=0, column=4, padx=2)
        ttk.Button(frame_inputs, text="Scroll DOWN ⬇", command=lambda: self.definir_acao_rapida("scroll_down")).grid(row=0, column=5, padx=2)

        self.btn_capturar = ttk.Button(frame_captura, text="Click Here and Press Button or Move Stick", command=self.iniciar_escuta_geral)
        self.btn_capturar.pack(pady=5)

        self.lbl_instrucao = tk.Label(frame_captura, text="", fg="blue")
        self.lbl_instrucao.pack()

        frame_lista = ttk.LabelFrame(self.root, text=" Active Mappings ")
        frame_lista.pack(fill="both", expand=True, pady=5, padx=15)

        self.lista_mapeamentos = tk.Listbox(frame_lista, font=("Arial", 9))
        self.lista_mapeamentos.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        ttk.Button(frame_lista, text="Remove\nSelected", command=self.remover_mapeamento).pack(side="right", padx=5, pady=5)

        frame_perfis = tk.Frame(self.root)
        frame_perfis.pack(fill="x", pady=10, padx=15)

        ttk.Button(frame_perfis, text="💾 Save Configuration", command=self.salvar_configuracao).pack(side="left", expand=True, fill="x", padx=5)
        ttk.Button(frame_perfis, text="📂 Load Configuration", command=self.carregar_configuracao).pack(side="right", expand=True, fill="x", padx=5)

    def definir_acao_rapida(self, acao):
        self.entrada_tecla.delete(0, tk.END)
        self.entrada_tecla.insert(0, acao)

    def atualizar_controle(self):
        pygame.joystick.quit()
        pygame.joystick.init()
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            self.lbl_status.config(text=f"Connected: {self.joystick.get_name()}", fg="green")
        else:
            self.joystick = None
            self.lbl_status.config(text="No controller detected!", fg="red")

    def iniciar_escuta_camera(self, eixo_destino):
        if not self.joystick:
            messagebox.showerror("Error", "Connect a controller first!")
            return
        self.modo_escuta = f"camera_{eixo_destino}"
        self.lbl_instrucao.config(
            text=f"Move CAMERA stick {'Left/Right' if eixo_destino == 'x' else 'Up/Down'}...", 
            fg="red", font=("Arial", 9, "bold")
        )

    def iniciar_escuta_geral(self):
        acao = self.entrada_tecla.get().strip().lower()
        if not acao:
            messagebox.showwarning("Warning", "Type a key or select a mouse action first!")
            return
            
        if not self.joystick:
            messagebox.showerror("Error", "Connect a controller first!")
            return

        self.modo_escuta = "geral"
        self.lbl_instrucao.config(text=f"Press a button OR move a stick to map '{acao}'...", fg="red", font=("Arial", 9, "bold"))

    def finalizar_escuta_geral(self, chave_entrada, descricao_entrada):
        acao = self.entrada_tecla.get().strip().lower()
        self.mapeamentos[chave_entrada] = [acao, descricao_entrada]
        self.atualizar_lista_visual()
        
        self.modo_escuta = False
        self.entrada_tecla.delete(0, tk.END)
        self.lbl_instrucao.config(text="Mapping saved successfully!", fg="green", font=("Arial", 9, "normal"))

    def finalizar_escuta_camera(self, num_eixo, eixo_destino):
        self.eixos_camera[eixo_destino] = num_eixo
        self.atualizar_lista_visual()
        self.modo_escuta = False
        self.lbl_instrucao.config(text=f"Camera ({eixo_destino.upper()}) configured on Axis {num_eixo}!", fg="green", font=("Arial", 9, "normal"))

    def remover_mapeamento(self):
        selecao = self.lista_mapeamentos.curselection()
        if selecao:
            index = selecao[0]
            offset_cam = 0
            if self.eixos_camera["x"] is not None: offset_cam += 1
            if self.eixos_camera["y"] is not None: offset_cam += 1

            if index < offset_cam:
                if index == 0 and self.eixos_camera["x"] is not None:
                    self.eixos_camera["x"] = None
                else:
                    self.eixos_camera["y"] = None
            else:
                idx_chave = index - offset_cam
                chaves = list(self.mapeamentos.keys())
                if idx_chave < len(chaves):
                    del self.mapeamentos[chaves[idx_chave]]
                    
            self.atualizar_lista_visual()

    def atualizar_lista_visual(self):
        self.lista_mapeamentos.delete(0, tk.END)
        
        if self.eixos_camera["x"] is not None:
            self.lista_mapeamentos.insert(tk.END, f"Horizontal Camera (Axis {self.eixos_camera['x']}) ==> [ MOUSE X ]")
        if self.eixos_camera["y"] is not None:
            self.lista_mapeamentos.insert(tk.END, f"Vertical Camera (Axis {self.eixos_camera['y']}) ==> [ MOUSE Y ]")

        for chave, (acao, desc) in self.mapeamentos.items():
            if acao == "left_click":
                destino = "[ LEFT MOUSE ]"
            elif acao == "right_click":
                destino = "[ RIGHT MOUSE ]"
            elif acao == "scroll_up":
                destino = "[ SCROLL UP ⬆ ]"
            elif acao == "scroll_down":
                destino = "[ SCROLL DOWN ⬇ ]"
            else:
                destino = f"[ KEY: {acao.upper()} ]"
            self.lista_mapeamentos.insert(tk.END, f"{desc} ==> {destino}")

    def processar_pressao(self, chave):
        if chave in self.mapeamentos and chave not in self.entradas_ativas:
            self.entradas_ativas.add(chave)
            acao = self.mapeamentos[chave][0]
            
            if acao == "left_click":
                mouse.press(Button.left)
            elif acao == "right_click":
                mouse.press(Button.right)
            elif acao == "scroll_up":
                mouse.scroll(0, 1)
            elif acao == "scroll_down":
                mouse.scroll(0, -1)
            else:
                try:
                    keyboard.press(acao)
                except ValueError:
                    pass

    def processar_soltura(self, chave):
        if chave in self.entradas_ativas:
            self.entradas_ativas.remove(chave)
            if chave in self.mapeamentos:
                acao = self.mapeamentos[chave][0]
                
                if acao == "left_click":
                    mouse.release(Button.left)
                elif acao == "right_click":
                    mouse.release(Button.right)
                elif acao in ["scroll_up", "scroll_down"]:
                    pass
                else:
                    try:
                        keyboard.release(acao)
                    except ValueError:
                        pass

    def mover_camera_suave(self):
        if not self.joystick:
            return

        dx, dy = 0, 0

        if self.eixos_camera["x"] is not None:
            val_x = self.joystick.get_axis(self.eixos_camera["x"])
            if abs(val_x) > DEADZONE_CAM:
                dx = val_x * SENSIBILIDADE_CAM

        if self.eixos_camera["y"] is not None:
            val_y = self.joystick.get_axis(self.eixos_camera["y"])
            if abs(val_y) > DEADZONE_CAM:
                dy = val_y * SENSIBILIDADE_CAM

        if dx != 0 or dy != 0:
            win32api.mouse_event(win32con.MOUSEEVENTF_MOVE, int(dx), int(dy), 0, 0)

    def salvar_configuracao(self):
        caminho = filedialog.asksaveasfilename(
            initialdir=PASTA_PRESETS,
            defaultextension=".json", 
            filetypes=[("JSON Presets", "*.json")]
        )
        if caminho:
            dados = {
                "mapeamentos": {str(k): v for k, v in self.mapeamentos.items()},
                "eixos_camera": self.eixos_camera
            }
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(dados, f, indent=4)
            messagebox.showinfo("Success", "Preset saved in Presets folder!")

    def carregar_configuracao(self):
        caminho = filedialog.askopenfilename(
            initialdir=PASTA_PRESETS,
            filetypes=[("JSON Presets", "*.json")]
        )
        if caminho:
            try:
                with open(caminho, "r", encoding="utf-8") as f:
                    dados = json.load(f)
                self.mapeamentos = {eval(k): v for k, v in dados.get("mapeamentos", {}).items()}
                self.eixos_camera = dados.get("eixos_camera", {"x": None, "y": None})
                self.atualizar_lista_visual()
                messagebox.showinfo("Success", "Preset loaded successfully!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load:\n{e}")

    def loop_eventos(self):
        if self.joystick:
            if not self.modo_escuta:
                self.mover_camera_suave()

            for event in pygame.event.get():
                if event.type == pygame.JOYAXISMOTION:
                    if self.modo_escuta in ["camera_x", "camera_y"] and abs(event.value) > 0.6:
                        eixo_alvo = self.modo_escuta.split("_")[1]
                        self.finalizar_escuta_camera(event.axis, eixo_alvo)

                    elif self.modo_escuta == "geral" and abs(event.value) > LIMIAR_ANALOGICO:
                        direcao = 1 if event.value > 0 else -1
                        chave = ("axis", event.axis, direcao)
                        sinal = "+" if direcao > 0 else "-"
                        self.finalizar_escuta_geral(chave, f"Analog Axis {event.axis} ({sinal})")

                    elif not self.modo_escuta:
                        if event.axis not in [self.eixos_camera["x"], self.eixos_camera["y"]]:
                            if abs(event.value) > LIMIAR_ANALOGICO:
                                direcao = 1 if event.value > 0 else -1
                                chave = ("axis", event.axis, direcao)
                                self.processar_pressao(chave)
                            else:
                                self.processar_soltura(("axis", event.axis, 1))
                                self.processar_soltura(("axis", event.axis, -1))

                elif event.type == pygame.JOYBUTTONDOWN:
                    chave = ("btn", event.button)
                    if self.modo_escuta == "geral":
                        self.finalizar_escuta_geral(chave, f"Button {event.button}")
                    elif not self.modo_escuta:
                        self.processar_pressao(chave)

                elif event.type == pygame.JOYBUTTONUP:
                    chave = ("btn", event.button)
                    if not self.modo_escuta:
                        self.processar_soltura(chave)

                elif event.type == pygame.JOYHATMOTION:
                    hx, hy = event.value
                    for val, chave in [(1, ("hat", event.hat, "x", 1)), (-1, ("hat", event.hat, "x", -1))]:
                        if hx == val:
                            if self.modo_escuta == "geral": self.finalizar_escuta_geral(chave, f"D-Pad {event.hat} X:{val}")
                            elif not self.modo_escuta: self.processar_pressao(chave)
                        elif not self.modo_escuta:
                            self.processar_soltura(chave)

                    for val, chave in [(1, ("hat", event.hat, "y", 1)), (-1, ("hat", event.hat, "y", -1))]:
                        if hy == val:
                            if self.modo_escuta == "geral": self.finalizar_escuta_geral(chave, f"D-Pad {event.hat} Y:{val}")
                            elif not self.modo_escuta: self.processar_pressao(chave)
                        elif not self.modo_escuta:
                            self.processar_soltura(chave)

        self.root.after(10, self.loop_eventos)

if __name__ == "__main__":
    root = tk.Tk()
    app = MapperGenericControl(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (pygame.quit(), sys.exit()))
    root.mainloop()