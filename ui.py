"""Modul antarmuka pengguna (GUI) berbasis Tkinter.

Tema: soft (hijau sage & biru abu-abu lembut), komponen berbentuk lonjong (lihat widgets.py).
Tata letak: sidebar menu di kiri; header, pencarian/filter, tabel, detail, dan
status di kanan. Jendela otomatis disesuaikan dengan ukuran layar.

Berisi dua class:
    FormLokasi    -> jendela dialog tambah/ubah data.
    AplikasiSPKLU -> jendela utama (menu, pencarian, filter, pengurutan, tabel, detail).
"""
import tkinter as tk
import webbrowser
from tkinter import ttk, messagebox
from tkinter import font as tkfont

from .services import LokasiService
from .validasi import KECAMATAN, validasi_lokasi, ValidasiError
from .widgets import (HEADER, HEADER_HOVER, LATAR, MUDA, PILIH, PUTIH, SEKUNDER, SEKUNDER_HOVER,
                      SIDEBAR, TEKS, TUA, UTAMA, UTAMA_HOVER, KotakLonjong, PanelBulat, TombolLonjong)

# Judul kolom tabel: (nama_kolom, judul_header, lebar)
KOLOM_TABEL = [
    ("id", "ID", 45),
    ("nama", "Nama SPKLU", 200),
    ("alamat", "Alamat", 210),
    ("kecamatan", "Kecamatan", 140),
    ("fasilitas", "Fasilitas", 220),
    ("daya_kw", "Daya (kW)", 80),
    ("jumlah_port", "Port", 55),
]
JUDUL = {k: j for k, j, _ in KOLOM_TABEL}

# Font yang diinginkan (urut prioritas). Jika Poppins belum terpasang di komputer,
# aplikasi otomatis memakai font cadangan agar tampilan tidak error.
FONT_PILIHAN = ("Poppins", "Segoe UI", "Helvetica", "Arial")

ARAH_NAIK = "Naik (A-Z)"
ARAH_TURUN = "Turun (Z-A)"


def pilih_font(root: tk.Tk) -> str:
    """Memilih font pertama dari FONT_PILIHAN yang terpasang di sistem.

    Args:
        root: objek tk.Tk (dibutuhkan untuk membaca daftar font sistem).

    Returns:
        str: nama keluarga font yang dipakai (Poppins bila tersedia).
    """
    terpasang = set(tkfont.families(root))
    return next((f for f in FONT_PILIHAN if f in terpasang), "TkDefaultFont")


def sesuaikan_jendela(root: tk.Tk) -> None:
    """Mengatur ukuran jendela agar selalu muat di layar, lalu memaksimalkannya.

    Args:
        root: jendela utama.
    """
    lebar_layar, tinggi_layar = root.winfo_screenwidth(), root.winfo_screenheight()
    w, h = min(1280, lebar_layar - 40), min(740, tinggi_layar - 100)
    root.geometry(f"{w}x{h}+{(lebar_layar - w) // 2}+10")
    root.minsize(min(1000, w), min(560, h))
    try:
        root.state("zoomed")            # Windows / macOS
    except tk.TclError:
        try:
            root.attributes("-zoomed", True)  # Linux
        except tk.TclError:
            pass


