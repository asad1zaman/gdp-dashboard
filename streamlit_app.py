import math
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title='GDP Dashboard',
    page_icon=':earth_americas:',
    layout='wide',
    initial_sidebar_state='expanded',
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    .hero {
        background: linear-gradient(135deg, #0ea5e9 0%, #6366f1 50%, #8b5cf6 100%);
        border-radius: 18px;
        padding: 2.2rem 2.5rem;
        margin-bottom: 1.5rem;
        color: #ffffff;
    }
    .hero h1 {
        font-size: 2.2rem;
        font-weight: 800;
        margin: 0 0 0.4rem 0;
        color: #ffffff;
    }
    .hero p {
        font-size: 1.02rem;
        margin: 0;
        opacity: 0.92;
        max-width: 46rem;
    }
    .hero a {
        color: #fef08a;
        text-decoration: none;
        font-weight: 600;
    }

    div[data-testid="stMetric"] {
        background: rgba(99, 102, 241, 0.07);
        border: 1px solid rgba(99, 102, 241, 0.25);
        border-radius: 14px;
        padding: 1rem 1.2rem;
    }
    div[data-testid="stMetric"] label {
        font-weight: 600;
    }

    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.5rem;
    }
    .sidebar-title {
        font-size: 1.25rem;
        font-weight: 700;
        margin-bottom: 0.2rem;
    }
    .sidebar-caption {
        font-size: 0.85rem;
        opacity: 0.7;
        margin-bottom: 1rem;
    }

    .stTabs [data-baseweb="tab"] {
        font-weight: 600;
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


@st.cache_data
def get_gdp_data():
    """Load World Bank GDP data and reshape it into long format."""
    DATA_FILENAME = Path(__file__).parent / 'data/gdp_data.csv'
    raw_gdp_df = pd.read_csv(DATA_FILENAME)

    MIN_YEAR = 1960
    MAX_YEAR = 2022

    gdp_df = raw_gdp_df.melt(
        ['Country Code'],
        [str(x) for x in range(MIN_YEAR, MAX_YEAR + 1)],
        'Year',
        'GDP',
    )

    gdp_df['Year'] = pd.to_numeric(gdp_df['Year'])

    return gdp_df


def format_gdp(value):
    """Format a raw GDP value into a compact human-readable string."""
    if value is None or math.isnan(value):
        return 'n/a'
    if value >= 1e12:
        return f'${value / 1e12:,.2f}T'
    if value >= 1e9:
        return f'${value / 1e9:,.1f}B'
    return f'${value / 1e6:,.0f}M'


gdp_df = get_gdp_data()

min_year = int(gdp_df['Year'].min())
max_year = int(gdp_df['Year'].max())
countries = sorted(gdp_df['Country Code'].unique())

with st.sidebar:
    st.markdown('<div class="sidebar-title">🌎 GDP Dashboard</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-caption">World Bank Open Data explorer</div>', unsafe_allow_html=True)

    from_year, to_year = st.slider(
        'Year range',
        min_value=min_year,
        max_value=max_year,
        value=[min_year, max_year],
    )

    selected_countries = st.multiselect(
        'Countries',
        countries,
        ['DEU', 'FRA', 'GBR', 'BRA', 'MEX', 'JPN'],
    )

    st.divider()
    st.caption(
        'Data: [World Bank Open Data](https://data.worldbank.org/). '
        'Coverage ends in 2022 and some datapoints are missing.'
    )

st.markdown(
    """
    <div class="hero">
        <h1>🌎 Global GDP Dashboard</h1>
        <p>
            Explore GDP trends across countries and decades, powered by
            <a href="https://data.worldbank.org/" target="_blank">World Bank Open Data</a>.
            Pick a year range and countries from the sidebar to get started.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

if not selected_countries:
    st.info('Select at least one country from the sidebar to see the dashboard.', icon=':material/tune:')
    st.stop()

filtered_gdp_df = gdp_df[
    (gdp_df['Country Code'].isin(selected_countries))
    & (gdp_df['Year'] <= to_year)
    & (from_year <= gdp_df['Year'])
]

first_year = gdp_df[gdp_df['Year'] == from_year]
last_year = gdp_df[gdp_df['Year'] == to_year]

st.subheader(f'GDP in {to_year}', divider='violet')

metric_cols = st.columns(4)

for i, country in enumerate(selected_countries):
    col = metric_cols[i % len(metric_cols)]

    with col:
        first_gdp = first_year[first_year['Country Code'] == country]['GDP'].iat[0]
        last_gdp = last_year[last_year['Country Code'] == country]['GDP'].iat[0]

        if math.isnan(first_gdp) or math.isnan(last_gdp) or first_gdp == 0:
            growth = 'n/a'
            delta_color = 'off'
        else:
            growth = f'{last_gdp / first_gdp:,.2f}x since {from_year}'
            delta_color = 'normal'

        st.metric(
            label=f'{country} GDP',
            value=format_gdp(last_gdp),
            delta=growth,
            delta_color=delta_color,
        )

st.write('')

tab_trend, tab_compare, tab_data = st.tabs(
    [':material/show_chart: Trends', ':material/bar_chart: Comparison', ':material/table: Data']
)

with tab_trend:
    fig = px.line(
        filtered_gdp_df,
        x='Year',
        y='GDP',
        color='Country Code',
        markers=False,
        template='plotly_white',
        color_discrete_sequence=px.colors.qualitative.Bold,
    )
    fig.update_layout(
        height=460,
        margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation='h', yanchor='bottom', y=1.02, x=0),
        hovermode='x unified',
        yaxis_title='GDP (current US$)',
    )
    st.plotly_chart(fig, use_container_width=True)

with tab_compare:
    latest = filtered_gdp_df[filtered_gdp_df['Year'] == to_year].dropna(subset=['GDP'])
    latest = latest.sort_values('GDP', ascending=True)

    bar_fig = px.bar(
        latest,
        x='GDP',
        y='Country Code',
        orientation='h',
        color='Country Code',
        template='plotly_white',
        color_discrete_sequence=px.colors.qualitative.Bold,
    )
    bar_fig.update_layout(
        height=420,
        margin=dict(l=10, r=10, t=30, b=10),
        showlegend=False,
        xaxis_title=f'GDP in {to_year} (current US$)',
        yaxis_title='',
    )
    st.plotly_chart(bar_fig, use_container_width=True)

with tab_data:
    table_df = filtered_gdp_df.sort_values(['Country Code', 'Year']).reset_index(drop=True)
    st.dataframe(
        table_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            'GDP': st.column_config.NumberColumn('GDP (US$)', format='%.0f'),
        },
    )
    st.download_button(
        ':material/download: Download CSV',
        table_df.to_csv(index=False).encode('utf-8'),
        file_name=f'gdp_{from_year}_{to_year}.csv',
        mime='text/csv',
    )
