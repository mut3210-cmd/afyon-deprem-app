import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
import time
from datetime import datetime

# --- SAYFA YAPILANDIRMASI ---
st.set_page_config(page_title="AKÜ Jeofizik Analiz Pro", layout="wide", page_icon="🌋")

# --- BAŞLIK VE İMZA ---
st.title("🛰️ AKÜ - Yer Altı Elektromanyetik Sinyal Analiz Sistemi")
st.markdown("**Proje Yöneticisi:** Cemil SOYAK Bölüm: Coğrafya")
st.markdown("---")

# --- SESSION STATE (HAFIZA) ---
# Verilerin sayfa yenilenince kaybolmaması için burayı kullanıyoruz
if 'log_data' not in st.session_state:
    st.session_state.log_data = []  # Log kayıtları burada tutulacak

if 'history' not in st.session_state:
    st.session_state.history = [200] * 30  # Grafik verisi

# --- YAN PANEL (KONTROL) ---
st.sidebar.header("🎛️ Kontrol Paneli")
mod = st.sidebar.radio("Sistem Modu", ["Manuel Test", "Canlı İzleme (Otomatik)"])

# Manuel veya Otomatik Veri Belirleme
if mod == "Manuel Test":
    nt_guncel = st.sidebar.slider("Manyetik Şiddet (nT)", 0, 1200, 200)
    st.sidebar.info("Test modundasınız. Değeri elle değiştirin.")
else:
    # Otomatik modda son veriyi al
    if len(st.session_state.history) > 0:
        nt_guncel = st.session_state.history[-1]
    else:
        nt_guncel = 200
    st.sidebar.success("📡 Sensör devrede (5sn döngü)")

# --- RİSK ANALİZ FONKSİYONU ---
def analiz_et(val):
    if val < 400:
        return "NORMAL", "green", "Stabil"
    elif 400 <= val < 750:
        return "ANOMALİ", "orange", "Sapma Var"
    else:
        return "KRİTİK RİSK", "red", "SİSMİK AKTİVİTE!"

durum, renk, mesaj = analiz_et(nt_guncel)

# --- ANA GÖSTERGELER (KPI) ---
k1, k2, k3 = st.columns(3)
k1.metric("Anlık Manyetik Alan", f"{nt_guncel} nT", delta_color="inverse")
k2.markdown(f"### Durum: :{renk}[{durum}]")
k3.info(f"Sistem Mesajı: {mesaj}")

# --- HARİTA VE GRAFİK ---
st.write("---")
col_map, col_chart = st.columns([1, 2])

with col_map:
    st.subheader("📍 İstasyon Konumu")
    view_state = pdk.ViewState(latitude=38.8175, longitude=30.5378, zoom=15.5, pitch=45)
    
    # Risk durumuna göre renk değişimi (RGB)
    color_code = [0, 255, 0, 160] # Yeşil
    if renk == "orange": color_code = [255, 165, 0, 160] # Turuncu
    if renk == "red": color_code = [255, 0, 0, 180] # Kırmızı

    layer = pdk.Layer(
        "ScatterplotLayer",
        data=pd.DataFrame({'lat': [38.8175], 'lon': [30.5378]}),
        get_position='[lon, lat]',
        get_color=color_code,
        get_radius=nt_guncel / 1.5, # Şiddet arttıkça daire büyür
        pickable=True
    )
    st.pydeck_chart(pdk.Deck(layers=[layer], initial_view_state=view_state))

with col_chart:
    st.subheader("📈 Sinyal Zaman Serisi")
    st.line_chart(st.session_state.history)

# --- VERİ TABLOSU VE RAPORLAMA (YENİ ÖZELLİK) ---
st.write("---")
st.subheader("📝 Veri Kayıt Günlüğü (Log)")

# Tabloyu oluşturma
if len(st.session_state.log_data) > 0:
    df_log = pd.DataFrame(st.session_state.log_data)
    # Tabloyu göster (En son veri en üstte olsun diye ters çeviriyoruz)
    st.dataframe(df_log.iloc[::-1], use_container_width=True, height=200)
    
    # İNDİRME BUTONU (CSV)
    csv = df_log.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Tüm Verileri Rapor Olarak İndir (CSV)",
        data=csv,
        file_name='aku_deprem_verileri.csv',
        mime='text/csv',
    )
else:
    st.info("Henüz veri girişi yapılmadı. Otomatik modu başlatın veya manuel veri değiştirin.")

# --- OTOMATİK DÖNGÜ VE VERİ KAYDI ---
if mod == "Canlı İzleme (Otomatik)":
    time.sleep(5) # 5 saniye bekleme
    
    # 1. Yeni Veri Üret
    yeni_deger = nt_guncel + np.random.randint(-50, 60)
    yeni_deger = max(100, min(1200, yeni_deger)) # Sınırları koru
    
    # %5 İhtimalle Deprem Simülasyonu
    if np.random.random() > 0.95:
        yeni_deger += 600
        st.toast("⚠️ DİKKAT: YÜKSEK ENERJİ BOŞALIMI!", icon="🔥")

    # 2. Listeleri Güncelle (Grafik için)
    st.session_state.history.append(yeni_deger)
    if len(st.session_state.history) > 40:
        st.session_state.history.pop(0)

    # 3. Log Kaydı Ekle (Tablo için)
    zaman_damgasi = datetime.now().strftime("%H:%M:%S")
    yeni_kayit = {
        "Zaman": zaman_damgasi,
        "Manyetik Güç (nT)": yeni_deger,
        "Durum": analiz_et(yeni_deger)[0]
    }
    st.session_state.log_data.append(yeni_kayit)

    # 4. Sayfayı Yenile
    st.rerun()

# Manuel modda ise sadece log kaydını butona basınca ekleyelim ki tablo boş kalmasın
elif mod == "Manuel Test" and st.button("Bu Ölçümü Kaydet"):
    zaman_damgasi = datetime.now().strftime("%H:%M:%S")
    yeni_kayit = {
        "Zaman": zaman_damgasi,
        "Manyetik Güç (nT)": nt_guncel,
        "Durum": durum
    }
    st.session_state.log_data.append(yeni_kayit)
    st.success("Ölçüm kayıt altına alındı!")
    time.sleep(1)
    st.rerun()