def atur_gaya(root: tk.Tk, f: str) -> None:
    """Mengatur tema ttk (warna & font) untuk Treeview, Combobox, dan Scrollbar.

    Args:
        root: jendela utama.
        f: nama keluarga font.
    """
    gaya = ttk.Style(root)
    gaya.theme_use("clam")
    gaya.configure(".", font=(f, 10))
    # Tabel: header biru tua, baris terpilih hijau
    gaya.configure("Treeview", rowheight=30, font=(f, 10), background=PUTIH,
                   fieldbackground=PUTIH, foreground=TEKS, borderwidth=0)
    gaya.configure("Treeview.Heading", font=(f, 10, "bold"), background=HEADER,
                   foreground=TUA, relief="flat", padding=(8, 7), borderwidth=0)
    gaya.map("Treeview.Heading", background=[("active", HEADER_HOVER)])
    gaya.map("Treeview", background=[("selected", PILIH)], foreground=[("selected", TUA)])
    # Combobox yang dibungkus bingkai lonjong: tanpa garis tepi
    gaya.configure("Lonjong.TCombobox", font=(f, 10), fieldbackground=PUTIH, background=PUTIH,
                   foreground=TEKS, arrowcolor=TUA, bordercolor=PUTIH, lightcolor=PUTIH,
                   darkcolor=PUTIH, borderwidth=0, padding=2)
    gaya.map("Lonjong.TCombobox", fieldbackground=[("readonly", PUTIH)],
             selectbackground=[("readonly", PUTIH)], selectforeground=[("readonly", TEKS)],
             foreground=[("readonly", TEKS)])
    gaya.configure("Vertical.TScrollbar", background=UTAMA, troughcolor=MUDA,
                   bordercolor=PUTIH, arrowcolor=PUTIH, relief="flat", borderwidth=0)
    gaya.map("Vertical.TScrollbar", background=[("active", UTAMA_HOVER)])
    root.option_add("*TCombobox*Listbox.font", (f, 10))
    root.option_add("*TCombobox*Listbox.selectBackground", PILIH)


def buat_entry(parent, var: tk.StringVar, f: str, lebar: int) -> KotakLonjong:
    """Membuat kolom isian teks berbentuk lonjong.

    Returns:
        KotakLonjong: bingkai; widget Entry tersedia di atribut `.entry`.
    """
    kotak = KotakLonjong(parent, lebar=lebar, latar=PUTIH)
    kotak.entry = kotak.pasang(tk.Entry(kotak, textvariable=var, bd=0, relief="flat", bg=PUTIH,
                                        fg=TEKS, font=(f, 10), insertbackground=TUA,
                                        highlightthickness=0))
    return kotak


def buat_combo(parent, var: tk.StringVar, nilai: list, lebar: int) -> KotakLonjong:
    """Membuat dropdown (readonly) berbentuk lonjong.

    Returns:
        KotakLonjong: bingkai; widget Combobox tersedia di atribut `.combo`.
    """
    kotak = KotakLonjong(parent, lebar=lebar, latar=PUTIH)
    kotak.combo = kotak.pasang(ttk.Combobox(kotak, textvariable=var, values=nilai,
                                            state="readonly", style="Lonjong.TCombobox"))
    return kotak


