import streamlit as st
import pandas as pd
import time

# ==========================================
# CONFIG & LINK GOOGLE SHEETS
# ==========================================
SHEET_ID = "1UoYtjuwspvrc2hk69901roF3S0oD6WRA5UdXf6OZVpU"

# ⚠️ GANTI GID DI BAWAH INI SESUAI TAB DI GOOGLE SHEETS LO!
# Caranya: Klik tab di G-Sheets, liat angka gid= di URL browser.
GID_PENYISIHAN = "0"
GID_TEAM1 = "630679594" # Contoh GID Tim 1
GID_TEAM2 = "1270949818"  # Contoh GID Tim 2
GID_TEAM3 = "522148750"  # Contoh GID Tim 3
GID_TEAM4 = "1453485375"  # Contoh GID Tim 4

# Fungsi generate link CSV
# Ubah fungsi get_link lo jadi persis kayak gini:
def get_link(gid):
    # Pake timestamp t biar Google Sheets maksa ngasih data paling real-time (anti-cache)
    return f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={gid}&t={int(time.time())}"

# ==========================================
# FUNGSI PROSES DATA DETEKTOR PINTAR (ANTI-CRASH)
# ==========================================
def get_and_process_prelim(url):
    try:
        df = pd.read_csv(url)
        df.columns = df.columns.str.strip()
        game_cols = ['Game 1', 'Game 2', 'Game 3', 'Game 4']
        for col in game_cols:
            if col not in df.columns: df[col] = 0
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        df['Total Score'] = df[game_cols].sum(axis=1)
        df = df.sort_values(by='Total Score', ascending=False).reset_index(drop=True)
        df.index += 1
        return df
    except:
        return None

def get_team_detail_robust(url, team_name):
    try:
        df = pd.read_csv(url)
        if df.empty:
            return pd.DataFrame(), team_name
            
        df.columns = df.columns.str.strip()
        
        # Paksa kolom pertama namanya jadi 'Game' biar seragam
        first_col = df.columns[0]
        df.rename(columns={first_col: 'Game'}, inplace=True)
        
        # Kolom setelah 'Game' otomatis dideteksi sebagai kolom skor peserta
        score_cols = [col for col in df.columns if col != 'Game']
        
        for col in score_cols:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
        # Hitung total horizontal (Skor gabungan 1 tim per Game)
        df['Total Tim'] = df[score_cols].sum(axis=1)
        
        # Buang kolom tambahan gak penting di ujung kalau ada, sisain kolom inti aja
        keep_cols = ['Game'] + score_cols + ['Total Tim']
        df = df[keep_cols]
        
        return df, team_name
    except Exception as e:
        return None, team_name

def render_table_html(df, is_mini=False):
    if df is None:
        return "<p style='color:#e74c3c; text-align:center; font-weight:bold;'>Gagal narik data! Hubungkan internet atau cek GID.</p>"
    if df.empty:
        return "<p style='color:#f1c40f; text-align:center;'>Data kosong atau format G-Sheets belum sesuai.</p>"
    
    font_size = "13px" if is_mini else "16px"
    
    # CSS Custom (Rapat tanpa spasi awal biar gak nge-bug jadi code block)
    style = f"<style>.qoe-table{{width:100%;border-collapse:collapse;margin-bottom:15px;font-family:'Segoe UI',sans-serif;color:white;background:#0a0a2a;font-size:{font_size};}} .qoe-table th{{background-color:#00e5ff;color:black;padding:8px;border:1px solid #00e5ff;text-align:center;}} .qoe-table td{{padding:6px;border:1px solid #1e3799;text-align:center;}} .qoe-table tr:nth-child(even){{background-color:#112240;}} .qoe-table tr:hover{{background-color:#1a365d;}}</style>"
    
    # Render HTML (Mini table gak pake index nomor bawaan pandas)
    html_table = df.to_html(classes='qoe-table', border=0, index=False if is_mini else True)
    
    # JURUS SAKTI: Hapus semua enter dan tab spasi biar gak kerender jadi text abu-abu
    clean_html = html_table.replace('\n', '').replace('    ', '')
    
    return f"<div>{style}{clean_html}</div>"

# ==========================================
# TAMPILAN UTAMA
# ==========================================
st.set_page_config(page_title="Leaderboard Master OIM QoE", layout="wide")

