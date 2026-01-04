import streamlit as st
import pandas as pd
from fpdf import FPDF
from datetime import datetime
import os

# --- KONFIGURASI HALAMAN ---
st.set_page_config(page_title="Sistem Invoice Tanaman juma", layout="wide")

# --- KONFIGURASI FILE & FOLDER ---
DB_FILE = 'database_penjualan.csv'
INVOICE_FOLDER = 'riwayat_invoice'

# Buat folder riwayat jika belum ada (Bikin folder otomatis)
if not os.path.exists(INVOICE_FOLDER):
    os.makedirs(INVOICE_FOLDER)

# --- CLASS UNTUK MEMBUAT PDF ---
class InvoicePDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 20)
        self.cell(0, 10, 'INVOICE PENJUALAN', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Halaman {self.page_no()}', 0, 0, 'C')

def generate_and_save_pdf(pembeli, tanggal, items):
    pdf = InvoicePDF()
    pdf.add_page()
    
    # Info Pembeli
    pdf.set_font('Arial', '', 12)
    pdf.cell(0, 8, f"Kepada Yth : {pembeli}", 0, 1)
    pdf.cell(0, 8, f"Tanggal    : {tanggal}", 0, 1)
    pdf.ln(5)
    
    # Header Tabel
    pdf.set_fill_color(200, 220, 255)
    pdf.set_font('Arial', 'B', 11)
    pdf.cell(10, 10, 'No', 1, 0, 'C', 1)
    pdf.cell(90, 10, 'Nama Tanaman', 1, 0, 'C', 1)
    pdf.cell(40, 10, 'Lokasi', 1, 0, 'C', 1)
    pdf.cell(50, 10, 'Harga (Rp)', 1, 1, 'C', 1)
    
    # Isi Data
    pdf.set_font('Arial', '', 11)
    total = 0
    no = 1
    
    for index, row in items.iterrows():
        try:
            harga = float(row['harga'])
        except:
            harga = 0
        total += harga
        
        pdf.cell(10, 10, str(no), 1, 0, 'C')
        pdf.cell(90, 10, str(row['Nama Tanaman'])[:40], 1, 0)
        pdf.cell(40, 10, str(row['Pos']), 1, 0, 'C')
        pdf.cell(50, 10, f"{int(harga):,}".replace(",", "."), 1, 1, 'R')
        no += 1
        
    # Total
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(140, 10, 'TOTAL PEMBAYARAN', 1, 0, 'R')
    pdf.cell(50, 10, f"Rp {int(total):,}".replace(",", "."), 1, 1, 'R')
    
    # --- PROSES PENYIMPANAN FILE ---
    # Nama file unik: Invoice_NamaPembeli_Tanggal.pdf
    filename = f"Invoice_{pembeli}_{tanggal}.pdf".replace(" ", "_").replace("/", "-")
    filepath = os.path.join(INVOICE_FOLDER, filename)
    
    # Simpan ke folder laptop (Arsip)
    pdf.output(filepath)
    
    return filepath, filename

# --- FUNGSI DATABASE ---
def load_data():
    if os.path.exists(DB_FILE):
        return pd.read_csv(DB_FILE)
    else:
        return pd.DataFrame(columns=['Tanggal', 'Nama Tanaman', 'harga', 'Pembeli', 'Pos', 'Status'])

def save_data(df):
    df.to_csv(DB_FILE, index=False)

# --- LOGIN ---
def login():
    st.markdown("<h1 style='text-align: center;'>🌿 Sistem Admin juma</h1>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1,2,1])
    with c2:
        user = st.text_input("Username")
        pwd = st.text_input("Password", type="password")
        if st.button("Masuk", use_container_width=True):
            if user == "admin" and pwd == "admin123":
                st.session_state['login_status'] = True
                st.rerun()
            else:
                st.error("Login Gagal")

# --- APLIKASI UTAMA ---
def main_app():
    st.sidebar.title("Menu Utama")
    # Menu baru: Riwayat Invoice
    menu = st.sidebar.radio("Navigasi", ["Input Data", "Upload Excel", "Buat Invoice", "Riwayat Invoice", "Database Data"])
    
    df = load_data()

    # 1. INPUT DATA
    if menu == "Input Data":
        st.subheader("📝 Input Transaksi Manual")
        with st.form("input_manual"):
            col1, col2 = st.columns(2)
            tgl = col1.date_input("Tanggal", datetime.now())
            pembeli = col2.text_input("Nama Pembeli")
            
            c3, c4, c5 = st.columns(3)
            item = c3.text_input("Nama Tanaman")
            harga = c4.number_input("Harga", step=1000)
            pos = c5.text_input("Pos", value="Bintaro")
            
            if st.form_submit_button("Simpan"):
                new_row = {'Tanggal': tgl, 'Nama Tanaman': item, 'harga': harga, 'Pembeli': pembeli, 'Pos': pos, 'Status': 'Belum Cetak'}
                df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
                save_data(df)
                st.success("Data tersimpan!")

    # 2. UPLOAD EXCEL
    elif menu == "Upload Excel":
        st.subheader("📂 Import Data Excel")
        file = st.file_uploader("Upload file excel/csv", type=['xlsx', 'csv'])
        if file:
            try:
                if file.name.endswith('.csv'): dfu = pd.read_csv(file)
                else: dfu = pd.read_excel(file)
                
                dfu.columns = dfu.columns.str.strip() # Bersihkan spasi nama kolom
                
                # Standarisasi kolom
                required_cols = ['Nama Tanaman', 'harga', 'Pembeli', 'Pos']
                # Cek apakah kolom penting ada
                if all(col in dfu.columns for col in required_cols):
                    if 'Tanggal' not in dfu.columns: dfu['Tanggal'] = datetime.now().date()
                    dfu['Status'] = 'Belum Cetak'
                    
                    st.write("Preview:", dfu.head())
                    if st.button("Simpan ke Database"):
                        # Pastikan harga angka
                        dfu['harga'] = pd.to_numeric(dfu['harga'], errors='coerce').fillna(0)
                        
                        # Gabung dan simpan
                        relevant_cols = ['Tanggal', 'Nama Tanaman', 'harga', 'Pembeli', 'Pos', 'Status']
                        df = pd.concat([df, dfu[relevant_cols]], ignore_index=True)
                        save_data(df)
                        st.success("Berhasil import data!")
                else:
                    st.error(f"Format kolom salah! Wajib ada: {required_cols}")
            except Exception as e:
                st.error(f"Error: {e}")

    # 3. BUAT INVOICE
    elif menu == "Buat Invoice":
        st.subheader("🖨️ Generator Invoice")
        
        # Filter hanya yang belum dicetak (Opsional, kalau mau semua tinggal hapus filter ini)
        # st.info("Tips: Filter ini menampilkan semua data transaksi.")
        
        buyers = df['Pembeli'].unique().tolist()
        selected_buyer = st.selectbox("Pilih Pembeli", ["--Pilih--"] + buyers)
        
        if selected_buyer != "--Pilih--":
            buyer_data = df[df['Pembeli'] == selected_buyer]
            
            # Konversi tanggal ke string
            buyer_data['TanggalStr'] = pd.to_datetime(buyer_data['Tanggal']).dt.strftime('%Y-%m-%d')
            dates = buyer_data['TanggalStr'].unique()
            selected_date = st.selectbox("Pilih Tanggal", dates)
            
            invoice_items = buyer_data[buyer_data['TanggalStr'] == selected_date]
            
            st.write(f"Rincian belanja **{selected_buyer}** tanggal **{selected_date}**:")
            st.dataframe(invoice_items)
            
            if st.button("Generate & Simpan Invoice"):
                # 1. Bikin PDF dan Simpan ke Folder Arsip
                filepath, filename = generate_and_save_pdf(selected_buyer, selected_date, invoice_items)
                
                # 2. Update Status di Database jadi "Sudah Cetak" (Opsional)
                # Logic: Cari index yang cocok lalu update
                mask = (df['Pembeli'] == selected_buyer) & (pd.to_datetime(df['Tanggal']).dt.strftime('%Y-%m-%d') == selected_date)
                df.loc[mask, 'Status'] = 'Sudah Cetak'
                save_data(df)
                
                st.success(f"Invoice berhasil dibuat dan disimpan di arsip!")
                
                # 3. Tombol Download
                with open(filepath, "rb") as f:
                    st.download_button("📥 Download PDF Sekarang", f, file_name=filename, mime='application/pdf')

    # 4. RIWAYAT INVOICE (FITUR BARU)
    elif menu == "Riwayat Invoice":
        st.subheader("🗄️ Arsip Invoice (History)")
        st.caption("Daftar invoice yang pernah dibuat dan tersimpan di folder laptop.")
        
        # Cek isi folder riwayat_invoice
        files = os.listdir(INVOICE_FOLDER)
        # Filter hanya file pdf
        pdf_files = [f for f in files if f.endswith('.pdf')]
        
        if not pdf_files:
            st.warning("Belum ada invoice yang dibuat.")
        else:
            # Tampilkan dalam tabel / list
            for pdf_file in pdf_files:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.write(f"📄 **{pdf_file}**")
                with col2:
                    file_path = os.path.join(INVOICE_FOLDER, pdf_file)
                    with open(file_path, "rb") as f:
                        st.download_button(
                            label="Ambil Lagi",
                            data=f,
                            file_name=pdf_file,
                            mime='application/pdf',
                            key=pdf_file # Key unik biar tombol ga bentrok
                        )

    # 5. DATABASE
    elif menu == "Database Data":
        st.subheader("📊 Data Mentah Penjualan")
        st.dataframe(df)

if 'login_status' not in st.session_state: st.session_state['login_status'] = False

if st.session_state['login_status']:
    main_app()
    if st.sidebar.button("Logout"):
        st.session_state['login_status'] = False
        st.rerun()
else:
    login()