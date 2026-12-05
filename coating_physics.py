import numpy as np

COATING_SYSTEMS = {
    "Silicone Foul-Release (Biyositsiz / Düşük VOC)": {
        "category": "Underwater",
        "initial_ks_um": 35.0,
        "fouling_rate": 0.42,
        "dft_um": 300.0,
        "dft_erosion_um_yr": 4.0,
        "solid_volume_pct": 82.0,
        "voc_g_per_l": 165.0,
        "biocide_copper_g_m2": 0.0,
        "gwp_a1_a3_kg_co2_per_l": 3.1,
        "cost_per_m2_eur": 88.0,
        "service_life_yr": 5.0
    },
    "Self-Polishing Copolymer (SPC - Bakır Bazlı)": {
        "category": "Underwater",
        "initial_ks_um": 75.0,
        "fouling_rate": 0.68,
        "dft_um": 350.0,
        "dft_erosion_um_yr": 48.0,
        "solid_volume_pct": 60.0,
        "voc_g_per_l": 345.0,
        "biocide_copper_g_m2": 145.0,
        "gwp_a1_a3_kg_co2_per_l": 4.4,
        "cost_per_m2_eur": 64.0,
        "service_life_yr": 3.0
    },
    "Hard Epoxy Antifouling (Geleneksel Solventli)": {
        "category": "Underwater",
        "initial_ks_um": 92.0,
        "fouling_rate": 1.15,
        "dft_um": 280.0,
        "dft_erosion_um_yr": 12.0,
        "solid_volume_pct": 55.0,
        "voc_g_per_l": 410.0,
        "biocide_copper_g_m2": 190.0,
        "gwp_a1_a3_kg_co2_per_l": 4.9,
        "cost_per_m2_eur": 52.0,
        "service_life_yr": 2.0
    },
    "High-Solid Polyurethane Topcoat (Üstyapı)": {
        "category": "Topside",
        "initial_ks_um": 12.0,
        "fouling_rate": 0.08,
        "dft_um": 140.0,
        "dft_erosion_um_yr": 3.5,
        "solid_volume_pct": 72.0,
        "voc_g_per_l": 250.0,
        "biocide_copper_g_m2": 0.0,
        "gwp_a1_a3_kg_co2_per_l": 3.8,
        "cost_per_m2_eur": 115.0,
        "service_life_yr": 6.0
    },
    "Conventional Solventborne Topcoat (Üstyapı)": {
        "category": "Topside",
        "initial_ks_um": 15.0,
        "fouling_rate": 0.12,
        "dft_um": 120.0,
        "dft_erosion_um_yr": 6.0,
        "solid_volume_pct": 52.0,
        "voc_g_per_l": 430.0,
        "biocide_copper_g_m2": 0.0,
        "gwp_a1_a3_kg_co2_per_l": 4.7,
        "cost_per_m2_eur": 85.0,
        "service_life_yr": 4.0
    }
}


def compute_hull_areas(
    loa_m: float,
    lwl_m: float,
    beam_m: float,
    draft_m: float,
    freeboard_m: float,
    cb_coeff: float = 0.54
) -> dict:
    """Değiştirilebilir tekne boyutlarına göre su altı (WSA), boottop, borda ve üstyapı alanlarını hesaplar."""
    wsa_m2 = lwl_m * (2.0 * draft_m + beam_m) * np.sqrt(cb_coeff) * 0.92
    boottop_m2 = 2.0 * lwl_m * 0.65
    hull_topside_m2 = 2.0 * loa_m * freeboard_m * 0.94
    superstructure_m2 = (loa_m * 0.52) * (beam_m * 0.72) * 1.45

    return {
        "underwater_m2": round(wsa_m2, 1),
        "boottop_m2": round(boottop_m2, 1),
        "hull_topside_m2": round(hull_topside_m2, 1),
        "superstructure_m2": round(superstructure_m2, 1),
        "topside_m2": round(hull_topside_m2 + superstructure_m2, 1),
        "total_m2": round(wsa_m2 + boottop_m2 + hull_topside_m2 + superstructure_m2, 1),
        "displacement_ton": round(lwl_m * beam_m * draft_m * cb_coeff * 1.025, 1)
    }


