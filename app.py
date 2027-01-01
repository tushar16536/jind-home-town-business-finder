
import streamlit as st
import pandas as pd
import requests
import pydeck as pdk


# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="Jind Business Finder",
    page_icon="📍",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =========================================================
# 2. DASHBOARD DESIGN
# =========================================================

st.markdown("""
<style>

.stApp {
    background-color: #F4F7FB;
    color: #26334D;
}

[data-testid="stAppViewContainer"] {
    background-color: #F4F7FB;
}

[data-testid="stHeader"] {
    background-color: #F4F7FB;
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

h1, h2, h3 {
    color: #26334D !important;
}

p, label, span {
    color: inherit;
}

[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E5EAF1;
    padding: 20px;
    border-radius: 12px;
}

[data-testid="stMetricValue"] {
    color: #26334D;
}

[data-testid="stMetricLabel"] {
    color: #667085;
}

.stDataFrame {
    background-color: #FFFFFF;
}

div[data-testid="stAlert"] {
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# 3. PROJECT SETTINGS
# =========================================================

CITY = "Jind"
STATE = "Haryana"
COUNTRY = "India"

CENTER_LAT = 29.3158
CENTER_LON = 76.3150

API_URL = "https://places.googleapis.com/v1/places:searchText"

MAX_PAGES_PER_CATEGORY = 3


# Search categories

CATEGORIES = [
    "Restaurants",
    "Hotels",
    "Hospitals",
    "Clinics",
    "Dental Clinics",
    "Schools",
    "Colleges",
    "Coaching Centres",
    "Gyms",
    "Beauty Parlours",
    "Salons",
    "Clothing Stores",
    "Mobile Shops",
    "Electronics Shops",
    "Furniture Stores",
    "Car Dealers",
    "Bike Dealers",
    "Real Estate Agencies",
    "Travel Agencies",
    "Supermarkets",
    "Grocery Stores",
    "Bakeries",
    "Pharmacies",
    "Computer Shops",
    "Automobile Repair Shops"
]


# =========================================================
# 4. GOOGLE API KEY
# =========================================================

try:
    API_KEY = st.secrets["GOOGLE_MAPS_API_KEY"]
except Exception:
    API_KEY = ""


# =========================================================
# 5. FETCH LIVE GOOGLE PLACES DATA
# =========================================================

@st.cache_data(ttl=21600, show_spinner=False)
def fetch_business_data(api_key):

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
            "places.websiteUri,"
            "nextPageToken"
        )
    }

    for category in CATEGORIES:

        page_token = None

        for page in range(MAX_PAGES_PER_CATEGORY):

            payload = {
                "textQuery": (
                    f"{category} in Jind, Haryana, India"
                ),
                "pageSize": 20,
                "languageCode": "en",
                "regionCode": "IN",
                "locationBias": {
                    "circle": {
                        "center": {
                            "latitude": CENTER_LAT,
                            "longitude": CENTER_LON
                        },
                        "radius": 15000
                    }
                }
            }

            if page_token:
                payload["pageToken"] = page_token

            try:

                response = requests.post(
                    API_URL,
                    headers=headers,
                    json=payload,
                    timeout=30
                )

                response.raise_for_status()

                result = response.json()

                places = result.get("places", [])

                for place in places:

                    name = place.get(
                        "displayName", {}
                    ).get("text", "")

                    location = place.get(
                        "location", {}
                    )

                    all_businesses.append({

                        "Google Place ID":
                            place.get("id", ""),

                        "Business Name":
                            name,

                        "Category":
                            category,

                        "Address":
                            place.get(
                                "formattedAddress", ""
                            ),

                        "Phone":
                            place.get(
                                "nationalPhoneNumber", ""
                            ),

                        "Website":
                            place.get(
                                "websiteUri", ""
                            ),

                        "Latitude":
                            location.get(
                                "latitude"
                            ),

                        "Longitude":
                            location.get(
                                "longitude"
                            )

                    })

                page_token = result.get(
                    "nextPageToken"
                )

                if not page_token:
                    break

            except requests.exceptions.RequestException as error:

                errors.append(
                    f"{category}: {str(error)}"
                )

                break

    return all_businesses, errors


# =========================================================
# 6. AUTOMATIC DATA CLEANING USING PANDAS
# =========================================================

def clean_business_data(businesses):

    df = pd.DataFrame(businesses)

    if df.empty:
        return df, 0

    original_count = len(df)

    # Remove businesses without names

    df["Business Name"] = (
        df["Business Name"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df = df[
        df["Business Name"] != ""
    ].copy()

    # Remove extra spaces

    for column in [
        "Category",
        "Address",
        "Phone",
        "Website",
        "Google Place ID"
    ]:

        df[column] = (
            df[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    # Convert coordinates into numbers

    df["Latitude"] = pd.to_numeric(
        df["Latitude"],
        errors="coerce"
    )

    df["Longitude"] = pd.to_numeric(
        df["Longitude"],
        errors="coerce"
    )

    # Remove duplicate Place IDs

    identified = df[
        df["Google Place ID"] != ""
    ].drop_duplicates(
        subset=["Google Place ID"],
        keep="first"
    )

    # Remove duplicates without Place IDs
    # using business name and address

    unidentified = df[
        df["Google Place ID"] == ""
    ].copy()

    unidentified["Name Key"] = (
        unidentified["Business Name"]
        .str.lower()
    )

    unidentified["Address Key"] = (
        unidentified["Address"]
        .str.lower()
    )

    unidentified = unidentified.drop_duplicates(
        subset=["Name Key", "Address Key"],
        keep="first"
    )

    unidentified = unidentified.drop(
        columns=["Name Key", "Address Key"]
    )

    # Combine the cleaned records

    df = pd.concat(
        [identified, unidentified],
        ignore_index=True
    )

    # Website availability

    df["Website Status"] = df["Website"].apply(
        lambda website: "Yes" if website else "No"
    )

    # Phone availability

    df["Phone Available"] = df["Phone"].apply(
        lambda phone: "Yes" if phone else "No"
    )

    # Website colours for the map

    df["Marker Color"] = df["Website Status"].apply(
        lambda status:
        [32, 165, 126, 230]
        if status == "Yes"
        else [220, 75, 75, 230]
    )

    # Number of duplicate/invalid records removed

    removed_count = original_count - len(df)

    return df, removed_count


# =========================================================
# 7. AUTOMATIC DATA LOADING
# =========================================================

if not API_KEY:

    st.error(
        "Google Maps API key is missing. "
        "Please configure GOOGLE_MAPS_API_KEY "
        "in Streamlit Secrets."
    )

    st.stop()


if "business_df" not in st.session_state:

    with st.spinner(
        "Fetching live business data from Google Maps..."
    ):

        raw_data, fetch_errors = fetch_business_data(
            API_KEY
        )

        cleaned_data, removed_count = (
            clean_business_data(raw_data)
        )

        st.session_state.business_df = cleaned_data

        st.session_state.raw_count = len(raw_data)

        st.session_state.removed_count = removed_count

        st.session_state.fetch_errors = fetch_errors


df = st.session_state.business_df.copy()


# =========================================================
# 8. HEADER
# =========================================================

st.title("Jind Business Finder")

st.markdown(
    "**HOME TOWN BUSINESS ANALYTICS**"
    " | JIND, HARYANA"
)

st.caption(
    "Discover local businesses and identify "
    "potential website development opportunities."
)

st.divider()


# =========================================================
# 9. SIDEBAR FILTERS
# =========================================================

st.sidebar.title("Dashboard Filters")

st.sidebar.markdown(
    "Filter businesses by category and website status."
)

if not df.empty:

    available_categories = sorted(
        df["Category"].dropna().unique().tolist()
    )

    selected_categories = st.sidebar.multiselect(
        "Business Categories",
        available_categories,
        default=available_categories
    )

    selected_website_status = st.sidebar.multiselect(
        "Website Availability",
        ["Yes", "No"],
        default=["Yes", "No"]
    )

    filtered_df = df[
        (df["Category"].isin(selected_categories)) &
        (df["Website Status"].isin(selected_website_status))
    ].copy()

else:

    filtered_df = df


# =========================================================
# 10. DATA SUMMARY
# =========================================================

total_businesses = len(df)

website_yes = len(
    df[df["Website Status"] == "Yes"]
) if not df.empty else 0

website_no = len(
    df[df["Website Status"] == "No"]
) if not df.empty else 0

total_categories = (
    df["Category"].nunique()
    if not df.empty else 0
)

total_phones = (
    len(df[df["Phone"] != ""])
    if not df.empty else 0
)


# =========================================================
# 11. OVERVIEW METRICS
# =========================================================

st.header("Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Businesses",
    f"{total_businesses}"
)

col2.metric(
    "Website Available",
    f"{website_yes}"
)

col3.metric(
    "No Website Listed",
    f"{website_no}"
)

col4.metric(
    "Business Categories",
    f"{total_categories}"
)

st.write("")

col5, col6, col7 = st.columns(3)

col5.metric(
    "Phone Numbers Available",
    f"{total_phones}"
)

col6.metric(
    "Duplicate Records Removed",
    f"{st.session_state.removed_count}"
)

col7.metric(
    "Categories Searched",
    f"{len(CATEGORIES)}"
)


# =========================================================
# 12. DATA COLLECTION STATUS
# =========================================================

st.divider()

st.subheader("Data Collection Summary")

st.write(
    f"Original records collected: "
    f"{st.session_state.raw_count}"
)

st.write(
    f"Unique businesses after cleaning: "
    f"{total_businesses}"
)

st.write(
    f"Duplicate/invalid records removed: "
    f"{st.session_state.removed_count}"
)

if total_businesses >= 100:

    st.success(
        f"Target achieved: {total_businesses} "
        "unique business records collected."
    )

else:

    st.warning(
        f"Currently collected {total_businesses} "
        "unique businesses. The 100+ target has "
        "not yet been reached."
    )

if st.session_state.fetch_errors:

    with st.expander("View API collection warnings"):

        for error in st.session_state.fetch_errors:
            st.warning(error)


# =========================================================
# 13. BUSINESS INSIGHTS
# =========================================================

st.divider()

st.header("Business Insights")

if not filtered_df.empty:

    insight1, insight2 = st.columns(2)

    # Website availability chart

    with insight1:

        st.subheader("Website Availability")

        website_chart = pd.DataFrame({

            "Website Status": [
                "Website Available",
                "No Website Listed"
            ],

            "Businesses": [
                len(
                    filtered_df[
                        filtered_df["Website Status"] == "Yes"
                    ]
                ),

                len(
                    filtered_df[
                        filtered_df["Website Status"] == "No"
                    ]
                )
            ]

        })

        st.bar_chart(
            website_chart.set_index("Website Status")
        )

    # Category chart

    with insight2:

        st.subheader("Businesses by Category")

        category_chart = (
            filtered_df["Category"]
            .value_counts()
            .head(10)
        )

        st.bar_chart(category_chart)

    # Website percentage

    st.subheader("Website Availability Percentage")

    if len(filtered_df) > 0:

        percentage = (
            len(
                filtered_df[
                    filtered_df["Website Status"] == "Yes"
                ]
            ) / len(filtered_df)
        ) * 100

        st.progress(
            int(percentage)
        )

        st.write(
            f"{percentage:.1f}% of listed businesses "
            "have a website returned by Google."
        )

else:

    st.info("No businesses available for the selected filters.")


# =========================================================
# 14. REAL BUSINESS LOCATION MAP
# =========================================================

st.divider()

st.header("Business Location Map")

st.caption(
    "Actual business coordinates collected from "
    "Google Places API."
)

# Map legend

legend1, legend2 = st.columns(2)

with legend1:

    st.markdown(
        "🟢 **Green Marker — Website Available**"
    )

with legend2:

    st.markdown(
        "🔴 **Red Marker — No Website Listed**"
    )


# Keep only businesses with valid coordinates

map_df = filtered_df.dropna(
    subset=["Latitude", "Longitude"]
).copy()


if not map_df.empty:

    # Create geographical map

    map_layer = pdk.Layer(

        "ScatterplotLayer",

        data=map_df,

        get_position=[
            "Longitude",
            "Latitude"
        ],

        get_fill_color="Marker Color",

        get_radius=100,

        radius_min_pixels=5,

        radius_max_pixels=12,

        radius_units="meters",

        pickable=True,

        auto_highlight=True

    )

    # Center map around Jind

    map_view = pdk.ViewState(

        latitude=CENTER_LAT,

        longitude=CENTER_LON,

        zoom=12,

        pitch=0,

        bearing=0

    )

    # Create map

    business_map = pdk.Deck(

        layers=[map_layer],

        initial_view_state=map_view,

        map_style=(
            "https://basemaps.cartocdn.com/"
            "gl/positron-gl-style/style.json"
        ),

        tooltip={

            "html": """
                <b>{Business Name}</b>
                <br/>
                Category: {Category}
                <br/>
                Website: {Website Status}
                <br/>
                Phone: {Phone}
                <br/>
                Address: {Address}
            """,

            "style": {
                "backgroundColor": "white",
                "color": "#26334D"
            }

        }

    )

    st.pydeck_chart(
        business_map,
        use_container_width=True,
        height=550
    )

    st.caption(
        f"Showing {len(map_df)} businesses "
        "with valid geographical coordinates."
    )

else:

    st.warning(
        "No valid geographical coordinates "
        "available for the selected businesses."
    )


# =========================================================
# 15. TOP 20 POTENTIAL LEADS
# =========================================================

st.divider()

st.header("Top 20 Potential Leads")

st.write(
    "Businesses without a listed website "
    "are potential website development leads."
)

if not filtered_df.empty:

    leads = filtered_df[
        filtered_df["Website Status"] == "No"
    ].copy()

    # Give priority to businesses with phone numbers

    leads["Contact Priority"] = (
        leads["Phone"] != ""
    ).astype(int)

    leads = leads.sort_values(
        by=["Contact Priority", "Business Name"],
        ascending=[False, True]
    )

    top20 = leads.head(20)

    if not top20.empty:

        st.dataframe(

            top20[[
                "Business Name",
                "Category",
                "Address",
                "Phone",
                "Website Status"
            ]],

            use_container_width=True,

            hide_index=True

        )

        st.caption(
            f"Showing {len(top20)} potential leads."
        )

    else:

        st.info(
            "No potential leads found "
            "for the selected filters."
        )


# =========================================================
# 16. COMPLETE BUSINESS DIRECTORY
# =========================================================

st.divider()

st.header("Complete Business Directory")

st.write(
    "Explore all collected and cleaned business records."
)

if not filtered_df.empty:

    st.dataframe(

        filtered_df[[

            "Business Name",
            "Category",
            "Address",
            "Phone",
            "Website",
            "Website Status",
            "Latitude",
            "Longitude"

        ]],

        use_container_width=True,

        hide_index=True

    )

else:

    st.info("No business records available.")


# =========================================================
# 17. DOWNLOAD CLEANED DATA
# =========================================================

st.divider()

st.header("Download Business Data")

if not filtered_df.empty:

    csv_data = filtered_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(

        label="Download Cleaned Business Data (CSV)",

        data=csv_data,

        file_name="jind_business_data.csv",

        mime="text/csv",

        use_container_width=True

    )


# =========================================================
# 18. FOOTER
# =========================================================

st.divider()

st.caption(
    "Jind Business Finder | Data Analytics Project "
    "| Winter Internship 2026–27"
)

st.caption(
    "Built using Python, Pandas, Google Places API "
    "and Streamlit."
)

st.caption(
    "Website availability indicates whether Google "
    "Places returned a website URL. It does not "
    "independently verify whether a business has a website."
)
