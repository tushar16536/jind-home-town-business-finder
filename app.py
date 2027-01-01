
import streamlit as st
import pandas as pd
import requests
import pydeck as pdk

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Jind Business Finder",
    page_icon="📍",
    layout="wide"
)

# --------------------------------------------------
# LIGHT DASHBOARD DESIGN
# --------------------------------------------------

st.markdown("""
<style>
.stApp {
    background-color: #f5f7fb;
    color: #172033;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

h1, h2, h3 {
    color: #172033;
}

.dashboard-card {
    background: white;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #e5e9f0;
    margin-bottom: 15px;
}

.metric-label {
    color: #667085;
    font-size: 14px;
}

.metric-value {
    font-size: 28px;
    font-weight: 700;
    color: #172033;
}

.small-note {
    color: #667085;
    font-size: 13px;
}

section[data-testid="stSidebar"] {
    background-color: #ffffff;
    border-right: 1px solid #e5e9f0;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("Jind Home Town Business Finder")
st.write(
    "A business discovery dashboard to find, organise and analyse "
    "local businesses in Jind, Haryana."
)

st.markdown("---")

# --------------------------------------------------
# GOOGLE PLACES API SETTINGS
# --------------------------------------------------

API_URL = "https://places.googleapis.com/v1/places:searchText"

CATEGORIES = [
    "Restaurants",
    "Hotels",
    "Hospitals",
    "Clinics",
    "Salons",
    "Gyms",
    "Clothing Stores",
    "Electronics Shops",
    "Furniture Stores",
    "Real Estate Agencies",
    "Coaching Centres",
    "Schools",
    "Cafes",
    "Bakeries",
    "Automobile Dealers"
]

# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.title("Dashboard Filters")

selected_categories = st.sidebar.multiselect(
    "Select business categories",
    CATEGORIES,
    default=CATEGORIES
)

st.sidebar.markdown("---")
st.sidebar.caption("Location: Jind, Haryana, India")
st.sidebar.caption("Data source: Google Places API")

# --------------------------------------------------
# FETCH BUSINESS DATA AUTOMATICALLY
# --------------------------------------------------

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_businesses(categories, api_key):

    all_businesses = []
    errors = []

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,"
            "places.displayName,"
            "places.formattedAddress,"
            "places.location,"
            "places.nationalPhoneNumber,"
            "places.websiteUri"
        )
    }

    for category in categories:

        payload = {
            "textQuery": f"{category} in Jind, Haryana, India",
            "pageSize": 20
        }

        try:
            response = requests.post(
                API_URL,
                headers=headers,
                json=payload,
                timeout=30
            )

            if response.status_code != 200:
                errors.append(
                    f"{category}: API returned status "
                    f"{response.status_code}"
                )
                continue

            result = response.json()

            for place in result.get("places", []):

                location = place.get("location", {})

                latitude = location.get("latitude")
                longitude = location.get("longitude")

                name = place.get("displayName", {}).get("text", "")

                website = place.get("websiteUri", "")

                business = {
                    "Place ID": place.get("id", ""),
                    "Business Name": name,
                    "Category": category,
                    "Address": place.get("formattedAddress", ""),
                    "Phone": place.get("nationalPhoneNumber", ""),
                    "Website": website,
                    "Latitude": latitude,
                    "Longitude": longitude,
                    "Website Available": (
                        "Yes" if website else "No"
                    )
                }

                all_businesses.append(business)

        except requests.exceptions.RequestException as error:
            errors.append(f"{category}: {str(error)}")

        except Exception as error:
            errors.append(f"{category}: {str(error)}")

    return pd.DataFrame(all_businesses), errors


# --------------------------------------------------
# AUTOMATIC DATA CLEANING USING PANDAS
# --------------------------------------------------

def clean_data(df):

    if df.empty:
        return df

    df = df.copy()

    # Remove unnecessary spaces
    text_columns = [
        "Place ID",
        "Business Name",
        "Category",
        "Address",
        "Phone",
        "Website"
    ]

    for column in text_columns:
        df[column] = (
            df[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    # Remove records without business names
    df = df[df["Business Name"] != ""]

    # Remove duplicates using Google Place ID
    has_id = df["Place ID"] != ""

    with_id = df[has_id].drop_duplicates(
        subset=["Place ID"],
        keep="first"
    )

    # For records without Place ID, use name and address
    without_id = df[~has_id].copy()

    without_id["_duplicate_key"] = (
        without_id["Business Name"].str.lower()
        + "|"
        + without_id["Address"].str.lower()
    )

    without_id = without_id.drop_duplicates(
        subset=["_duplicate_key"],
        keep="first"
    )

    without_id = without_id.drop(
        columns=["_duplicate_key"]
    )

    df = pd.concat(
        [with_id, without_id],
        ignore_index=True
    )

    # Convert coordinates into numeric values
    df["Latitude"] = pd.to_numeric(
        df["Latitude"],
        errors="coerce"
    )

    df["Longitude"] = pd.to_numeric(
        df["Longitude"],
        errors="coerce"
    )

    # Recalculate website availability
    df["Website Available"] = df["Website"].apply(
        lambda x: "Yes" if x else "No"
    )

    return df.reset_index(drop=True)


# --------------------------------------------------
# API KEY
# --------------------------------------------------

try:
    API_KEY = st.secrets["GOOGLE_MAPS_API_KEY"]
except Exception:
    API_KEY = ""

if not API_KEY:
    st.error(
        "Google Places API key is missing. Add "
        "GOOGLE_MAPS_API_KEY to your Streamlit secrets."
    )
    st.stop()

if not selected_categories:
    st.info("Select at least one business category from the sidebar.")
    st.stop()

# --------------------------------------------------
# AUTOMATIC FETCH AND CLEAN
# --------------------------------------------------

with st.spinner("Automatically collecting and organising Jind business data..."):

    raw_data, api_errors = fetch_businesses(
        tuple(selected_categories),
        API_KEY
    )

    df = clean_data(raw_data)

if api_errors:
    with st.expander("Some categories could not be loaded"):
        for error in api_errors:
            st.warning(error)

if df.empty:
    st.warning(
        "No business data was returned. Check your API key, "
        "Google Places API access, billing and selected categories."
    )
    st.stop()

# --------------------------------------------------
# DASHBOARD METRICS
# --------------------------------------------------

total_businesses = len(df)

with_website = len(
    df[df["Website Available"] == "Yes"]
)

without_website = len(
    df[df["Website Available"] == "No"]
)

website_percentage = (
    round((with_website / total_businesses) * 100, 1)
    if total_businesses else 0
)

st.subheader("Business Overview")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Total Businesses", total_businesses)

with col2:
    st.metric("Website Available", with_website)

with col3:
    st.metric("No Website Listed", without_website)

with col4:
    st.metric("Website Coverage", f"{website_percentage}%")

st.markdown("---")

# --------------------------------------------------
# MAP LEGEND
# --------------------------------------------------

st.subheader("Jind Business Location Map")

legend1, legend2 = st.columns(2)

with legend1:
    st.markdown(
        "🟢 **Green marker:** Website available"
    )

with legend2:
    st.markdown(
        "🔴 **Red marker:** No website listed"
    )

st.caption(
    "Markers show the locations returned by Google Places. "
    "A missing website listing does not necessarily mean the "
    "business has no website."
)

# --------------------------------------------------
# MAP DATA
# --------------------------------------------------

map_data = df.dropna(
    subset=["Latitude", "Longitude"]
).copy()

map_data = map_data[
    map_data["Latitude"].between(-90, 90)
    & map_data["Longitude"].between(-180, 180)
]

if not map_data.empty:

    # Separate green and red marker data
    green_data = map_data[
        map_data["Website Available"] == "Yes"
    ]

    red_data = map_data[
        map_data["Website Available"] == "No"
    ]

    # Calculate map centre from actual business locations
    center_lat = map_data["Latitude"].median()
    center_lon = map_data["Longitude"].median()

    # Green markers
    green_layer = pdk.Layer(
        "ScatterplotLayer",
        data=green_data,
        get_position="[Longitude, Latitude]",
        get_fill_color=[22, 163, 74, 220],
        get_line_color=[255, 255, 255, 230],
        line_width_min_pixels=1,
        get_radius=100,
        radius_min_pixels=5,
        radius_max_pixels=13,
        pickable=True,
        auto_highlight=True
    )

    # Red markers
    red_layer = pdk.Layer(
        "ScatterplotLayer",
        data=red_data,
        get_position="[Longitude, Latitude]",
        get_fill_color=[220, 38, 38, 220],
        get_line_color=[255, 255, 255, 230],
        line_width_min_pixels=1,
        get_radius=100,
        radius_min_pixels=5,
        radius_max_pixels=13,
        pickable=True,
        auto_highlight=True
    )

    # Map tooltip
    tooltip = {
        "html": """
        <div style="padding:8px; color:#172033;">
            <b>{Business Name}</b><br/>
            Category: {Category}<br/>
            Address: {Address}<br/>
            Phone: {Phone}<br/>
            Website: {Website Available}
        </div>
        """,
        "style": {
            "backgroundColor": "white",
            "color": "#172033"
        }
    }

    # Create map
    deck = pdk.Deck(
        layers=[green_layer, red_layer],
        initial_view_state=pdk.ViewState(
            latitude=center_lat,
            longitude=center_lon,
            zoom=12,
            pitch=35,
            bearing=0
        ),
        map_style=(
            "https://basemaps.cartocdn.com/gl/"
            "positron-gl-style/style.json"
        ),
        tooltip=tooltip
    )

    st.pydeck_chart(
        deck,
        use_container_width=True,
        height=550
    )

    st.caption(
        f"Showing {len(map_data)} businesses with valid map coordinates."
    )

else:
    st.warning(
        "No valid location coordinates were returned for the selected businesses."
    )

st.markdown("---")

# --------------------------------------------------
# BUSINESS INSIGHTS
# --------------------------------------------------

st.subheader("Business Insights")

chart_col1, chart_col2 = st.columns(2)

with chart_col1:

    st.markdown("**Businesses by Category**")

    category_counts = (
        df["Category"]
        .value_counts()
        .rename_axis("Category")
        .reset_index(name="Businesses")
    )

    st.bar_chart(
        category_counts.set_index("Category"),
        use_container_width=True
    )

with chart_col2:

    st.markdown("**Website Availability**")

    website_counts = (
        df["Website Available"]
        .value_counts()
        .rename_axis("Website Status")
        .reset_index(name="Businesses")
    )

    st.bar_chart(
        website_counts.set_index("Website Status"),
        use_container_width=True
    )

st.markdown("---")

# --------------------------------------------------
# TOP 20 POTENTIAL BUSINESS LEADS
# --------------------------------------------------

st.subheader("Top 20 Potential Business Leads")

st.write(
    "Businesses without a website listed are shown here as "
    "potential leads for website-related services."
)

leads = df[
    df["Website Available"] == "No"
].copy()

top_20_leads = leads.head(20)

if not top_20_leads.empty:

    st.dataframe(
        top_20_leads[
            [
                "Business Name",
                "Category",
                "Address",
                "Phone",
                "Website Available"
            ]
        ],
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No potential leads were found in the current results.")

st.markdown("---")

# --------------------------------------------------
# COMPLETE BUSINESS DIRECTORY
# --------------------------------------------------

st.subheader("Complete Business Directory")

search_text = st.text_input(
    "Search businesses by name, category or address",
    placeholder="Search here..."
)

directory = df.copy()

if search_text:

    search_text = search_text.lower()

    directory = directory[
        directory.apply(
            lambda row: search_text in " ".join(
                row.astype(str)
            ).lower(),
            axis=1
        )
    ]

st.dataframe(
    directory[
        [
            "Business Name",
            "Category",
            "Address",
            "Phone",
            "Website",
            "Website Available"
        ]
    ],
    use_container_width=True,
    hide_index=True
)

# --------------------------------------------------
# DOWNLOAD CLEANED DATA
# --------------------------------------------------

st.markdown("---")

st.subheader("Export Business Data")

csv_data = df.to_csv(index=False).encode("utf-8-sig")

st.download_button(
    label="Download Complete Business Data (CSV)",
    data=csv_data,
    file_name="jind_business_directory.csv",
    mime="text/csv"
)

st.markdown("---")

st.caption(
    "Jind Home Town Business Finder | "
    "Built using Python, Pandas, Google Places API and Streamlit"
)
