import os
import pandas as pd
import plotly.express as px
from dash import Dash, dcc, html, Input, Output

DATA = os.path.join(os.path.dirname(__file__), "..", "notebooks", "dashboard_data")
route_hour = pd.read_csv(os.path.join(DATA, "route_hour.csv"))
routes = pd.read_csv(os.path.join(DATA, "routes.csv"))
hour_cong = pd.read_csv(os.path.join(DATA, "hour_congestion.csv"))
for d in (route_hour, routes):
    d["route_no"] = d["route_no"].astype(str)

order = ["Very smooth", "Smooth", "Mild congestion", "Heavy congestion"]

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
    dcc.Graph(id="hourly"),
])

@app.callback(Output("heatmap", "figure"), Output("routes_bar", "figure"), Output("hourly", "figure"),
              Input("min_n", "value"), Input("top_k", "value"))
def update(min_n, top_k):
    top = routes[routes["n"] >= min_n].nlargest(top_k, "avg_sri")
    hm = route_hour[route_hour["route_no"].isin(top["route_no"])]
    pivot = hm.pivot_table(index="route_no", columns="dep_hour", values="avg_sri").reindex(top["route_no"])
    pivot.columns = pivot.columns.astype(str)
    fig1 = px.imshow(pivot, color_continuous_scale="Reds", aspect="auto",
                     labels=dict(x="Departure hour", y="Route", color="Avg SRI"),
                     title="Congestion hotspots: average SRI by route and hour")
    fig2 = px.bar(top.sort_values("avg_sri"), x="avg_sri", y="route_no", orientation="h",
                  hover_data=["avg_speed", "heavy_share", "n"],
                  labels={"avg_sri": "Average SRI", "route_no": "Route"},
                  title="Route efficiency: most congested routes")
    fig3 = px.bar(hour_cong, x="dep_hour", y="count", color="Degree_of_congestion",
                  category_orders={"Degree_of_congestion": order}, barmode="stack",
                  labels={"dep_hour": "Departure hour", "count": "% of segments"},
                  title="Congestion level by departure hour")
    fig3.update_layout(barnorm="percent")
    return fig1, fig2, fig3

if __name__ == "__main__":
    app.run(debug=True, port=8050)