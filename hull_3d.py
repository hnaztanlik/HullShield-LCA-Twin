import numpy as np
import plotly.graph_objects as go


def build_superyacht_3d_twin(
    loa_m: float,
    lwl_m: float,
    beam_m: float,
    draft_m: float,
    freeboard_m: float,
    cb_coeff: float,
    zones: dict
) -> go.Figure:
    """Kullanıcının değiştirdiği boyutlara göre 3B süperyat gövdesi ve biofouling ısı haritası üretir."""
    nx, nz = 95, 48
    x = np.linspace(-loa_m / 2, loa_m / 2, nx)
    z = np.linspace(-draft_m, freeboard_m, nz)
    X, Z = np.meshgrid(x, z)

    x_norm = (X + loa_m / 2) / loa_m
    fullness = np.clip(1.15 - cb_coeff, 0.45, 0.85)
    long_env = (np.sin(np.pi * (x_norm ** fullness)) ** (0.95 - 0.35 * cb_coeff)) * (
        1.0 - 0.16 * np.exp(-((x_norm - 0.0) / 0.07) ** 2)
    )
    z_norm = (Z + draft_m) / (draft_m + freeboard_m)
    vert_flare = 0.40 + 0.60 * (z_norm ** 0.50)

    Y_port = (beam_m / 2.0) * long_env * vert_flare
    Y_stbd = -Y_port

    base_flat = zones["Flat Bottom (Düz Karina)"]["ks_um"]
    base_bilge = zones["Bilge & Prop Tunnel (Sintine / Pervane)"]["ks_um"]
    base_boot = zones["Boottop (Su Hattı Kuşağı)"]["ks_um"]
    base_top = zones["Hull Topsides (Borda Üst Yapı)"]["ks_um"]

    intensity = np.zeros_like(Z)
    for i in range(nz):
        for j in range(nx):
            zv, xv = Z[i, j], x_norm[i, j]
            aft_hotspot = 1.24 * np.exp(-((xv - 0.14) / 0.08) ** 2)
            bow_hotspot = 1.18 * np.exp(-((xv - 0.85) / 0.05) ** 2)
            sun_patch = 1.0 + 0.08 * np.sin(xv * 6.0 * np.pi)

            if zv < -draft_m * 0.42:
                val = base_bilge if xv < 0.25 else base_flat
                intensity[i, j] = val * max(1.0, aft_hotspot, bow_hotspot)
            elif -draft_m * 0.42 <= zv <= draft_m * 0.14:
                intensity[i, j] = base_boot * sun_patch
            else:
                intensity[i, j] = base_top

    fig = go.Figure()

    for side, Y_side, bar in [("İskele Gövde", Y_port, True), ("Sancak Gövde", Y_stbd, False)]:
        fig.add_trace(go.Surface(
            x=X, y=Y_side, z=Z,
            surfacecolor=intensity,
            colorscale="Turbo", cmin=15, cmax=260,
            showscale=bar,
            colorbar=dict(title="Biofouling ks (µm)", thickness=15, x=1.02),
            name=side,
            hovertemplate=(
                "Boyuna X: %{x:.1f} m<br>"
                "Düşey Z: %{z:.2f} m<br>"
                "Pürüzlülük: %{surfacecolor:.1f} µm<extra></extra>"
            )
        ))

    super_h = max(2.2, loa_m * 0.065)
    sx = np.linspace(-loa_m * 0.34, loa_m * 0.20, 40)
    sz = np.linspace(freeboard_m, freeboard_m + super_h, 18)
    SX, SZ = np.meshgrid(sx, sz)
    sx_norm = (SX - sx.min()) / (sx.max() - sx.min())
    sz_norm = (SZ - sz.min()) / (sz.max() - sz.min())
    SY_port = (beam_m * 0.38) * (np.sin(np.pi * (sx_norm ** 0.8)) ** 0.6) * (1.0 - 0.32 * sz_norm)
    super_ks = np.full_like(SZ, zones["Superstructure & Mast (Üst Güverte / Direk)"]["ks_um"])

    for side, SY_side in [("Üst Bina İskele", SY_port), ("Üst Bina Sancak", -SY_port)]:
        fig.add_trace(go.Surface(
            x=SX, y=SY_side, z=SZ,
            surfacecolor=super_ks,
            colorscale="Turbo", cmin=15, cmax=260,
            showscale=False, opacity=0.92, name=side
        ))

    wl_z_norm = draft_m / (draft_m + freeboard_m)
    y_wl = (beam_m / 2.0) * long_env[0, :] * (0.40 + 0.60 * (wl_z_norm ** 0.50))
    for sign, lbl in [(1, "Dizayn Su Hattı (DWL)"), (-1, None)]:
        fig.add_trace(go.Scatter3d(
            x=x, y=sign * y_wl * 1.01, z=np.zeros_like(x),
            mode="lines", line=dict(color="#00F5D4", width=5),
            name=lbl, showlegend=(lbl is not None)
        ))

    for side_sign, lbl in [(1, "Pervane & Dümen"), (-1, None)]:
        py = side_sign * (beam_m * 0.16)
        px = -lwl_m * 0.42
        pz = -draft_m * 0.72
        fig.add_trace(go.Scatter3d(
            x=[px, px - 1.8], y=[py, py], z=[pz, pz + 0.2],
            mode="markers+lines",
            marker=dict(size=7, color="#FF0055"),
            line=dict(color="#FF0055", width=6),
            name=lbl, showlegend=(lbl is not None)
        ))

    fig.update_layout(
        title=f"HullShield 3B Dijital İkiz ({loa_m:.1f}m LOA × {beam_m:.1f}m B × {draft_m:.1f}m T)",
        scene=dict(
            xaxis_title="LOA Ekseni X (m)", yaxis_title="Genişlik Y (m)", zaxis_title="Yükseklik Z (m)",
            aspectmode="data",
            camera=dict(eye=dict(x=1.45, y=1.35, z=0.55))
        ),
        margin=dict(l=0, r=0, t=42, b=0),
        height=510
    )
    return fig
