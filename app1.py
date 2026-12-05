import io
import streamlit as st
import pandas as pd
import plotly.express as px
from coating_physics import (
    COATING_SYSTEMS,
    compute_hull_areas,
    simulate_twin_state,
    compute_hydro_penalty
)
from lca_engine import calculate_5yr_coating_lca, compare_all_underwater_systems
from hull_3d import build_superyacht_3d_twin
from paint_calculator import calculate_detailed_paint_requirement

st.set_page_config(page_title="HullShield LCA-Twin", layout="wide")
st.title("🛥️ HullShield LCA-Twin: Süperyat Boya, Biofouling & LCA Dijital İkizi")
st.caption("Değiştirilebilir 3B Tekne Geometrisi • Biofouling Isı Haritası • Boya Sarfiyatı • ISO 14040 / EN 15804 LCA")

YACHT_PRESETS = {
    "Özel Boyut (Manuel Giriş)": None,
    "38m Sport / Semi-Displacement Yacht": {"loa": 38.0, "lwl": 34.5, "beam": 7.8, "draft": 2.1, "fb": 2.6, "cb": 0.48},
    "55m Displacement Superyacht": {"loa": 55.0, "lwl": 50.5, "beam": 9.8, "draft": 2.9, "fb": 3.4, "cb": 0.54},
    "85m Expedition / Explorer Superyacht": {"loa": 85.0, "lwl": 79.0, "beam": 13.8, "draft": 4.2, "fb": 4.8, "cb": 0.61},
}

with st.sidebar:
    st.header("1. Tekne Boyutları & Formu")
    preset_name = st.selectbox("Hazır Yat Sınıfı Ön Ayarı", list(YACHT_PRESETS.keys()), index=2)
    preset = YACHT_PRESETS[preset_name]

    loa_m = st.number_input("Tam Boy - LOA (m)", min_value=20.0, max_value=140.0, value=preset["loa"] if preset else 55.0, step=0.5)
    lwl_m = st.number_input("Su Hattı Boyu - LWL (m)", min_value=18.0, max_value=loa_m, value=min(loa_m, preset["lwl"] if preset else 50.5), step=0.5)
    beam_m = st.number_input("Genişlik - B (m)", min_value=5.0, max_value=22.0, value=preset["beam"] if preset else 9.8, step=0.1)
    draft_m = st.number_input("Draft - T (m)", min_value=1.2, max_value=7.5, value=preset["draft"] if preset else 2.9, step=0.1)
    freeboard_m = st.number_input("Borda Yüksekliği - Freeboard (m)", min_value=1.5, max_value=9.0, value=preset["fb"] if preset else 3.4, step=0.1)
    cb_coeff = st.slider("Blok Katsayısı (Cb)", 0.40, 0.72, preset["cb"] if preset else 0.54, 0.01)
    speed_knots = st.slider("Servis Hızı (knot)", 9.0, 24.0, 14.0, 0.5)

    st.header("2. Boya Sistemleri & Uygulama")
    uw_opts = [k for k, v in COATING_SYSTEMS.items() if v["category"] == "Underwater"]
    top_opts = [k for k, v in COATING_SYSTEMS.items() if v["category"] == "Topside"]
    uw_coating = st.selectbox("Su Altı (Antifouling)", uw_opts)
    top_coating = st.selectbox("Su Üstü (Topcoat)", top_opts)
    app_method = st.selectbox(
        "Tersane Uygulama Yöntemi",
        ["Airless Spray (Tersane - %28 Kayıp)", "Electrostatic Spray (Düşük Kayıp - %18)", "Roller / Brush (Lokal Rötuş - %10)"]
    )

    st.header("3. Operasyon & Çevre Akışı")
    days_elapsed = st.slider("Son Boya/Temizlikten Geçen Gün", 0, 730, 240, 15)
    idle_ratio = st.slider("Limanda Hareketsiz Kalma (%)", 20, 95, 80, 2) / 100.0
    sea_temp_c = st.slider("Deniz Suyu Sıcaklığı (°C)", 12.0, 30.0, 24.0, 0.5)
    uv_index = st.slider("UV İndeksi", 2.0, 11.0, 8.5, 0.5)

areas = compute_hull_areas(loa_m, lwl_m, beam_m, draft_m, freeboard_m, cb_coeff)
zones = simulate_twin_state(days_elapsed, idle_ratio, sea_temp_c, uv_index, uw_coating, top_coating)
clean_ks = COATING_SYSTEMS[uw_coating]["initial_ks_um"]
avg_uw_ks = (
    zones["Flat Bottom (Düz Karina)"]["ks_um"] +
    zones["Bilge & Prop Tunnel (Sintine / Pervane)"]["ks_um"] +
    zones["Boottop (Su Hattı Kuşağı)"]["ks_um"]
) / 3.0

hydro = compute_hydro_penalty(lwl_m, areas["underwater_m2"], speed_knots, avg_uw_ks, clean_ks)
lca = calculate_5yr_coating_lca(lwl_m, areas, speed_knots, idle_ratio, sea_temp_c, uv_index, uw_coating, top_coating)
df_comp = compare_all_underwater_systems(lwl_m, areas, speed_knots, idle_ratio, sea_temp_c, uv_index, top_coating)
df_paint, paint_sum = calculate_detailed_paint_requirement(areas, uw_coating, top_coating, app_method)