st.markdown("<h1 style='text-align: center; color: #f1c40f; text-shadow: 0 0 10px #f1c40f; margin-bottom:0;'>🏆 MASTER LEADERBOARD OIM QOE 2026 🏆</h1><p style='text-align: center; color: #00e5ff; margin-top:0;'>Preliminary & Finalist Tracking System</p><hr style='border: 1px solid #333;'>", unsafe_allow_html=True)

# 1. LOAD DATA SAKTI
df_p = get_and_process_prelim(get_link(GID_PENYISIHAN))
t1_data, t1_name = get_team_detail_robust(get_link(GID_TEAM1), "TEAM 1") # Sesuaikan nama jurusan finalis lo
t2_data, t2_name = get_team_detail_robust(get_link(GID_TEAM2), "TEAM 2")
t3_data, t3_name = get_team_detail_robust(get_link(GID_TEAM3), "TEAM 3")
t4_data, t4_name = get_team_detail_robust(get_link(GID_TEAM4), "TEAM 4")

# 2. PROSES REKAP UTAMA FINAL (Nyari baris Game 1-4 secara pintar)
final_list = []
for d, name in [(t1_data, t1_name), (t2_data, t2_name), (t3_data, t3_name), (t4_data, t4_name)]:
    scores = []
    if d is not None and not d.empty:
        for g in ['Game 1', 'Game 2', 'Game 3', 'Game 4']:
            # Scan baris nyari kata 'Game 1', 'Game 2', dst tanpa peduli urutan baris di G-Sheets
            row_match = d[d['Game'].astype(str).str.strip().str.lower() == g.lower()]
            if not row_match.empty:
                scores.append(float(row_match['Total Tim'].values[0]))
            else:
                scores.append(0.0)
        final_list.append([name] + scores + [sum(scores)])
    else:
        final_list.append([name, 0.0, 0.0, 0.0, 0.0, 0.0])

df_f_summary = pd.DataFrame(final_list, columns=['Nama Tim', 'Game 1', 'Game 2', 'Game 3', 'Game 4', 'Total Score'])
df_f_summary = df_f_summary.sort_values(by='Total Score', ascending=False).reset_index(drop=True)
df_f_summary.index += 1

# ==========================================
# RENDER KE LAYAR
# ==========================================
col_left, col_right = st.columns(2)

with col_left:
    st.markdown("<h3 style='text-align: center; color: white;'>PRELIMINARY STANDINGS</h3>", unsafe_allow_html=True)
    st.markdown(render_table_html(df_p), unsafe_allow_html=True)

with col_right:
    st.markdown("<h3 style='text-align: center; color: #f1c40f;'>FINAL ROUND SUMMARY</h3>", unsafe_allow_html=True)
    st.markdown(render_table_html(df_f_summary), unsafe_allow_html=True)

st.markdown("<hr style='border: 1px solid #333;'><h2 style='text-align: center; color: #00e5ff;'>FINALISTS INDIVIDUAL PROGRESS</h2>", unsafe_allow_html=True)

# GRID 2x2 UNTUK DETAIL 4 TAB JURUSAN INDIVIDU
b1_c1, b1_c2 = st.columns(2)
b2_c1, b2_c2 = st.columns(2)

with b1_c1:
    st.markdown(f"<h4 style='text-align:center; color:#f1c40f; margin-bottom:5px;'>{t1_name}</h4>", unsafe_allow_html=True)
    st.markdown(render_table_html(t1_data, is_mini=True), unsafe_allow_html=True)

with b1_c2:
    st.markdown(f"<h4 style='text-align:center; color:#f1c40f; margin-bottom:5px;'>{t2_name}</h4>", unsafe_allow_html=True)
    st.markdown(render_table_html(t2_data, is_mini=True), unsafe_allow_html=True)

with b2_c1:
    st.markdown(f"<h4 style='text-align:center; color:#f1c40f; margin-bottom:5px;'>{t3_name}</h4>", unsafe_allow_html=True)
    st.markdown(render_table_html(t3_data, is_mini=True), unsafe_allow_html=True)

with b2_c2:
    st.markdown(f"<h4 style='text-align:center; color:#f1c40f; margin-bottom:5px;'>{t4_name}</h4>", unsafe_allow_html=True)
    st.markdown(render_table_html(t4_data, is_mini=True), unsafe_allow_html=True)

# Tombol Refresh Manual di paling bawah layar
st.markdown("<br>", unsafe_allow_html=True)
if st.button("🔄 REFRESH DATA LEADERBOARD", use_container_width=True):
    st.rerun()