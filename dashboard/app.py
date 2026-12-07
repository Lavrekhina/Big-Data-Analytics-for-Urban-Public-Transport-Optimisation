"""TerraFlow bus congestion dashboard (Dash only, no Plotly imports).

Figures are built as plain Dash figure dictionaries, so the app uses only the
libraries permitted by the brief (Dash and pandas).
Run from the project root:  python dashboard/app.py  ->  http://127.0.0.1:8050
"""
import os

import pandas as pd
from dash import Dash, dcc, html, Input, Output

DATA = os.path.join(os.path.dirname(__file__), "..", "notebooks", "dashboard_data")
route_hour = pd.read_csv(os.path.join(DATA, "route_hour.csv"))
routes = pd.read_csv(os.path.join(DATA, "routes.csv"))
hour_cong = pd.read_csv(os.path.join(DATA, "hour_congestion.csv"))
for d in (route_hour, routes):
    d["route_no"] = d["route_no"].astype(str)

ORDER = ["Very smooth", "Smooth", "Mild congestion", "Heavy congestion"]
COLOURS = {"Very smooth": "#1a9850", "Smooth": "#91cf60",
           "Mild congestion": "#fc8d59", "Heavy congestion": "#d73027"}


def heatmap_figure(top):
    hm = route_hour[route_hour["route_no"].isin(top["route_no"])]
    pivot = (hm.pivot_table(index="route_no", columns="dep_hour", values="median_sri")
               .reindex(top["route_no"]))
    z = pivot.astype(object).where(pivot.notna(), None).values.tolist()
    return {
        "data": [{
            "type": "heatmap", "z": z,
            "x": [str(c) for c in pivot.columns], "y": list(pivot.index),
            "colorscale": "Reds", "colorbar": {"title": {"text": "Median SRI"}},
            "hovertemplate": "Route %{y}<br>Hour %{x}:00<br>Median SRI %{z:.2f}<extra></extra>",
        }],
        "layout": {
            "title": {"text": "Congestion hotspots: median SRI by route and hour"},
            "xaxis": {"title": {"text": "Departure hour"}, "type": "category"},
            "yaxis": {"title": {"text": "Route"}, "type": "category", "autorange": "reversed"},
            "height": 500,
        },
    }


def routes_figure(top):
    t = top.sort_values("median_sri")
    return {
        "data": [{
            "type": "bar", "orientation": "h",
            "x": t["median_sri"].round(2).tolist(), "y": t["route_no"].tolist(),
            "customdata": t[["avg_speed", "heavy_share", "n"]].round(3).values.tolist(),
            "hovertemplate": ("Route %{y}<br>Median SRI %{x:.2f}<br>Avg speed %{customdata[0]:.1f} km/h"
                              "<br>Heavy congestion %{customdata[1]:.1%}<br>Segments %{customdata[2]}"
                              "<extra></extra>"),
            "marker": {"color": "#d73027"},
        }],
        "layout": {
            "title": {"text": "Route efficiency: most congested routes"},
            "xaxis": {"title": {"text": "Median SRI (higher = more congested)"}},
            "yaxis": {"title": {"text": "Route"}, "type": "category"},
            "height": 500,
        },
    }


def hourly_figure():
    traces = []
    for cls in ORDER:
        sub = hour_cong[hour_cong["Degree_of_congestion"] == cls].sort_values("dep_hour")
        traces.append({
            "type": "bar", "name": cls,
            "x": sub["dep_hour"].tolist(), "y": sub["count"].tolist(),
            "marker": {"color": COLOURS[cls]},
        })
    return {
        "data": traces,
        "layout": {
            "title": {"text": "Congestion level by departure hour"},
            "barmode": "stack", "barnorm": "percent",
            "xaxis": {"title": {"text": "Departure hour"}, "dtick": 1},
            "yaxis": {"title": {"text": "% of segments"}},
            "height": 450,
        },
    }


app = Dash(__name__)
app.title = "TerraFlow congestion dashboard"
app.layout = html.Div(style={"fontFamily": "sans-serif", "margin": "20px"}, children=[
    html.H2("TerraFlow bus congestion dashboard"),
    html.Label("Minimum segments per route"),
    dcc.Slider(id="min_n", min=50, max=500, step=50, value=100),
    html.Label("Number of routes to show"),
    dcc.Slider(id="top_k", min=5, max=30, step=5, value=15),
    dcc.Graph(id="heatmap"),
    dcc.Graph(id="routes_bar"),
    dcc.Graph(id="hourly", figure=hourly_figure()),
])


@app.callback(Output("heatmap", "figure"), Output("routes_bar", "figure"),
              Input("min_n", "value"), Input("top_k", "value"))
def update(min_n, top_k):
    top = routes[routes["n"] >= min_n].nlargest(top_k, "median_sri")
    return heatmap_figure(top), routes_figure(top)


if __name__ == "__main__":
    app.run(debug=False, port=8050)
