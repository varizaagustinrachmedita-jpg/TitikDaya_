"""Modul widget kustom bergaya membulat (lonjong) untuk Tkinter.

Tkinter/ttk tidak punya sudut membulat bawaan, sehingga bentuk lonjong
digambar manual memakai tk.Canvas. Modul ini juga menyimpan palet warna tema
(hijau sage & biru abu-abu lembut) agar konsisten di seluruh aplikasi.
"""
import tkinter as tk

# ---------------------------------------------------------------- palet warna
# Tema soft: hijau sage lembut + biru abu-abu lembut di atas latar krem.
LATAR = "#F6F3EC"           # latar jendela (krem lembut)
SIDEBAR = "#DCE8DF"         # latar sidebar (sage sangat muda)
UTAMA = "#5E9E80"           # warna utama: tombol primer & header (hijau sage)
UTAMA_HOVER = "#4B8A6D"     # utama saat kursor di atasnya
SEKUNDER = "#7C93A8"        # warna kedua: tombol sekunder (biru abu-abu lembut)
SEKUNDER_HOVER = "#667E94"  # sekunder saat hover
TUA = "#2F5D50"             # teks judul / aksen tua (hijau tua lembut)
MUDA = "#EAF3EC"           # latar baris selang-seling & panel detail
PILIH = "#CFE5D7"           # baris terpilih / item dropdown terpilih
HEADER = "#BFD9C9"          # header tabel & status bar
HEADER_HOVER = "#AACBB8"    # header saat hover
PUTIH = "#FFFFFF"
TEKS = "#33423C"            # teks biasa
ABU = "#CBD9D0"             # garis tepi kolom input


def persegi_bulat(canvas: tk.Canvas, x1, y1, x2, y2, radius, **opsi):
    """Menggambar persegi panjang bersudut membulat pada canvas.

    Memakai polygon dengan smooth=True; titik sudut diulang agar sudutnya melengkung.

    Args:
        canvas: canvas tujuan.
        x1, y1, x2, y2: koordinat kiri-atas dan kanan-bawah.
        radius: jari-jari lengkungan sudut (radius = tinggi/2 menghasilkan bentuk lonjong/pil).
        **opsi: opsi create_polygon (fill, outline, width, tags, ...).

    Returns:
        int: id item canvas.
    """
    r = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    titik = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
             x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(titik, smooth=True, **opsi)


class PanelBulat(tk.Frame):
    """Panel (kartu) bersudut membulat yang dapat diisi widget lain.

    Struktur: sebuah Canvas penuh sebagai latar bulat, dan sebuah Frame `isi`
    di atasnya (diletakkan dengan place). Letakkan widget anak pada `isi`.
    Ukuran TIDAK dihitung berulang-ulang: panggil `sesuaikan()` satu kali setelah
    seluruh isi dibuat agar tinggi/lebar panel mengikuti isinya.

    Args:
        parent: widget induk.
        warna: warna isi panel.
        latar: warna latar induk (agar sudut tampak menyatu).
        radius: kelengkungan sudut.
        pad: jarak isi dari tepi panel.
        lebar, tinggi: ukuran awal (opsional).
    """

    def __init__(self, parent, warna=PUTIH, latar=LATAR, radius=26, pad=14, lebar=None, tinggi=None):
        """Membuat canvas latar bulat dan frame `isi` di atasnya."""
        super().__init__(parent, bg=latar, bd=0, highlightthickness=0)
        if lebar:
            self.configure(width=lebar)
        if tinggi:
            self.configure(height=tinggi)
        self.warna, self.radius, self.pad = warna, radius, pad
        self._kanvas = tk.Canvas(self, bg=latar, highlightthickness=0, bd=0)
        self._kanvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.isi = tk.Frame(self, bg=warna)
        self.isi.place(x=pad, y=pad, relwidth=1, relheight=1, width=-2 * pad, height=-2 * pad)
        self._kanvas.bind("<Configure>", self._gambar)

    def _gambar(self, e):
        """Menggambar ulang bentuk bulat setiap ukuran panel berubah."""
        self._kanvas.delete("bentuk")
        persegi_bulat(self._kanvas, 1, 1, e.width - 1, e.height - 1, self.radius,
                      fill=self.warna, outline=self.warna, tags="bentuk")

    def sesuaikan(self, tinggi=True, lebar=False):
        """Mengatur tinggi (dan/atau lebar) panel mengikuti ukuran isinya."""
        self.update_idletasks()
        if tinggi:
            self.configure(height=self.isi.winfo_reqheight() + 2 * self.pad)
        if lebar:
            self.configure(width=self.isi.winfo_reqwidth() + 2 * self.pad)


