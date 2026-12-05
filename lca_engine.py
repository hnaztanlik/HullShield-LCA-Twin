import pandas as pd
from coating_physics import COATING_SYSTEMS, simulate_twin_state, compute_hydro_penalty


def calculate_5yr_coating_lca(
    lwl_m: float,
    areas: dict,
    speed_knots: float,
    idle_ratio: float,
    sea_temp_c: float,
    uv_index: float,
    uw_coating: str,
    top_coating: str,
    transfer_efficiency: float = 0.72
) -> dict:
    """5 yıllık (60 ay) Cradle-to-Grave (A1-C4) Boya Yaşam Döngüsü Değerlendirmesi."""
    uw = COATING_SYSTEMS[uw_coating]
    top = COATING_SYSTEMS[top_coating]

    horizon_yr = 5.0
    uw_recoats = max(1.0, horizon_yr / uw["service_life_yr"])
    top_recoats = max(1.0, horizon_yr / top["service_life_yr"])

    uw_liters_per_app = (areas["underwater_m2"] * uw["dft_um"]) / (10.0 * uw["solid_volume_pct"] * transfer_efficiency)
    top_liters_per_app = (areas["topside_m2"] * top["dft_um"]) / (10.0 * top["solid_volume_pct"] * transfer_efficiency)

    tot_uw_liters = uw_liters_per_app * uw_recoats
    tot_top_liters = top_liters_per_app * top_recoats

    gwp_a1_a3_ton = (
        (tot_uw_liters * uw["gwp_a1_a3_kg_co2_per_l"]) +
        (tot_top_liters * top["gwp_a1_a3_kg_co2_per_l"])
    ) / 1000.0

    total_voc_kg = (
        (tot_uw_liters * uw["voc_g_per_l"]) +
        (tot_top_liters * top["voc_g_per_l"])
    ) / 1000.0
    gwp_a4_a5_ton = ((tot_uw_liters + tot_top_liters) * 0.45) / 1000.0

    mid_zones = simulate_twin_state(365, idle_ratio, sea_temp_c, uv_index, uw_coating, top_coating)
    avg_ks = (
        mid_zones["Flat Bottom (Düz Karina)"]["ks_um"] +
        mid_zones["Bilge & Prop Tunnel (Sintine / Pervane)"]["ks_um"] +
        mid_zones["Boottop (Su Hattı Kuşağı)"]["ks_um"]
    ) / 3.0
    hydro_yr = compute_hydro_penalty(lwl_m, areas["underwater_m2"], speed_knots, avg_ks, uw["initial_ks_um"])
    gwp_b1_b5_ton = hydro_yr["extra_co2_ton_yr"] * horizon_yr

    marine_copper_kg = (areas["underwater_m2"] * uw["biocide_copper_g_m2"] * uw_recoats) / 1000.0
    gwp_c1_c4_ton = ((areas["underwater_m2"] * uw_recoats + areas["topside_m2"] * top_recoats) * 0.85) / 1000.0

    total_gwp_ton = gwp_a1_a3_ton + gwp_a4_a5_ton + gwp_b1_b5_ton + gwp_c1_c4_ton

    app_cost_eur = (
        areas["underwater_m2"] * uw["cost_per_m2_eur"] * uw_recoats +
        areas["topside_m2"] * top["cost_per_m2_eur"] * top_recoats
    )
    fuel_penalty_5yr_eur = hydro_yr["extra_cost_eur_yr"] * horizon_yr

    return {
        "uw_recoats_5yr": round(uw_recoats, 1),
        "total_paint_liters": round(tot_uw_liters + tot_top_liters, 0),
        "total_voc_kg": round(total_voc_kg, 1),
        "marine_copper_kg": round(marine_copper_kg, 1),
        "gwp_a1_a3_ton": round(gwp_a1_a3_ton, 2),
        "gwp_a4_a5_ton": round(gwp_a4_a5_ton, 2),
        "gwp_b1_b5_ton": round(gwp_b1_b5_ton, 2),
        "gwp_c1_c4_ton": round(gwp_c1_c4_ton, 2),
        "total_gwp_ton": round(total_gwp_ton, 2),
        "app_cost_5yr_eur": round(app_cost_eur, 0),
        "fuel_penalty_5yr_eur": round(fuel_penalty_5yr_eur, 0),
        "total_5yr_cost_eur": round(app_cost_eur + fuel_penalty_5yr_eur, 0)
    }


def compare_all_underwater_systems(
    lwl_m: float,
    areas: dict,
    speed_knots: float,
    idle_ratio: float,
    sea_temp_c: float,
    uv_index: float,
    top_coating: str
) -> pd.DataFrame:
    """Tüm su altı boya sistemlerini 5 yıllık LCA ve maliyet açısından karşılaştırır."""
    rows = []
    for name, spec in COATING_SYSTEMS.items():
        if spec["category"] != "Underwater":
            continue
        res = calculate_5yr_coating_lca(
            lwl_m, areas, speed_knots, idle_ratio, sea_temp_c, uv_index, name, top_coating
        )
        rows.append({
            "Su Altı Boya Sistemi": name,
            "5 Yıllık Havuzlama": res["uw_recoats_5yr"],
            "Toplam VOC (kg)": res["total_voc_kg"],
            "Denize Bakır Salınımı (kg)": res["marine_copper_kg"],
            "A1-A3 Üretim (t CO₂e)": res["gwp_a1_a3_ton"],
            "B1-B5 Yakıt Kaybı (t CO₂e)": res["gwp_b1_b5_ton"],
            "Toplam 5Y GWP (t CO₂e)": res["total_gwp_ton"],
            "5Y Toplam Maliyet (€)": res["total_5yr_cost_eur"]
        })
    return pd.DataFrame(rows)