def simulate_twin_state(
    days_elapsed: int,
    idle_ratio: float,
    sea_temp_c: float,
    uv_index: float,
    uw_coating: str,
    top_coating: str
) -> dict:
    """Bölgelere göre pürüzlülük (ks), parlaklık (GU) ve kalan film kalınlığını (DFT) hesaplar."""
    uw = COATING_SYSTEMS[uw_coating]
    top = COATING_SYSTEMS[top_coating]

    years = days_elapsed / 365.0
    temp_factor = np.clip((sea_temp_c - 10.0) / 15.0, 0.5, 2.2)
    idle_mult = 0.6 + (idle_ratio * 1.8)
    growth = (days_elapsed / 30.0) * temp_factor * idle_mult

    uw_rem_dft = max(20.0, uw["dft_um"] - (uw["dft_erosion_um_yr"] * years))
    top_rem_dft = max(20.0, top["dft_um"] - (top["dft_erosion_um_yr"] * years))

    return {
        "Flat Bottom (Düz Karina)": {
            "ks_um": uw["initial_ks_um"] + 18.0 * growth * uw["fouling_rate"],
            "gloss_gu": 100.0,
            "dft_um": round(uw_rem_dft, 1)
        },
        "Bilge & Prop Tunnel (Sintine / Pervane)": {
            "ks_um": uw["initial_ks_um"] + 25.0 * growth * uw["fouling_rate"],
            "gloss_gu": 100.0,
            "dft_um": round(uw_rem_dft * 0.95, 1)
        },
        "Boottop (Su Hattı Kuşağı)": {
            "ks_um": uw["initial_ks_um"] + 33.0 * growth * uw["fouling_rate"] * (uv_index / 7.0),
            "gloss_gu": max(40.0, 95.0 - days_elapsed * 0.04 * (uv_index / 6.0)),
            "dft_um": round(uw_rem_dft * 0.92, 1)
        },
        "Hull Topsides (Borda Üst Yapı)": {
            "ks_um": top["initial_ks_um"] + days_elapsed * 0.015,
            "gloss_gu": max(52.0, 98.0 - days_elapsed * 0.025 * (uv_index / 6.0) * (top["voc_g_per_l"] / 300.0)),
            "dft_um": round(top_rem_dft, 1)
        },
        "Superstructure & Mast (Üst Güverte / Direk)": {
            "ks_um": top["initial_ks_um"] + days_elapsed * 0.022,
            "gloss_gu": max(48.0, 98.0 - days_elapsed * 0.035 * (uv_index / 6.0) * (top["voc_g_per_l"] / 300.0)),
            "dft_um": round(top_rem_dft * 0.96, 1)
        }
    }


def compute_hydro_penalty(
    lwl_m: float,
    wsa_m2: float,
    speed_knots: float,
    ks_current_um: float,
    ks_clean_um: float,
    annual_cruising_hours: int = 850,
    fuel_price_eur: float = 840.0
) -> dict:
    """ITTC-1957 & Townsin yaklaşımıyla ekstra direnç, yakıt ve CO2 kaybını hesaplar."""
    rho = 1025.0
    nu = 1.188e-6
    v_ms = speed_knots * 0.514444
    re = (v_ms * lwl_m) / nu
    cf_smooth = 0.075 / ((np.log10(re) - 2.0) ** 2)

    def dcf(ks_um: float) -> float:
        term = (105.0 * (((ks_um * 1e-6) / lwl_m) ** (1.0 / 3.0))) - 0.64
        return max(0.0, 44.0 * term * (re ** (-1.0 / 3.0)) * 1e-3)

    cf_tot_clean = (cf_smooth + dcf(ks_clean_um)) / 0.65
    cf_tot_dirty = (cf_smooth + dcf(ks_current_um)) / 0.65

    rt_clean = 0.5 * rho * (v_ms ** 2) * wsa_m2 * cf_tot_clean / 1000.0
    rt_dirty = 0.5 * rho * (v_ms ** 2) * wsa_m2 * cf_tot_dirty / 1000.0

    eta_d = 0.62
    ps_clean = (rt_clean * v_ms) / eta_d
    ps_dirty = (rt_dirty * v_ms) / eta_d

    extra_kw = max(0.0, ps_dirty - ps_clean)
    extra_fuel_ton = extra_kw * annual_cruising_hours * 195e-6
    extra_cost_eur = extra_fuel_ton * fuel_price_eur
    extra_co2_ton = extra_fuel_ton * 3.206

    return {
        "drag_increase_pct": round(((rt_dirty - rt_clean) / rt_clean) * 100.0, 2),
        "extra_power_kw": round(extra_kw, 1),
        "extra_fuel_ton_yr": round(extra_fuel_ton, 2),
        "extra_cost_eur_yr": round(extra_cost_eur, 0),
        "extra_co2_ton_yr": round(extra_co2_ton, 2)
    }
