import serial
import time
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import numpy as np
import os
import queue

class MonitoringGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("@Mostafa Monitoring App")
        self.root.geometry("1300x700")
        self.root.configure(bg='#f0f0f0')
        self.root.minsize(1000, 600)
        
        # رنگ‌ها
        self.colors = {
            'primary': '#4F46E5',
            'success': '#10B981',
            'danger': '#EF4444',
            'warning': '#F59E0B',
            'info': '#3B82F6',
            'dark': '#1F2937',
            'white': '#FFFFFF',
            'gray': '#6B7280',
            'border': '#E5E7EB',
            'purple': '#8B5CF6'
        }
        
        # متغیرها
        self.ser = None
        self.running = False
        self.paused = False
        self.voltages = []
        self.times = []
        self.sample_times = []
        self.start_time = None
        self.data_lock = threading.Lock()
        self.data_queue = queue.Queue()
        self.auto_range = True
        self.sample_based_time = False  # حالت نمایش بر اساس شماره نمونه
        
        # تنظیمات
        self.port_var = tk.StringVar(value="COM5")
        self.baud_var = tk.IntVar(value=115200)
        
        # آمار
        self.stats_labels = {}
        
        self.setup_ui()
        self.update_plot()
        self.process_queue()
        self.update_stats()
        self.refresh_ports()
    
    def setup_ui(self):
        """رابط کاربری جمع‌وجور و منظم"""
        
        # هدر
        header = tk.Frame(self.root, bg=self.colors['primary'], height=60)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(header, text="@Mostafa Monitoring App", 
                font=('Segoe UI', 14, 'bold'), bg=self.colors['primary'], fg='white').pack(side=tk.LEFT, padx=20)
        
        tk.Label(header, text="Real-time ADC Monitoring", 
                font=('Segoe UI', 9), bg=self.colors['primary'], fg='#C7D2FE').pack(side=tk.LEFT)
        
        # نوار ابزار (کنترل‌ها)
        toolbar = tk.Frame(self.root, bg=self.colors['white'], height=50, relief=tk.RAISED, bd=1)
        toolbar.pack(fill=tk.X, padx=10, pady=5)
        toolbar.pack_propagate(False)
        
        # بخش اتصال
        conn_frame = tk.Frame(toolbar, bg=self.colors['white'])
        conn_frame.pack(side=tk.LEFT, padx=10)
        
        tk.Label(conn_frame, text="Port:", font=('Segoe UI', 9), bg=self.colors['white'], fg=self.colors['gray']).pack(side=tk.LEFT)
        self.port_combo = ttk.Combobox(conn_frame, textvariable=self.port_var, width=8)
        self.port_combo.pack(side=tk.LEFT, padx=5)
        
        tk.Label(conn_frame, text="Baud:", font=('Segoe UI', 9), bg=self.colors['white'], fg=self.colors['gray']).pack(side=tk.LEFT, padx=(10,0))
        self.baud_combo = ttk.Combobox(conn_frame, textvariable=self.baud_var, width=8,
                                       values=[9600, 19200, 38400, 57600, 115200])
        self.baud_combo.pack(side=tk.LEFT, padx=5)
        
        self.connect_btn = self.make_btn(conn_frame, "Connect", self.toggle_connection, self.colors['success'])
        self.connect_btn.pack(side=tk.LEFT, padx=10)
        
        self.refresh_btn = self.make_btn(conn_frame, "Refresh", self.refresh_ports, self.colors['info'])
        self.refresh_btn.pack(side=tk.LEFT, padx=2)
        
        # جداکننده
        tk.Frame(toolbar, width=1, bg=self.colors['border']).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # بخش کنترل
        ctrl_frame = tk.Frame(toolbar, bg=self.colors['white'])
        ctrl_frame.pack(side=tk.LEFT, padx=10)
        
        self.pause_btn = self.make_btn(ctrl_frame, "Pause", self.toggle_pause, self.colors['warning'], state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=2)
        
        self.clear_btn = self.make_btn(ctrl_frame, "Clear", self.clear_data, self.colors['danger'], state=tk.DISABLED)
        self.clear_btn.pack(side=tk.LEFT, padx=2)
        
        # جداکننده
        tk.Frame(toolbar, width=1, bg=self.colors['border']).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # بخش زوم
        zoom_frame = tk.Frame(toolbar, bg=self.colors['white'])
        zoom_frame.pack(side=tk.LEFT, padx=10)
        
        self.auto_btn = self.make_btn(zoom_frame, "Auto Range", self.toggle_auto, self.colors['success'])
        self.auto_btn.pack(side=tk.LEFT, padx=2)
        
        self.make_btn(zoom_frame, "Fit Data", self.fit_to_data, self.colors['info']).pack(side=tk.LEFT, padx=2)
        self.make_btn(zoom_frame, "Reset View", self.reset_view, self.colors['warning']).pack(side=tk.LEFT, padx=2)
        
        # جداکننده
        tk.Frame(toolbar, width=1, bg=self.colors['border']).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # بخش زمان‌بندی (نمونه محور)
        time_frame = tk.Frame(toolbar, bg=self.colors['white'])
        time_frame.pack(side=tk.LEFT, padx=10)
        
        self.sample_btn = self.make_btn(time_frame, "Sample Mode", self.toggle_sample_mode, self.colors['purple'])
        self.sample_btn.pack(side=tk.LEFT, padx=2)
        
        # جداکننده
        tk.Frame(toolbar, width=1, bg=self.colors['border']).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        # بخش ذخیره
        save_frame = tk.Frame(toolbar, bg=self.colors['white'])
        save_frame.pack(side=tk.LEFT, padx=10)
        
        self.make_btn(save_frame, "Save CSV", self.save_csv, self.colors['primary']).pack(side=tk.LEFT, padx=2)
        self.make_btn(save_frame, "Save PNG", self.save_plot, self.colors['primary']).pack(side=tk.LEFT, padx=2)
        
        # فریم اصلی (نمودار + آمار)
        main_frame = tk.Frame(self.root, bg='#f0f0f0')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # ========== آمار (سمت راست) ==========
        stats_panel = tk.Frame(main_frame, bg=self.colors['white'], width=230, relief=tk.RAISED, bd=1)
        stats_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(10,0))
        stats_panel.pack_propagate(False)
        
        # عنوان آمار
        tk.Label(stats_panel, text="Statistics", font=('Segoe UI', 11, 'bold'),
                bg=self.colors['info'], fg='white', height=2).pack(fill=tk.X)
        
        # آیتم‌های آمار
        stats_frame = tk.Frame(stats_panel, bg=self.colors['white'])
        stats_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        stats_items = [
            ("Current Voltage:", "current"),
            ("Average (100 samples):", "avg"),
            ("Maximum:", "max"),
            ("Minimum:", "min"),
            ("Total Samples:", "samples"),
            ("Duration (seconds):", "duration"),
            ("Real Sample Rate:", "fps")
        ]
        
        for label, key in stats_items:
            frame = tk.Frame(stats_frame, bg=self.colors['white'])
            frame.pack(fill=tk.X, pady=6)
            tk.Label(frame, text=label, font=('Segoe UI', 9), 
                    bg=self.colors['white'], fg=self.colors['gray']).pack(side=tk.LEFT)
            self.stats_labels[key] = tk.Label(frame, text="---", 
                                              font=('Segoe UI', 10, 'bold'),
                                              bg=self.colors['white'], fg=self.colors['primary'])
            self.stats_labels[key].pack(side=tk.RIGHT)
        
        # ========== نمودار (سمت چپ) ==========
        plot_container = tk.Frame(main_frame, bg=self.colors['white'], relief=tk.RAISED, bd=1)
        plot_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # عنوان نمودار
        self.plot_title = tk.Label(plot_container, text="Voltage Graph (Time Domain)", 
                                   font=('Segoe UI', 11, 'bold'),
                                   bg=self.colors['info'], fg='white', height=2)
        self.plot_title.pack(fill=tk.X)
        
        # نمودار
        self.fig = Figure(figsize=(8, 4.5), dpi=100, facecolor='white')
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor('#FAFAFA')
        self.ax.set_xlabel('Time (seconds)', fontsize=9)
        self.ax.set_ylabel('Voltage (Volts)', fontsize=9)
        self.ax.set_title('Real-time Voltage Monitoring', fontsize=10, fontweight='bold')
        self.ax.grid(True, alpha=0.3, linestyle='--')
        self.ax.axhline(y=3.3, color='red', linestyle='--', alpha=0.7, linewidth=1.5, label='3.3V Max Safe')
        self.line, = self.ax.plot([], [], '#3B82F6', linewidth=2, label='Voltage')
        
        self.voltage_txt = self.ax.text(0.02, 0.95, '', transform=self.ax.transAxes,
                                        fontsize=11, fontweight='bold',
                                        bbox=dict(boxstyle='round', facecolor='#4F46E5', alpha=0.8),
                                        color='white')
        
        self.ax.legend(loc='upper right', fontsize=8)
        self.ax.set_xlim(0, 60)
        self.ax.set_ylim(0, 3.5)
        
        # قرار دادن نمودار
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_container)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # تولبار کامل - زیر نمودار
        toolbar_frame = tk.Frame(plot_container, bg='#f0f0f0', height=35)
        toolbar_frame.pack(fill=tk.X, side=tk.BOTTOM)
        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        self.toolbar.update()
        
        # استایل تولبار
        for child in self.toolbar.winfo_children():
            if isinstance(child, tk.Button):
                child.config(bg='white', relief=tk.FLAT, padx=6, pady=2)
        
        # نوار وضعیت
        status = tk.Frame(self.root, bg=self.colors['dark'], height=28)
        status.pack(side=tk.BOTTOM, fill=tk.X)
        status.pack_propagate(False)
        
        self.status_var = tk.StringVar(value="Ready - Not Connected")
        tk.Label(status, textvariable=self.status_var, bg=self.colors['dark'], 
                fg='#9CA3AF', font=('Segoe UI', 8)).pack(side=tk.LEFT, padx=15)
        
        # LED وضعیت
        self.led = tk.Canvas(status, width=8, height=8, bg=self.colors['dark'], highlightthickness=0)
        self.led.pack(side=tk.LEFT, padx=5)
        self.led.create_oval(1, 1, 7, 7, fill='#EF4444', outline='')
        
        shortcuts = "Shortcuts: Space(Pause) | C(Clear) | S(CSV) | P(PNG) | A(Auto) | M(Sample Mode)"
        tk.Label(status, text=shortcuts, bg=self.colors['dark'], fg='#6B7280',
                font=('Segoe UI', 7)).pack(side=tk.RIGHT, padx=15)
        
        # کلیدهای میانبر
        self.root.bind('<space>', lambda e: self.toggle_pause())
        self.root.bind('c', lambda e: self.clear_data())
        self.root.bind('s', lambda e: self.save_csv())
        self.root.bind('p', lambda e: self.save_plot())
        self.root.bind('a', lambda e: self.toggle_auto())
        self.root.bind('m', lambda e: self.toggle_sample_mode())
    
    def make_btn(self, parent, text, cmd, color, state=tk.NORMAL, width=None):
        """ساخت دکمه با متن سفید"""
        btn = tk.Button(parent, text=text, command=cmd, state=state,
                       bg=color, fg='white', font=('Segoe UI', 9, 'bold'),
                       relief=tk.FLAT, padx=10, pady=4, cursor='hand2')
        if width:
            btn.config(width=width)
        
        # افکت hover
        def on_enter(e):
            btn.config(bg=self.darken_color(color))
        def on_leave(e):
            btn.config(bg=color)
        
        btn.bind('<Enter>', on_enter)
        btn.bind('<Leave>', on_leave)
        return btn
    
    def darken_color(self, color):
        colors_map = {
            '#10B981': '#059669',
            '#EF4444': '#DC2626',
            '#F59E0B': '#D97706',
            '#3B82F6': '#2563EB',
            '#4F46E5': '#4338CA',
            '#8B5CF6': '#7C3AED'
        }
        return colors_map.get(color, color)
    
    def toggle_sample_mode(self):
        """تغییر بین حالت زمان واقعی و نمونه محور"""
        self.sample_based_time = not self.sample_based_time
        
        if self.sample_based_time:
            self.sample_btn.config(text="Time Mode", bg=self.colors['info'])
            self.plot_title.config(text="Voltage Graph (Sample Number Domain)")
            self.ax.set_xlabel('Sample Number (Index)', fontsize=9)
            self.status_var.set("Sample Mode: X-axis shows sample numbers instead of time")
        else:
            self.sample_btn.config(text="Sample Mode", bg=self.colors['purple'])
            self.plot_title.config(text="Voltage Graph (Time Domain)")
            self.ax.set_xlabel('Time (seconds)', fontsize=9)
            self.status_var.set("Time Mode: X-axis shows real time in seconds")
        
        # بازنشانی نمودار
        self.reset_view()
        self.update_plot()
    
    def get_x_data(self):
        """دریافت داده محور X بر اساس حالت انتخاب شده"""
        if self.sample_based_time:
            # بازگشت شماره نمونه (اندیس)
            return list(range(len(self.voltages)))
        else:
            # بازگشت زمان واقعی
            return self.times.copy()
    
    def toggle_auto(self):
        self.auto_range = not self.auto_range
        if self.auto_range:
            self.auto_btn.config(text="Auto Range", bg=self.colors['success'])
            self.status_var.set("Auto range enabled - Axes adjust automatically")
        else:
            self.auto_btn.config(text="Manual Mode", bg=self.colors['warning'])
            self.status_var.set("Manual mode - Use toolbar buttons to zoom/pan")
    
    def fit_to_data(self):
        if len(self.voltages) > 0:
            with self.data_lock:
                v = self.voltages.copy()
                x_data = self.get_x_data()
            
            if x_data:
                self.auto_range = False
                self.auto_btn.config(text="Manual Mode", bg=self.colors['warning'])
                
                x_min = 0
                x_max = max(60, x_data[-1] + 5) if not self.sample_based_time else max(100, x_data[-1] + 10)
                y_min = max(0, min(v) - 0.1)
                y_max = min(3.5, max(v) + 0.1)
                
                self.ax.set_xlim(x_min, x_max)
                self.ax.set_ylim(y_min, y_max)
                self.canvas.draw_idle()
                
                unit = "samples" if self.sample_based_time else "seconds"
                self.status_var.set(f"View fitted to data range (0 to {x_max:.1f} {unit})")
    
    def reset_view(self):
        self.auto_range = True
        self.auto_btn.config(text="Auto Range", bg=self.colors['success'])
        
        if self.sample_based_time:
            self.ax.set_xlim(0, 100)
        else:
            self.ax.set_xlim(0, 60)
        self.ax.set_ylim(0, 3.5)
        self.canvas.draw_idle()
        self.status_var.set("View reset to default")
    
    def refresh_ports(self):
        try:
            import serial.tools.list_ports
            ports = [p.device for p in serial.tools.list_ports.comports()]
            self.port_combo['values'] = ports
            if ports and self.port_var.get() not in ports:
                self.port_var.set(ports[0])
            self.status_var.set(f"Found {len(ports)} COM port(s)")
        except:
            self.status_var.set("Error refreshing ports")
    
    def toggle_connection(self):
        self.connect_btn.config(state=tk.DISABLED)
        threading.Thread(target=self._toggle_thread, daemon=True).start()
    
    def _toggle_thread(self):
        try:
            if self.ser and self.ser.is_open:
                self.stop_acq()
            else:
                self.start_acq()
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.root.after(0, lambda: self.connect_btn.config(state=tk.NORMAL))
    
    def start_acq(self):
        try:
            port, baud = self.port_var.get(), self.baud_var.get()
            test = serial.Serial(port, baud, timeout=0.5)
            test.close()
            self.ser = serial.Serial(port, baud, timeout=0.1)
            self.running, self.paused = True, False
            
            with self.data_lock:
                self.voltages, self.times, self.sample_times = [], [], []
            
            while not self.data_queue.empty():
                try: self.data_queue.get_nowait()
                except: break
            
            self.start_time = time.time()
            self.root.after(0, self._ui_on_connect)
            self.read_thread = threading.Thread(target=self.read_serial, daemon=True)
            self.read_thread.start()
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Cannot connect: {e}"))
            self.running = False
    
    def _ui_on_connect(self):
        self.pause_btn.config(state=tk.NORMAL, text="Pause", bg=self.colors['warning'])
        self.clear_btn.config(state=tk.NORMAL)
        self.connect_btn.config(text="Disconnect", bg=self.colors['danger'])
        self.status_var.set(f"Connected to {self.port_var.get()}")
        self.line.set_data([], [])
        self.voltage_txt.set_text('')
        self.canvas.draw()
    
    def read_serial(self):
        while self.running:
            try:
                if self.ser and self.ser.is_open and not self.paused and self.ser.in_waiting:
                    line = self.ser.readline().decode('utf-8').strip()
                    if line:
                        try:
                            v = float(line)
                            t = time.time() - self.start_time
                            self.data_queue.put((v, t))
                            with self.data_lock:
                                self.sample_times.append(time.time())
                                if len(self.sample_times) > 500:
                                    self.sample_times = self.sample_times[-200:]
                        except: pass
                time.sleep(0.002)
            except: break
    
    def process_queue(self):
        try:
            while True:
                v, t = self.data_queue.get_nowait()
                with self.data_lock:
                    self.voltages.append(v)
                    self.times.append(t)
        except queue.Empty: pass
        finally: self.root.after(50, self.process_queue)
    
    def update_plot(self):
        try:
            if len(self.voltages) > 0:
                with self.data_lock:
                    v = self.voltages.copy()
                    x_data = self.get_x_data()
                
                if x_data and len(x_data) == len(v):
                    self.line.set_data(x_data, v)
                    
                    if self.auto_range and self.running and not self.paused:
                        if len(x_data) > 0:
                            current_x = x_data[-1]
                            xl = self.ax.get_xlim()
                            if current_x > xl[1] - (5 if not self.sample_based_time else 20):
                                new_max = current_x + (10 if not self.sample_based_time else 50)
                                self.ax.set_xlim(xl[0], new_max)
                            
                            current_v = v[-1]
                            yl = self.ax.get_ylim()
                            if current_v > yl[1] - 0.1:
                                self.ax.set_ylim(yl[0], min(3.5, current_v + 0.2))
                            elif current_v < yl[0] + 0.1 and yl[0] > 0:
                                self.ax.set_ylim(max(0, current_v - 0.2), yl[1])
                    
                    self.voltage_txt.set_text(f'{v[-1]:.3f} V')
                    
                    if v[-1] > 3.2:
                        self.voltage_txt.set_color('#EF4444')
                    elif v[-1] > 3.0:
                        self.voltage_txt.set_color('#F59E0B')
                    else:
                        self.voltage_txt.set_color('white')
                    
                    self.canvas.draw_idle()
        except Exception as e:
            pass
        self.root.after(100, self.update_plot)
    
    def update_stats(self):
        if len(self.voltages) > 0:
            with self.data_lock:
                v, t = self.voltages.copy(), self.times.copy()
            if v:
                current_v = v[-1]
                self.stats_labels['current'].config(text=f"{current_v:.3f} V")
                self.stats_labels['avg'].config(text=f"{np.mean(v[-100:]):.3f} V")
                self.stats_labels['max'].config(text=f"{max(v):.3f} V")
                self.stats_labels['min'].config(text=f"{min(v):.3f} V")
                self.stats_labels['samples'].config(text=str(len(v)))
                self.stats_labels['duration'].config(text=f"{t[-1]:.1f}" if t else "0")
                
                if len(self.sample_times) > 10:
                    diffs = np.diff(self.sample_times[-50:])
                    if len(diffs) > 0:
                        rate = 1.0 / np.mean(diffs)
                        self.stats_labels['fps'].config(text=f"{rate:.1f} Hz")
                
                if current_v > 3.2:
                    self.stats_labels['current'].config(fg=self.colors['danger'])
                elif current_v > 3.0:
                    self.stats_labels['current'].config(fg=self.colors['warning'])
                else:
                    self.stats_labels['current'].config(fg=self.colors['success'])
                
                if self.running and not self.paused:
                    color = '#10B981'
                elif self.paused:
                    color = '#F59E0B'
                else:
                    color = '#EF4444'
                self.led.delete("all")
                self.led.create_oval(1, 1, 7, 7, fill=color, outline='')
        self.root.after(500, self.update_stats)
    
    def toggle_pause(self):
        if not self.running: return
        self.paused = not self.paused
        if self.paused:
            self.pause_btn.config(text="Resume", bg=self.colors['success'])
            self.status_var.set("Paused - Click Resume to continue")
        else:
            self.pause_btn.config(text="Pause", bg=self.colors['warning'])
            self.status_var.set("Monitoring...")
    
    def clear_data(self):
        if messagebox.askyesno("Clear Data", "Clear all collected data?"):
            with self.data_lock:
                self.voltages, self.times, self.sample_times = [], [], []
                self.start_time = time.time()
            while not self.data_queue.empty():
                try: self.data_queue.get_nowait()
                except: break
            self.line.set_data([], [])
            self.voltage_txt.set_text('')
            for k in self.stats_labels:
                self.stats_labels[k].config(text="---")
            self.canvas.draw()
            self.ax.set_xlim(0, 60 if not self.sample_based_time else 100)
            self.ax.set_ylim(0, 3.5)
            self.status_var.set("Data cleared - Starting fresh")
    
    def save_csv(self):
        with self.data_lock:
            if not self.voltages:
                messagebox.showwarning("No Data", "No data to save!")
                return
            filename = filedialog.asksaveasfilename(defaultextension=".csv",
                                                   filetypes=[("CSV files", "*.csv")],
                                                   initialfile=f"voltage_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
            if filename:
                with open(filename, 'w') as f:
                    f.write("Sample_Index,Time(s),Voltage(V)\n")
                    for i, (t, v) in enumerate(zip(self.times, self.voltages)):
                        f.write(f"{i},{t:.4f},{v:.4f}\n")
                self.status_var.set(f"Saved {len(self.voltages)} samples to CSV")
                messagebox.showinfo("Success", f"Saved {len(self.voltages)} samples")
    
    def save_plot(self):
        filename = filedialog.asksaveasfilename(defaultextension=".png",
                                               filetypes=[("PNG images", "*.png")],
                                               initialfile=f"voltage_plot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
        if filename:
            self.fig.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
            self.status_var.set("Plot saved as PNG")
            messagebox.showinfo("Success", f"Plot saved")
    
    def stop_acq(self):
        self.running = False
        if self.ser and self.ser.is_open:
            try: self.ser.close()
            except: pass
            self.ser = None
        self.pause_btn.config(state=tk.DISABLED, text="Pause")
        self.clear_btn.config(state=tk.DISABLED)
        self.connect_btn.config(text="Connect", bg=self.colors['success'])
        self.status_var.set("Disconnected")

def main():
    root = tk.Tk()
    app = MonitoringGUI(root)
    def on_closing():
        if messagebox.askokcancel("Quit", "Quit?"):
            app.running = False
            if app.ser and app.ser.is_open:
                try: app.ser.close()
                except: pass
            root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()