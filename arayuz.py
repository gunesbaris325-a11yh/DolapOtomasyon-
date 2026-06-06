import customtkinter as ctk
import json
import os
import subprocess
from tkinter import filedialog, messagebox

# Set appearance mode and color theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class DolapApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Dolap Otomasyonu")
        self.geometry("900x800")
        self.resizable(False, False)

        self.photo_paths = []

        # Create main frame
        self.main_frame = ctk.CTkScrollableFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Title
        self.lbl_title = ctk.CTkLabel(self.main_frame, text="🛒 Dolap İlan Oluşturucu", font=ctk.CTkFont(size=24, weight="bold"))
        self.lbl_title.grid(row=0, column=0, columnspan=2, pady=(0, 20))

        # ── 1. MEDYA (Fotoğraf & Video) ──
        self.lbl_photos = ctk.CTkLabel(self.main_frame, text="📸 Medya:", font=ctk.CTkFont(weight="bold"))
        self.lbl_photos.grid(row=1, column=0, padx=10, pady=20, sticky="nw")

        media_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        media_frame.grid(row=1, column=1, padx=10, pady=10, sticky="ew")

        # Fotoğraf Seçimi
        photo_row = ctk.CTkFrame(media_frame, fg_color="transparent")
        photo_row.pack(fill="x", pady=5)
        self.btn_select_photos = ctk.CTkButton(photo_row, text="Fotoğrafları Seç", command=self.select_photos, width=150)
        self.btn_select_photos.pack(side="left")
        self.btn_clear_photos = ctk.CTkButton(photo_row, text="Temizle", command=self.clear_photos, width=70, fg_color="#dc3545", hover_color="#c82333")
        self.btn_clear_photos.pack(side="left", padx=5)
        self.lbl_photo_count = ctk.CTkLabel(photo_row, text="0 fotoğraf seçildi", text_color="gray")
        self.lbl_photo_count.pack(side="left", padx=10)

        # Video Seçimi
        video_row = ctk.CTkFrame(media_frame, fg_color="transparent")
        video_row.pack(fill="x", pady=5)
        self.btn_select_video = ctk.CTkButton(video_row, text="Video Seç (İsteğe Bağlı)", command=self.select_video, width=150)
        self.btn_select_video.pack(side="left")
        self.lbl_video_count = ctk.CTkLabel(video_row, text="Video seçilmedi", text_color="gray")
        self.lbl_video_count.pack(side="left", padx=10)
        
        self.video_path = ""

        # ── 2. ÜRÜN BAŞLIĞI ──
        self.create_input_row("Başlık:", 2, "title_entry")

        # ── 3. AÇIKLAMA ──
        self.lbl_desc = ctk.CTkLabel(self.main_frame, text="Açıklama:")
        self.lbl_desc.grid(row=3, column=0, padx=10, pady=10, sticky="nw")
        self.desc_entry = ctk.CTkTextbox(self.main_frame, height=100)
        self.desc_entry.grid(row=3, column=1, padx=10, pady=10, sticky="ew")

        # ── 4. KULLANIM DURUMU ──
        self.create_dropdown_row("Kullanım Durumu:", 4, ["Yeni & Etiketli", "Yeni", "Az Kullanılmış", "Kullanılmış", "Çok Kullanılmış"], "condition_entry")
        self.create_dropdown_row("Defo:", 5, ["Yok", "Var"], "defect_entry")

        # ── 5. DETAYLAR ──
        self.create_input_row("Fiyat (TL):", 6, "price_entry")
        self.create_input_row("Kategori (örn: Ayakkabı):", 7, "category_entry")
        self.create_input_row("Alt Kategori (örn: Spor Ayakkabı):", 8, "subcat_entry")
        self.create_input_row("Alt Alt Kategori (örn: Sneaker):", 9, "subsubcat_entry")
        self.create_dropdown_row("Cinsiyet:", 10, ["Kadın", "Erkek", "Unisex", "Kız Çocuk", "Erkek Çocuk"], "gender_entry")
        self.create_input_row("Marka:", 11, "brand_entry")
        self.create_input_row("Renk:", 12, "color_entry")
        self.create_dropdown_row("Kargo:", 13, ["Küçük", "Orta", "Büyük"], "cargo_entry")
        self.create_input_row("Materyal:", 14, "material_entry", default="Devam")

        # ── 6. NUMARA SEÇİMİ ──
        self.lbl_size = ctk.CTkLabel(self.main_frame, text="Yayınlanacak Numaralar:", font=ctk.CTkFont(weight="bold"))
        self.lbl_size.grid(row=15, column=0, padx=10, pady=10, sticky="nw")
        
        size_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        size_frame.grid(row=15, column=1, padx=10, pady=10, sticky="ew")
        
        self.size_vars = {}
        # 35'ten 45'e kadar yarım numaralar dahil
        possible_sizes = []
        for i in range(35, 46):
            possible_sizes.append(str(i))
            if i != 45:
                possible_sizes.append(f"{i}.5")
                
        row_idx, col_idx = 0, 0
        for sz in possible_sizes:
            var = ctk.BooleanVar(value=False)
            self.size_vars[sz] = var
            cb = ctk.CTkCheckBox(size_frame, text=sz, variable=var, width=60)
            cb.grid(row=row_idx, column=col_idx, padx=5, pady=5, sticky="w")
            col_idx += 1
            if col_idx > 4:  # 5 sütun
                col_idx = 0
                row_idx += 1

        # Run Button
        self.btn_run = ctk.CTkButton(self, text="🚀 Otomasyonu Başlat", height=50, font=ctk.CTkFont(size=18, weight="bold"), fg_color="#28a745", hover_color="#218838", command=self.run_automation)
        self.btn_run.pack(fill="x", padx=20, pady=20)
        
        self.main_frame.grid_columnconfigure(1, weight=1)
        
        # Load existing data if available
        self.load_data()

    def create_input_row(self, label_text, row, attr_name, default=""):
        lbl = ctk.CTkLabel(self.main_frame, text=label_text)
        lbl.grid(row=row, column=0, padx=10, pady=10, sticky="w")
        entry = ctk.CTkEntry(self.main_frame)
        if default:
            entry.insert(0, default)
        entry.grid(row=row, column=1, padx=10, pady=10, sticky="ew")
        setattr(self, attr_name, entry)

    def create_dropdown_row(self, label_text, row, options, attr_name):
        lbl = ctk.CTkLabel(self.main_frame, text=label_text)
        lbl.grid(row=row, column=0, padx=10, pady=10, sticky="w")
        entry = ctk.CTkComboBox(self.main_frame, values=options, width=250)
        entry.grid(row=row, column=1, padx=10, pady=10, sticky="ew")
        setattr(self, attr_name, entry)

    def select_photos(self):
        paths = filedialog.askopenfilenames(title="Fotoğrafları Seçin", filetypes=[("Image files", "*.jpg *.jpeg *.png *.webp")])
        if paths:
            # Üzerine yazmak yerine listeye ekle (böylece tek tek de seçebilirler)
            for p in paths:
                if p not in self.photo_paths:
                    self.photo_paths.append(p)
            self.lbl_photo_count.configure(text=f"{len(self.photo_paths)} fotoğraf seçildi", text_color="white")

    def clear_photos(self):
        self.photo_paths = []
        self.lbl_photo_count.configure(text="0 fotoğraf seçildi", text_color="gray")

    def select_video(self):
        path = filedialog.askopenfilename(title="Video Seçin", filetypes=[("Video files", "*.mp4 *.mov *.avi *.mkv")])
        if path:
            self.video_path = path
            self.lbl_video_count.configure(text="1 video seçildi", text_color="white")

    def load_data(self):
        try:
            if os.path.exists("ilan.json"):
                with open("ilan.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                    
                self.title_entry.insert(0, data.get("title", ""))
                self.desc_entry.insert("1.0", data.get("description", ""))
                self.price_entry.insert(0, data.get("price", ""))
                self.category_entry.insert(0, data.get("category", ""))
                self.subcat_entry.insert(0, data.get("subcategory", ""))
                self.subsubcat_entry.insert(0, data.get("sub_subcategory", ""))
                self.gender_entry.set(data.get("gender", "Unisex"))
                self.brand_entry.insert(0, data.get("brand", ""))
                self.color_entry.insert(0, data.get("color", ""))
                self.condition_entry.set(data.get("condition", "Yeni"))
                self.defect_entry.set(data.get("defect", "Yok"))
                self.cargo_entry.set(data.get("cargo_size", "Küçük"))
                self.material_entry.delete(0, 'end')
                self.material_entry.insert(0, data.get("material", "Devam"))
                
                saved_sizes = [str(s) for s in data.get("sizes", [])]
                for sz, var in self.size_vars.items():
                    if sz in saved_sizes or (sz.endswith('.0') and sz[:-2] in saved_sizes):
                        var.set(True)
                
                self.photo_paths = data.get("photo_paths", [])
                if self.photo_paths:
                    self.lbl_photo_count.configure(text=f"{len(self.photo_paths)} fotoğraf seçildi", text_color="white")
                else:
                    self.lbl_photo_count.configure(text="0 fotoğraf seçildi", text_color="gray")
                
                self.video_path = ""
                self.lbl_video_count.configure(text="Video seçilmedi", text_color="gray")
                
        except Exception as e:
            print(f"Error loading data: {e}")

    def run_automation(self):
        selected_sizes = [sz for sz, var in self.size_vars.items() if var.get()]
        
        data = {
            "title": self.title_entry.get().strip(),
            "description": self.desc_entry.get("1.0", "end-1c").strip(),
            "price": self.price_entry.get().strip(),
            "sizes": selected_sizes,
            "photo_paths": self.photo_paths,
            "video_path": self.video_path,
            "condition": self.condition_entry.get(),
            "defect": self.defect_entry.get(),
            "category": self.category_entry.get().strip(),
            "subcategory": self.subcat_entry.get().strip(),
            "sub_subcategory": self.subsubcat_entry.get().strip(),
            "gender": self.gender_entry.get(),
            "brand": self.brand_entry.get().strip(),
            "color": self.color_entry.get().strip(),
            "cargo_size": self.cargo_entry.get(),
            "material": self.material_entry.get().strip()
        }

        # Validate
        if not data["title"] or not data["price"] or not data["photo_paths"] or not selected_sizes:
            messagebox.showerror("Hata", "Lütfen Başlık, Fiyat, Fotoğraf ve en az bir Numara alanını doldurun!")
            return

        # Save to JSON
        with open("ilan.json", "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Start python script
        try:
            messagebox.showinfo("Başlatılıyor", "Otomasyon başlatılıyor. Lütfen telefon ekranına dokunmayın.")
            self.iconify() # Minimize GUI
            # Run the automation script
            subprocess.Popen(["python", "dolap_otomasyon.py", "--auto"])
        except Exception as e:
            messagebox.showerror("Hata", f"Otomasyon başlatılamadı: {e}")

if __name__ == "__main__":
    app = DolapApp()
    app.mainloop()