tab1, tab2, tab3, tab4 = st.tabs([
    "🌐 1. 3B Dijital İkiz & Isı Haritası",
    "🎨 2. Boya Sarfiyatı & Sipariş Hesabı",
    "♻️ 3. Boya Yaşam Döngüsü (LCA & VOC)",
    "📊 4. Senaryo Kıyaslama & Excel Raporu"
])

with tab1:
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Deplasman / Toplam Alan", f"{areas['displacement_ton']:,.0f} ton", f"Toplam Boya Alanı: {areas['total_m2']:,.0f} m²")
    k2.metric("Ort. Karina Pürüzlülüğü", f"{avg_uw_ks:.1f} µm", f"+{avg_uw_ks - clean_ks:.1f} µm kirlenme")
    k3.metric("Direnç Artışı", f"+%{hydro['drag_increase_pct']}", f"+{hydro['extra_power_kw']} kW şaft gücü")
    k4.metric("Yıllık Ekstra Yakıt", f"€{hydro['extra_cost_eur_yr']:,.0f}", f"+{hydro['extra_co2_ton_yr']} ton CO₂")

    c_left, c_right = st.columns([1.35, 1.0])
    with c_left:
        st.plotly_chart(
            build_superyacht_3d_twin(loa_m, lwl_m, beam_m, draft_m, freeboard_m, cb_coeff, zones),
            use_container_width=True
        )
    with c_right:
        st.subheader("Bölgesel Yüzey & Film Kalınlığı (DFT)")
        df_zones = pd.DataFrame([
            {
                "Bölge": k,
                "Pürüzlülük (µm)": round(v["ks_um"], 1),
                "Kalan DFT (µm)": v["dft_um"],
                "Parlaklık (GU)": round(v["gloss_gu"], 1)
            }
            for k, v in zones.items()
        ])
        st.dataframe(df_zones, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Katman Bazlı Tersane Boya Sarfiyatı ve Teneke Sipariş Listesi")
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Islak Yüzey (Su Altı)", f"{areas['underwater_m2']:,.1f} m²")
    p2.metric("Borda & Üst Bina (Su Üstü)", f"{areas['topside_m2']:,.1f} m²")
    p3.metric("Toplam Pratik Boya İhtiyacı", f"{paint_sum['total_practical_liters']:,.1f} L", f"%{paint_sum['loss_factor_pct']} sprey kaybı dahil")
    p4.metric("Sipariş Edilecek 20L Teneke", f"{paint_sum['total_20l_drums']} Adet", f"Tahmini Maliyet: €{paint_sum['total_paint_cost_eur']:,.0f}")

    st.dataframe(df_paint, use_container_width=True, hide_index=True)

with tab3:
    st.subheader("5 Yıllık Cradle-to-Grave (A1–C4) Çevresel Etki Dağılımı")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Toplam 5Y Karbon Ayak İzi", f"{lca['total_gwp_ton']} ton CO₂e")
    m2.metric("Toplam VOC Emisyonu", f"{lca['total_voc_kg']} kg VOC")
    m3.metric("Denizel Bakır/Biyosit Yükü", f"{lca['marine_copper_kg']} kg Cu")
    m4.metric("5Y Toplam Boya + Yakıt Kaybı", f"€{lca['total_5yr_cost_eur']:,.0f}")

    lca_breakdown = pd.DataFrame({
        "Yaşam Döngüsü Aşaması": [
            "A1–A3: Boya Üretimi & Hammadde",
            "A4–A5: Tersane Uygulama & VOC",
            "B1–B5: Kullanım (Biofouling Yakıt CO₂)",
            "C1–C4: Ömür Sonu Raspa & Bertaraf"
        ],
        "Emisyon (ton CO₂e)": [
            lca["gwp_a1_a3_ton"],
            lca["gwp_a4_a5_ton"],
            lca["gwp_b1_b5_ton"],
            lca["gwp_c1_c4_ton"]
        ]
    })
    st.plotly_chart(
        px.bar(lca_breakdown, x="Yaşam Döngüsü Aşaması", y="Emisyon (ton CO₂e)", color="Yaşam Döngüsü Aşaması", text_auto=True),
        use_container_width=True
    )

with tab4:
    st.subheader("Su Altı Boya Sistemleri 5 Yıllık LCA & Maliyet Matrisi")
    st.dataframe(df_comp, use_container_width=True, hide_index=True)

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_paint.to_excel(writer, sheet_name="Boya_Sarfiyat_Siparis", index=False)
        df_comp.to_excel(writer, sheet_name="LCA_Sistem_Karsilastirma", index=False)
        lca_breakdown.to_excel(writer, sheet_name="Secili_Sistem_A1_C4", index=False)
    st.download_button(
        label="📥 Boya Sarfiyat & ISO 14040 LCA Raporunu İndir (.xlsx)",
        data=buffer.getvalue(),
        file_name=f"HullShield_LCA_Report_{int(loa_m)}m.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
