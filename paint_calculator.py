import math
import pandas as pd
from coating_physics import COATING_SYSTEMS


def calculate_detailed_paint_requirement(
    areas: dict,
    uw_coating: str,
    top_coating: str,
    application_method: str = "Airless Spray (Tersane - %28 Kayıp)",
    surface_roughness_allowance_um: float = 35.0
) -> tuple[pd.DataFrame, dict]:
    """Katman bazlı teorik/pratik boya miktarı (Litre), teneke adedi ve maliyeti hesaplar."""
    loss_map = {
        "Airless Spray (Tersane - %28 Kayıp)": 0.28,
        "Electrostatic Spray (Düşük Kayıp - %18)": 0.18,
        "Roller / Brush (Lokal Rötuş - %10)": 0.10
    }
    loss_factor = loss_map.get(application_method, 0.28)
    uw = COATING_SYSTEMS[uw_coating]
    top = COATING_SYSTEMS[top_coating]

    layers = [
        {
            "Bölge": "Su Altı Karina",
            "Katman": "1. Kat: Anti-Corrosive Epoxy Primer",
            "Alan (m²)": areas["underwater_m2"],
            "Hedef DFT (µm)": 150.0,
            "Katı Madde (%)": 72.0,
            "Birim Fiyat (€/L)": 24.0
        },
        {
            "Bölge": "Su Altı Karina",
            "Katman": "2. Kat: Silicone/Epoxy Tie-Coat",
            "Alan (m²)": areas["underwater_m2"],
            "Hedef DFT (µm)": 100.0,
            "Katı Madde (%)": 68.0,
            "Birim Fiyat (€/L)": 32.0
        },
        {
            "Bölge": "Su Altı Karina",
            "Katman": f"3. Kat: {uw_coating}",
            "Alan (m²)": areas["underwater_m2"],
            "Hedef DFT (µm)": uw["dft_um"],
            "Katı Madde (%)": uw["solid_volume_pct"],
            "Birim Fiyat (€/L)": round(uw["cost_per_m2_eur"] * 0.65, 1)
        },
        {
            "Bölge": "Su Üstü Borda & Üst Yapı",
            "Katman": "1. Kat: High-Build Epoxy Primer + Fairing Sealer",
            "Alan (m²)": areas["topside_m2"],
            "Hedef DFT (µm)": 120.0,
            "Katı Madde (%)": 70.0,
            "Birim Fiyat (€/L)": 28.0
        },
        {
            "Bölge": "Su Üstü Borda & Üst Yapı",
            "Katman": f"2. Kat: {top_coating}",
            "Alan (m²)": areas["topside_m2"],
            "Hedef DFT (µm)": top["dft_um"],
            "Katı Madde (%)": top["solid_volume_pct"],
            "Birim Fiyat (€/L)": round(top["cost_per_m2_eur"] * 0.85, 1)
        }
    ]

    rows = []
    tot_liters = 0.0
    tot_cost = 0.0
    tot_20l_drums = 0

    for item in layers:
        effective_dft = item["Hedef DFT (µm)"] + (surface_roughness_allowance_um * 0.5)
        theo_liters = (item["Alan (m²)"] * effective_dft) / (10.0 * item["Katı Madde (%)"])
        practical_liters = theo_liters / (1.0 - loss_factor)

        drums_20l = math.ceil(practical_liters / 20.0)
        layer_cost = practical_liters * item["Birim Fiyat (€/L)"]

        tot_liters += practical_liters
        tot_cost += layer_cost
        tot_20l_drums += drums_20l

        rows.append({
            "Bölge": item["Bölge"],
            "Boya Katmanı": item["Katman"],
            "Alan (m²)": item["Alan (m²)"],
            "Hedef DFT (µm)": int(item["Hedef DFT (µm)"]),
            "Teorik Sarfiyat (L)": round(theo_liters, 1),
            "Pratik Sipariş (L)": round(practical_liters, 1),
            "20L Teneke Adedi": drums_20l,
            "Tahmini Maliyet (€)": round(layer_cost, 0)
        })

    summary = {
        "total_practical_liters": round(tot_liters, 1),
        "total_20l_drums": tot_20l_drums,
        "total_paint_cost_eur": round(tot_cost, 0),
        "loss_factor_pct": int(loss_factor * 100)
    }
    return pd.DataFrame(rows), summary