class FormLokasi(tk.Toplevel):
    """Dialog modal untuk menambah atau mengubah satu lokasi.

    Args:
        parent: jendela induk.
        judul: judul dialog.
        font: nama keluarga font.
        awal: dict nilai awal (untuk mode ubah), atau None.
    Attributes:
        hasil: dict data tervalidasi bila user menekan Simpan, selain itu None.
    """

    def __init__(self, parent, judul: str, font: str, awal: dict | None = None):
        """Membangun dialog: judul, 6 isian lonjong, serta tombol Simpan dan Batal."""
        super().__init__(parent, bg=LATAR)
        self.title(judul)
        self.resizable(False, False)
        self.hasil = None
        awal = awal or {}
        self.vars = {}
        isian = [("nama", "Nama SPKLU"), ("alamat", "Alamat"), ("kecamatan", "Kecamatan"),
                 ("fasilitas", "Fasilitas (pisah ;)"), ("daya_kw", "Daya (kW)"), ("jumlah_port", "Jumlah Port")]

        panel = PanelBulat(self, warna=PUTIH, latar=LATAR, lebar=520, pad=20)
        panel.pack(padx=16, pady=16)
        isi = panel.isi
        tk.Label(isi, text=judul, bg=PUTIH, fg=TUA, font=(font, 14, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        for baris, (kunci, label) in enumerate(isian, start=1):
            tk.Label(isi, text=label, bg=PUTIH, fg=TEKS, font=(font, 10, "bold")).grid(
                row=baris, column=0, sticky="w", pady=5, padx=(0, 14))
            var = tk.StringVar(value=str(awal.get(kunci, "")))
            self.vars[kunci] = var
            kotak = (buat_combo(isi, var, KECAMATAN, 300) if kunci == "kecamatan"
                     else buat_entry(isi, var, font, 300))
            kotak.grid(row=baris, column=1, pady=5)
        tombol = tk.Frame(isi, bg=PUTIH)
        tombol.grid(row=len(isian) + 1, column=0, columnspan=2, pady=(16, 0))
        f = (font, 10, "bold")
        TombolLonjong(tombol, "Simpan", self._simpan, f, UTAMA, UTAMA_HOVER, lebar=120).pack(side="left", padx=6)
        TombolLonjong(tombol, "Batal", self.destroy, f, SEKUNDER, SEKUNDER_HOVER, lebar=120).pack(side="left", padx=6)
        panel.sesuaikan(lebar=True)   # ukuran panel mengikuti isi (sekali hitung)
        self.transient(parent)
        self.grab_set()  # modal: fokus di dialog sampai ditutup

    def _simpan(self):
        """Validasi input; bila gagal tampilkan pesan, bila lolos simpan ke self.hasil."""
        try:
            self.hasil = validasi_lokasi(**{k: v.get() for k, v in self.vars.items()})
        except ValidasiError as err:  # error input ditangani agar UI tidak crash
            messagebox.showerror("Input tidak valid", str(err), parent=self)
            return
        self.destroy()


class AplikasiSPKLU:
    """Jendela utama aplikasi Smart Mobility - Lokasi SPKLU Bandar Lampung.

    Args:
        root: objek tk.Tk.
        service: objek LokasiService yang mengelola data.
    """

    def __init__(self, root: tk.Tk, service: LokasiService):
        """Menyiapkan state (kolom urut, arah, font), membangun UI, lalu mengisi tabel."""
        self.root = root
        self.service = service
        self.kolom_urut = "id"      # kolom pengurutan aktif
        self.menurun = False        # arah pengurutan
        self.font = pilih_font(root)  # Poppins bila terpasang
        self._bangun_ui()
        self._tampilkan()
        # Tampilkan peringatan (mis. file hilang/rusak) setelah jendela siap
        if self.service.storage and self.service.storage.peringatan:
            self.root.after(300, lambda: messagebox.showwarning(
                "Info Data", "\n".join(self.service.storage.peringatan)))

    # ------------------------------------------------------------ membangun UI
    def _bangun_ui(self):
        """Menyusun jendela: sidebar kiri + area utama kanan.

        Urutan pack di area utama penting: bagian bawah (status, detail) dipasang
        sebelum tabel agar tidak pernah terdorong keluar layar.
        """
        self.root.title("Smart Mobility - Lokasi SPKLU Bandar Lampung")
        self.root.configure(bg=LATAR)
        sesuaikan_jendela(self.root)
        atur_gaya(self.root, self.font)
        self._bangun_menu()

        self.sidebar = PanelBulat(self.root, warna=SIDEBAR, latar=LATAR, radius=28, pad=16)
        self.sidebar.pack(side="left", fill="y", padx=(12, 6), pady=12)
        utama = tk.Frame(self.root, bg=LATAR)
        utama.pack(side="left", fill="both", expand=True, padx=(6, 12), pady=12)

        self._bangun_sidebar()
        self._bangun_header(utama)
        self._bangun_filter(utama)
        self._bangun_status(utama)
        self._bangun_detail(utama)
        self._bangun_tabel(utama)

        # Tinggi/lebar panel mengikuti isinya (sekali hitung, diulang setelah jendela tampil)
        self._sesuaikan_panel()
        self.root.after(250, self._sesuaikan_panel)

    def _sesuaikan_panel(self):
        """Mengatur ukuran panel yang tingginya mengikuti isi."""
        self.sidebar.sesuaikan(tinggi=False, lebar=True)
        for panel in (self.panel_header, self.panel_filter, self.panel_detail, self.panel_status):
            panel.sesuaikan()

    def _bangun_menu(self):
        """Menu bar (navigasi menu): Data dan Lihat."""
        menubar = tk.Menu(self.root)
        m_data = tk.Menu(menubar, tearoff=0, font=(self.font, 10))
        m_data.add_command(label="Tambah Lokasi", command=self.tambah)
        m_data.add_command(label="Ubah Lokasi", command=self.ubah)
        m_data.add_command(label="Hapus Lokasi", command=self.hapus)
        m_data.add_separator()
        m_data.add_command(label="Keluar", command=self.keluar)
        menubar.add_cascade(label="Data", menu=m_data)
        m_lihat = tk.Menu(menubar, tearoff=0, font=(self.font, 10))
        m_lihat.add_command(label="Buka Google Maps", command=self.buka_maps)
        m_lihat.add_command(label="Reset Filter", command=self.reset)
        menubar.add_cascade(label="Lihat", menu=m_lihat)
        self.root.config(menu=menubar)

    def _bangun_sidebar(self):
        """Sidebar biru tua berisi tombol-tombol aksi (menu utama)."""
        f, isi = (self.font, 10, "bold"), self.sidebar.isi
        tk.Label(isi, text="⚡ SPKLU", bg=SIDEBAR, fg=TUA,
                 font=(self.font, 16, "bold")).pack(anchor="w")
        tk.Label(isi, text="Bandar Lampung", bg=SIDEBAR, fg=SEKUNDER_HOVER,
                 font=(self.font, 9)).pack(anchor="w", pady=(0, 14))
        tk.Label(isi, text="MENU", bg=SIDEBAR, fg=SEKUNDER_HOVER,
                 font=(self.font, 9, "bold")).pack(anchor="w", pady=(0, 6))
        for teks, cmd, warna, hover in [
                ("+ Tambah Lokasi", self.tambah, UTAMA, UTAMA_HOVER),
                ("Ubah Lokasi", self.ubah, SEKUNDER, SEKUNDER_HOVER),
                ("Hapus Lokasi", self.hapus, SEKUNDER, SEKUNDER_HOVER),
                ("Google Maps", self.buka_maps, UTAMA, UTAMA_HOVER),
                ("Reset Filter", self.reset, SEKUNDER, SEKUNDER_HOVER)]:
            TombolLonjong(isi, teks, cmd, f, warna, hover, lebar=180, latar=SIDEBAR).pack(pady=4)
        # Tombol keluar di dasar sidebar
        TombolLonjong(isi, "Keluar", self.keluar, f, PUTIH, MUDA, fg=TUA, lebar=180,
                      latar=SIDEBAR).pack(side="bottom", pady=(4, 0))

    def _bangun_header(self, induk):
        """Banner judul berwarna hijau dengan teks putih."""
        self.panel_header = PanelBulat(induk, warna=UTAMA, latar=LATAR, radius=28, pad=14)
        self.panel_header.pack(fill="x", pady=(0, 8))
        tk.Label(self.panel_header.isi, text="Sistem Informasi Lokasi Pengisian Daya Kendaraan Listrik",
                 bg=UTAMA, fg=PUTIH, font=(self.font, 15, "bold")).pack(anchor="w")
        tk.Label(self.panel_header.isi, text="Smart City - Pilar Smart Mobility  |  Kota Bandar Lampung",
                 bg=UTAMA, fg=PUTIH, font=(self.font, 10)).pack(anchor="w")

    def _bangun_filter(self, induk):
        """Panel pencarian, filter kecamatan/daya, dan pengurutan (2 baris, hemat tinggi)."""
        f = self.font
        self.panel_filter = PanelBulat(induk, radius=26, pad=12, latar=LATAR)
        self.panel_filter.pack(fill="x", pady=(0, 8))
        bar = self.panel_filter.isi

        def label(teks, baris, kolom):
            """Label kecil bertulisan tebal di dalam panel filter."""
            tk.Label(bar, text=teks, bg=PUTIH, fg=TUA, font=(f, 10, "bold")).grid(
                row=baris, column=kolom, padx=(0, 6), sticky="e")

        # Baris 1: pencarian, kecamatan, daya
        label("Cari:", 0, 0)
        self.var_cari = tk.StringVar()
        kotak = buat_entry(bar, self.var_cari, f, 230)
        kotak.grid(row=0, column=1, padx=(0, 14), pady=3)
        kotak.entry.bind("<KeyRelease>", lambda e: self._tampilkan())  # cari langsung saat mengetik
        kotak.entry.bind("<Return>", self._cari_enter)  # Enter -> pop up bila tidak ditemukan

        label("Kecamatan:", 0, 2)
        self.var_kec = tk.StringVar(value="Semua")
        kotak = buat_combo(bar, self.var_kec, ["Semua"] + KECAMATAN, 210)
        kotak.grid(row=0, column=3, padx=(0, 14), pady=3)
        kotak.combo.bind("<<ComboboxSelected>>", lambda e: self._tampilkan())

        label("Daya min:", 0, 4)
        self.var_daya = tk.StringVar(value="Semua")
        kotak = buat_combo(bar, self.var_daya, ["Semua", "22", "25", "50"], 110)
        kotak.grid(row=0, column=5, pady=3)
        kotak.combo.bind("<<ComboboxSelected>>", lambda e: self._tampilkan())

        # Baris 2: pengurutan
        label("Urutkan:", 1, 0)
        self.var_urut = tk.StringVar(value=JUDUL["id"])
        kotak = buat_combo(bar, self.var_urut, list(JUDUL.values()), 230)
        kotak.grid(row=1, column=1, padx=(0, 14), pady=3)
        kotak.combo.bind("<<ComboboxSelected>>", self._ganti_urutan)

        label("Arah:", 1, 2)
        self.var_arah = tk.StringVar(value=ARAH_NAIK)
        kotak = buat_combo(bar, self.var_arah, [ARAH_NAIK, ARAH_TURUN], 210)
        kotak.grid(row=1, column=3, padx=(0, 14), pady=3)
        kotak.combo.bind("<<ComboboxSelected>>", self._ganti_urutan)

    def _bangun_status(self, induk):
        """Status bar biru berisi ringkasan agregat data (dipasang di dasar)."""
        self.panel_status = PanelBulat(induk, warna=HEADER, latar=LATAR, radius=22, pad=8)
        self.panel_status.pack(fill="x", side="bottom", pady=(8, 0))
        self.var_status = tk.StringVar()
        tk.Label(self.panel_status.isi, textvariable=self.var_status, bg=HEADER, fg=TUA,
                 font=(self.font, 10), anchor="w").pack(fill="x", padx=8)

    def _bangun_detail(self, induk):
        """Panel detail lokasi terpilih (latar hijau muda), tinggi tetap 4 baris."""
        f = self.font
        self.panel_detail = PanelBulat(induk, warna=MUDA, latar=LATAR, radius=26, pad=12)
        self.panel_detail.pack(fill="x", side="bottom", pady=(8, 0))
        isi = self.panel_detail.isi
        self.var_nama = tk.StringVar(value="Detail Lokasi")  # nama lokasi: tebal berwarna hijau
        self.var_detail = tk.StringVar()
        tk.Label(isi, textvariable=self.var_nama, bg=MUDA, fg=TUA,
                 font=(f, 12, "bold")).pack(anchor="w")
        tk.Label(isi, textvariable=self.var_detail, bg=MUDA, fg=TEKS, font=(f, 10),
                 justify="left", anchor="w").pack(anchor="w")
        # Tautan Google Maps (bisa diklik)
        self.var_link = tk.StringVar()
        link = tk.Label(isi, textvariable=self.var_link, bg=MUDA, fg=SEKUNDER_HOVER,
                        font=(f, 9, "underline"), cursor="hand2", anchor="w")
        link.pack(anchor="w")
        link.bind("<Button-1>", lambda e: self.buka_maps())
        self._isi_detail_kosong()

    def _bangun_tabel(self, induk):
        """Panel putih berisi tabel data (Treeview) + scrollbar; mengisi sisa ruang."""
        panel = PanelBulat(induk, radius=26, pad=10, latar=LATAR)
        panel.pack(fill="both", expand=True)
        self.tabel = ttk.Treeview(panel.isi, columns=[k for k, _, _ in KOLOM_TABEL],
                                  show="headings", selectmode="browse")
        for kunci, judul, lebar in KOLOM_TABEL:
            # Klik header = urutkan berdasarkan kolom tsb (klik lagi = balik arah)
            self.tabel.heading(kunci, text=judul, command=lambda k=kunci: self._klik_header(k))
            self.tabel.column(kunci, width=lebar, minwidth=40, stretch=True,
                              anchor="center" if kunci in ("id", "daya_kw", "jumlah_port") else "w")
        scroll = ttk.Scrollbar(panel.isi, orient="vertical", command=self.tabel.yview)
        self.tabel.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tabel.pack(side="left", fill="both", expand=True)
        self.tabel.tag_configure("genap", background=MUDA)
        self.tabel.bind("<<TreeviewSelect>>", lambda e: self._tampil_detail())
        self.tabel.bind("<Double-1>", lambda e: self.buka_maps())

    # --------------------------------------------------------------- tampilan
    def _tampilkan(self):
        """Pipeline tampilan: filter -> cari -> urutkan -> isi tabel -> update status."""
        data = self.service.filter_lokasi(kecamatan=self.var_kec.get(), min_daya=self.var_daya.get())
        data = self.service.cari(self.var_cari.get(), data=data)
        data = self.service.urutkan(self.kolom_urut, menurun=self.menurun, data=data)

        self.tabel.delete(*self.tabel.get_children())
        for no, l in enumerate(data):
            self.tabel.insert("", "end", iid=str(l.id), tags=("genap",) if no % 2 else (),
                              values=(l.id, l.nama, l.alamat, l.kecamatan, l.fasilitas, l.daya_kw, l.jumlah_port))
        # Tanda panah ▲▼ pada header kolom aktif
        for kunci, judul, _ in KOLOM_TABEL:
            tanda = (" ▼" if self.menurun else " ▲") if kunci == self.kolom_urut else ""
            self.tabel.heading(kunci, text=judul + tanda)
        total = self.service.hitung_total("daya_kw", "jumlah_port", data=data)
        self.var_status.set(f"Menampilkan {len(data)} dari {len(self.service.semua)} lokasi   |   "
                            f"Total daya: {total['daya_kw']} kW   |   Total port: {total['jumlah_port']}")
        self._tampil_detail()

    def _cari_enter(self, _event=None):
        """Dipanggil saat user menekan Enter pada kolom pencarian.

        Menyegarkan tabel, lalu menampilkan pop up bila tidak ada lokasi yang cocok.
        """
        self._tampilkan()
        if not self.tabel.get_children():
            messagebox.showinfo("Hasil Pencarian", "Lokasi tidak ditemukan")

    def _isi_detail_kosong(self):
        """Mengisi panel detail dengan teks petunjuk (jumlah baris tetap agar tinggi panel stabil)."""
        self.var_nama.set("Detail Lokasi")
        self.var_detail.set("Pilih satu lokasi pada tabel untuk melihat detail.\n ")
        self.var_link.set(" ")

    def _tampil_detail(self):
        """Menampilkan detail lokasi yang dipilih pada panel bawah."""
        l = self._terpilih()
        if l is None:
            self._isi_detail_kosong()
            return
        url = l.maps_url
        self.var_nama.set(l.nama)
        self.var_detail.set(f"Alamat: {l.alamat}, Kec. {l.kecamatan}   |   {l.daya_kw} kW, {l.jumlah_port} port\n"
                            f"Fasilitas: {l.fasilitas.replace(';', ', ')}")
        # Tautan ditampilkan ringkas (tetap dapat diklik), tautan penuh dibuka lewat browser
        self.var_link.set("Google Maps: " + (url if len(url) <= 85 else url[:85] + "..."))

    def _terpilih(self):
        """Mengembalikan objek Lokasi yang dipilih di tabel (None bila tidak ada)."""
        pilihan = self.tabel.selection()
        return self.service.cari_id(int(pilihan[0])) if pilihan else None

    # ---------------------------------------------------------------- event
    def _klik_header(self, kolom):
        """Klik header: urutkan kolom; klik kolom yang sama membalik arah."""
        self.menurun = (not self.menurun) if kolom == self.kolom_urut else False
        self.kolom_urut = kolom
        self.var_urut.set(JUDUL[kolom])
        self.var_arah.set(ARAH_TURUN if self.menurun else ARAH_NAIK)
        self._tampilkan()

    def _ganti_urutan(self, _event=None):
        """Dipanggil saat combobox urutan/arah diubah."""
        balik = {j: k for k, j in JUDUL.items()}
        self.kolom_urut = balik[self.var_urut.get()]
        self.menurun = self.var_arah.get() == ARAH_TURUN
        self._tampilkan()

    def reset(self):
        """Mengembalikan pencarian, filter, dan urutan ke kondisi awal."""
        self.var_cari.set("")
        self.var_kec.set("Semua")
        self.var_daya.set("Semua")
        self.kolom_urut, self.menurun = "id", False
        self.var_urut.set(JUDUL["id"])
        self.var_arah.set(ARAH_NAIK)
        self._tampilkan()

    # ----------------------------------------------------------------- aksi
    def tambah(self):
        """Membuka form tambah lalu menyimpan data baru."""
        form = FormLokasi(self.root, "Tambah Lokasi SPKLU", self.font)
        self.root.wait_window(form)
        if form.hasil:
            try:
                self.service.tambah(**form.hasil)
            except OSError as err:  # gagal menulis file
                messagebox.showerror("Gagal menyimpan", str(err))
            self._tampilkan()

    def ubah(self):
        """Membuka form ubah untuk lokasi terpilih."""
        l = self._terpilih()
        if l is None:
            messagebox.showinfo("Ubah", "Pilih lokasi pada tabel terlebih dahulu.")
            return
        form = FormLokasi(self.root, "Ubah Lokasi SPKLU", self.font, awal=l.to_dict())
        self.root.wait_window(form)
        if form.hasil:
            try:
                self.service.ubah(l.id, **form.hasil)
            except (LookupError, OSError) as err:
                messagebox.showerror("Gagal mengubah", str(err))
            self._tampilkan()

    def hapus(self):
        """Menghapus lokasi terpilih setelah konfirmasi."""
        l = self._terpilih()
        if l is None:
            messagebox.showinfo("Hapus", "Pilih lokasi pada tabel terlebih dahulu.")
            return
        if messagebox.askyesno("Konfirmasi", f"Hapus '{l.nama}'?"):
            try:
                self.service.hapus(l.id)
            except (LookupError, OSError) as err:
                messagebox.showerror("Gagal menghapus", str(err))
            self._tampilkan()

    def buka_maps(self):
        """Membuka tautan Google Maps lokasi terpilih di browser."""
        l = self._terpilih()
        if l is None:
            messagebox.showinfo("Google Maps", "Pilih lokasi pada tabel terlebih dahulu.")
            return
        webbrowser.open(l.maps_url)

    def keluar(self):
        """Menutup aplikasi (data sudah tersimpan otomatis tiap perubahan)."""
        if messagebox.askyesno("Keluar", "Tutup aplikasi?"):
            self.root.destroy()