class TombolLonjong(tk.Canvas):
    """Tombol berbentuk lonjong (pil) dengan efek hover.

    Args:
        parent: widget induk.
        teks: tulisan pada tombol.
        command: fungsi yang dipanggil saat tombol diklik.
        font: tuple font, mis. ("Poppins", 10, "bold").
        warna: warna tombol normal.
        hover: warna saat kursor di atas tombol.
        fg: warna tulisan.
        lebar, tinggi: ukuran tombol (piksel).
        latar: warna latar induk.
    """

    def __init__(self, parent, teks, command, font, warna=UTAMA, hover=UTAMA_HOVER,
                 fg=PUTIH, lebar=140, tinggi=38, latar=PUTIH):
        """Menggambar bentuk pil + teks, dan memasang event hover & klik."""
        super().__init__(parent, width=lebar, height=tinggi, bg=latar,
                         highlightthickness=0, bd=0, cursor="hand2")
        self.command, self.warna, self.hover = command, warna, hover
        self._bentuk = persegi_bulat(self, 1, 1, lebar - 1, tinggi - 1, tinggi / 2,
                                     fill=warna, outline=warna)
        self.create_text(lebar / 2, tinggi / 2, text=teks, fill=fg, font=font)
        self.bind("<Enter>", lambda e: self._warnai(self.hover))
        self.bind("<Leave>", lambda e: self._warnai(self.warna))
        self.bind("<ButtonRelease-1>", self._klik)

    def _warnai(self, warna):
        """Mengganti warna bentuk tombol."""
        self.itemconfigure(self._bentuk, fill=warna, outline=warna)

    def _klik(self, e):
        """Menjalankan command bila tombol mouse dilepas di dalam area tombol."""
        if 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            self.command()


class KotakLonjong(tk.Canvas):
    """Bingkai lonjong untuk membungkus Entry/Combobox agar tampak membulat.

    Gunakan `pasang(widget)` untuk menaruh widget di dalam bingkai. Garis tepi
    berubah hijau saat widget di dalamnya sedang difokuskan.

    Args:
        parent: widget induk.
        lebar, tinggi: ukuran bingkai.
        latar: warna latar induk.
    """

    def __init__(self, parent, lebar=240, tinggi=38, latar=PUTIH):
        """Menggambar bingkai lonjong kosong siap diisi widget lewat pasang()."""
        super().__init__(parent, width=lebar, height=tinggi, bg=latar, highlightthickness=0, bd=0)
        self.lebar, self.tinggi = lebar, tinggi
        self._bentuk = persegi_bulat(self, 2, 2, lebar - 2, tinggi - 2, tinggi / 2,
                                     fill=PUTIH, outline=ABU, width=2)

    def pasang(self, widget):
        """Menempatkan widget di tengah bingkai dan mengatur efek fokus."""
        self.create_window(self.lebar / 2, self.tinggi / 2, window=widget,
                           width=self.lebar - 30, height=self.tinggi - 12)
        widget.bind("<FocusIn>", lambda e: self.itemconfigure(self._bentuk, outline=UTAMA), add="+")
        widget.bind("<FocusOut>", lambda e: self.itemconfigure(self._bentuk, outline=ABU), add="+")
        return widget
